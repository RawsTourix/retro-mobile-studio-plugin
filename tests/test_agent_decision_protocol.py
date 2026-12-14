import json
import tempfile
import sys
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from inverse_rendering import Model,render
from agent_decision_protocol import (create_workspace,state_of,inspect_region,propose,decide,review,
    CRITERIA,current_image,connected_boxes)
import numpy as np


class AgentProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from unified_reconstruction import reconstruct
        from spatial_adaptive_reconstruction import spatial_reconstruct
        cls.im=Image.new("RGB",(12,12),(210,225,240))
        d=ImageDraw.Draw(cls.im)
        d.rectangle((2,2,9,9),outline=(45,80,120))
        d.point((4,4),fill=(240,60,80))
        cls.obs=render(cls.im,Model((48,60)))
        cls.base=reconstruct(cls.obs,cls.im.size)
        cls.spatial=spatial_reconstruct(cls.obs,cls.im.size,baseline=cls.base)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
        self.source=self.path/"source.png"
        self.obs.save(self.source)
        self.root=self.path/"workspace"
        lock=Image.new("L",self.im.size)
        lock.putpixel((0,0),255)
        self.meta=create_workspace(self.root,self.source,self.im.size,source_class="generated_reference",
            components=[{"label":"test contour","box":[2,2,10,10]}],lock=lock,
            baseline=self.base,spatial=self.spatial)

    def proposal(self,xy=(4,4),rgb=(120,80,60),box=(2,2,10,10)):
        _,_,s=state_of(self.root)
        return dict(parent=s["current"],box=list(box),reason="Investigate alternate accent.",
                    evidence=["source","c00"],max_changes=1,edits=[dict(xy=list(xy),rgb=list(rgb))])

    def decision(self,p,decision="select",tradeoff=None):
        return dict(id=p["id"],decision=decision,reason="Compare artistic evidence.",
                    evidence=["source"],tradeoff=tradeoff)

    def review_spec(self,verdict="pass"):
        _,_,s=state_of(self.root)
        item=dict(status="pass",reason="Synthetic test review attestation.")
        return dict(revision=s["current"],reviewer="test-fixture",whole_image_inspected=True,
                    criteria={k:dict(item) for k in CRITERIA},components={"c00":dict(item)},
                    verdict=verdict,reason="Test protocol state, not real artistic QA.")

    def test_initial_evidence_and_authority(self):
        _,meta,s=state_of(self.root)
        self.assertEqual(s["status"],"unreviewed_or_needs_revision")
        self.assertIn("model_fit",meta["authority"]["advisory"])
        self.assertEqual((self.root/"evidence/source.bin").read_bytes(),self.source.read_bytes())
        self.assertEqual(meta["regions"][0]["kind"],"declared_component")

    def test_inspect_region_coordinates(self):
        out=inspect_region(self.root,[2,3,5,7])
        self.assertEqual(out["observation_box"],[8,15,20,35])
        self.assertEqual(len(out["pixels"]),12)
        self.assertFalse(out["maps_stale"])
        self.assertTrue(out["alternatives"])

    def test_inspection_exports_actual_crops(self):
        folder=self.path/"inspection"
        out=inspect_region(self.root,[2,3,5,7],folder)
        with Image.open(folder/"observation-crop.png") as im:
            self.assertEqual(im.size,(12,20))
            self.assertEqual(im.tobytes(),self.obs.crop((8,15,20,35)).tobytes())
        with Image.open(folder/"native-zoom.png") as im:
            self.assertEqual(im.size,(18,24))
        self.assertTrue((folder/"inspection.json").is_file())
        self.assertTrue(out["alternatives"][0]["inspection_file"])

    def test_diagnostic_regions_are_not_edit_permissions(self):
        p=propose(self.root,self.proposal((11,11),box=(11,11,12,12)))
        self.assertEqual(p["changed_pixels"],1)
        self.assertEqual(p["box"],[11,11,12,12])

    def test_advisory_override_and_revision(self):
        p=propose(self.root,self.proposal())
        self.assertGreater(p["loss_delta"],0)
        self.assertEqual(state_of(self.root)[2]["current"],p["parent"])
        with self.assertRaises(ValueError):
            decide(self.root,self.decision(p))
        d=decide(self.root,self.decision(p,tradeoff="Preserve a source-supported accent despite model fit."))
        self.assertTrue(d["mathematical_override"])
        _,_,s=state_of(self.root)
        self.assertEqual(s["current"],p["result"])
        self.assertEqual(current_image(self.root,s).getpixel((4,4)),(120,80,60,255))
        self.assertTrue(inspect_region(self.root)["maps_stale"])
        self.assertEqual(s["status"],"unreviewed_or_needs_revision")

    def test_lock_and_outside_region_are_strict(self):
        with self.assertRaises(ValueError):
            propose(self.root,self.proposal((0,0),box=(0,0,3,3)))
        with self.assertRaises(ValueError):
            propose(self.root,self.proposal((11,11)))
        self.assertEqual(state_of(self.root)[2]["sequence"],0)

    def test_unknown_evidence_and_stale_parent(self):
        s=self.proposal()
        s["evidence"]=["invented"]
        with self.assertRaises(ValueError):
            propose(self.root,s)
        s=self.proposal()
        s["parent"]="bad"
        with self.assertRaises(ValueError):
            propose(self.root,s)

    def test_reject_does_not_change_current(self):
        p=propose(self.root,self.proposal())
        decide(self.root,self.decision(p,"reject"))
        s=state_of(self.root)[2]
        self.assertEqual(s["current"],p["parent"])
        self.assertEqual(s["proposals"][p["id"]]["status"],"reject")

    def test_sibling_proposal_stales_on_select(self):
        p=propose(self.root,self.proposal())
        q=propose(self.root,self.proposal(rgb=(30,40,50)))
        decide(self.root,self.decision(p,tradeoff="Test"))
        with self.assertRaises(ValueError):
            decide(self.root,self.decision(q,tradeoff="Test"))
        self.assertEqual(state_of(self.root)[2]["proposals"][q["id"]]["status"],"stale")

    def test_artistic_review_gate_and_invalidation(self):
        spec=self.review_spec()
        spec["criteria"]["details"]["status"]="uncertain"
        with self.assertRaises(ValueError):
            review(self.root,spec)
        spec=self.review_spec()
        spec["whole_image_inspected"]=False
        with self.assertRaises(ValueError):
            review(self.root,spec)
        review(self.root,self.review_spec())
        self.assertEqual(state_of(self.root)[2]["status"],"artistically_reviewed")
        p=propose(self.root,self.proposal())
        decide(self.root,self.decision(p,tradeoff="Test"))
        self.assertIsNone(state_of(self.root)[2]["review"])

    def test_artifact_tampering(self):
        with (self.root/"evidence/source.bin").open("ab") as f:
            f.write(b"tampered")
        with self.assertRaises(ValueError):
            state_of(self.root)

    def test_event_tampering(self):
        p=propose(self.root,self.proposal())
        path=self.root/"events/0001.json"
        e=json.loads(path.read_text())
        e["payload"]["reason"]="Changed"
        path.write_text(json.dumps(e))
        with self.assertRaises(ValueError):
            state_of(self.root)

    def test_disconnected_suggestions(self):
        mask=np.zeros((5,5),dtype=bool)
        mask[0,0]=mask[1,1]=True
        self.assertEqual(connected_boxes(mask),[([0,0,1,1],1),([1,1,2,2],1)])


if __name__=="__main__":
    unittest.main()
