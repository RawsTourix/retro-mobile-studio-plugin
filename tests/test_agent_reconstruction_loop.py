import tempfile
import sys
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import agent_decision_protocol as adp
from agent_reconstruction_loop import start,next_packet,step,run
from inverse_rendering import Model,render
from unified_reconstruction import reconstruct
from spatial_adaptive_reconstruction import spatial_reconstruct


class LoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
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
        source=self.path/"source.png"
        self.obs.save(source)
        self.root=self.path/"workspace"
        locks=Image.new("L",self.im.size)
        locks.putpixel((0,0),255)
        adp.create_workspace(self.root,source,self.im.size,
            components=[{"label":"test shape","box":[2,2,10,10]}],lock=locks,
            baseline=self.base,spatial=self.spatial)

    def begin(self,steps=24,revisions=4):
        return start(self.root,goal="Synthetic protocol exercise, not real artistic approval",
                     max_steps=steps,max_revisions=revisions)

    def action(self,kind,spec,packet=None):
        p=packet or next_packet(self.root)
        return dict(head=p["head"],revision=p["revision"],action=kind,spec=spec)

    def perform(self,kind,spec):
        return step(self.root,self.action(kind,spec))

    def inspect(self,box=None):
        s=dict(reason="Inspect current raster and source.")
        if box is not None:
            s["box"]=box
        return self.perform("inspect",s)

    def proposal(self,xy=(4,4),rgb=(120,80,60),refs=None):
        p=next_packet(self.root)
        x,y=xy
        return dict(parent=p["revision"],box=[x,y,x+1,y+1],max_changes=1,
                    reason="Synthetic trial of alternate color.",evidence=refs or ["source"],
                    edits=[dict(xy=[x,y],rgb=list(rgb))])

    def decide(self,prop,decision="select"):
        return self.perform("decide",dict(id=prop["id"],decision=decision,
            reason="Test selection",evidence=["source"],tradeoff="Exercise advisory override"))

    def review_spec(self,verdict="pass"):
        p=next_packet(self.root)
        item=dict(status="pass",reason="Synthetic state-machine test, not actual visual QA.")
        return dict(revision=p["revision"],reviewer="test fixture",whole_image_inspected=True,
                    criteria={k:dict(item) for k in adp.CRITERIA},components={"c00":dict(item)},
                    verdict=verdict,reason="Test-only review attestation")

    def test_start_resume_and_stale_action(self):
        p=self.begin()
        self.assertEqual(p["recommended_action"],"inspect")
        action=self.action("inspect",{"reason":"Test"},p)
        step(self.root,action)
        with self.assertRaises(ValueError):
            step(self.root,action)
        self.assertEqual(next_packet(self.root)["budget"]["steps"],1)
        with self.assertRaises(ValueError):
            self.begin()

    def test_review_requires_whole_current_packet(self):
        self.begin()
        self.inspect([2,2,6,6])
        with self.assertRaises(ValueError):
            self.perform("review",self.review_spec())
        self.inspect()
        p=self.perform("review",self.review_spec())["next"]
        self.assertEqual(p["status"],"review_pass_attested")
        self.assertFalse(p["available_actions"])

    def test_revision_refresh_and_reinspection(self):
        self.begin()
        i=self.inspect()["result"]["record"]
        prop=self.perform("propose",self.proposal(refs=[i["id"]]))["result"]
        p=self.decide(prop)["next"]
        self.assertTrue(p["initial_maps_stale"])
        self.assertFalse(p["whole_image_packet_exported"])
        with self.assertRaises(ValueError):
            self.perform("review",self.review_spec())
        d=self.perform("refresh",dict(reason="Recompute current diagnostic."))["result"]
        self.assertEqual(d["revision"],p["revision"])
        self.assertTrue(d["bias_available"])
        self.assertTrue((self.root/d["folder"]/"candidate-distance.png").is_file())
        i=self.inspect()["result"]["record"]
        self.assertEqual(i["refreshed_evidence"],d["id"])
        self.assertTrue((self.root/i["folder"]/"current-residual-bias.png").is_file())
        q=self.perform("propose",self.proposal((5,5),(5,6,7),[d["id"]]))["result"]
        self.decide(q,"reject")
        self.assertEqual(self.perform("review",self.review_spec())["next"]["status"],"review_pass_attested")

    def test_candidate_patch_recovers_previous_pixels(self):
        self.begin()
        p=self.perform("propose",self.proposal())["result"]
        self.decide(p)
        packet=next_packet(self.root)
        key=next(iter(packet["candidates"]))
        q=self.perform("candidate",dict(candidate=key,box=[4,4,5,5],
              max_changes=1,reason="Compare original candidate pixel.",evidence=["source"]))["result"]
        self.decide(q)
        self.assertEqual(next_packet(self.root)["revision"],p["parent"])

    def test_step_budget_stops_without_approval(self):
        self.begin(steps=1)
        p=self.inspect()["next"]
        self.assertEqual(p["status"],"budget_exhausted_unaccepted")
        with self.assertRaises(ValueError):
            self.perform("review",self.review_spec())

    def test_revision_budget_and_lock(self):
        self.begin(revisions=1)
        with self.assertRaises(ValueError):
            self.perform("propose",self.proposal((0,0)))
        self.assertEqual(next_packet(self.root)["budget"]["steps"],0)
        p=self.perform("propose",self.proposal())["result"]
        self.decide(p)
        self.assertNotIn("propose",next_packet(self.root)["available_actions"])
        with self.assertRaises(ValueError):
            self.perform("propose",self.proposal((5,5)))
        self.inspect()
        self.assertEqual(self.perform("review",self.review_spec())["next"]["status"],"review_pass_attested")

    def test_pending_proposal_blocks_pass(self):
        self.begin()
        self.inspect()
        p=self.perform("propose",self.proposal())["result"]
        with self.assertRaises(ValueError):
            self.perform("review",self.review_spec())
        self.decide(p,"reject")
        self.assertEqual(self.perform("review",self.review_spec())["next"]["status"],"review_pass_attested")

    def test_uncertain_review_and_explicit_stop(self):
        self.begin()
        self.inspect()
        r=self.review_spec("uncertain")
        r["criteria"]["details"]["status"]="uncertain"
        self.assertEqual(self.perform("review",r)["next"]["status"],"awaiting_agent")
        p=self.perform("stop",dict(reason="Evidence inadequate."))["next"]
        self.assertEqual(p["status"],"stopped_unaccepted")

    def test_run_with_scripted_policy(self):
        self.begin()
        def policy(p):
            if not p["whole_image_packet_exported"]:
                return self.action("inspect",dict(reason="Fixture policy"),p)
            return self.action("review",self.review_spec(),p)
        p=run(self.root,policy)
        self.assertEqual(p["status"],"review_pass_attested")
        self.assertEqual(p["budget"]["steps"],2)

    def test_new_evidence_artifacts_are_hash_checked(self):
        self.begin()
        i=self.inspect()["result"]["record"]
        with (self.root/i["folder"]/"native-crop.png").open("ab") as f:
            f.write(b"modified")
        with self.assertRaises(ValueError):
            next_packet(self.root)


if __name__=="__main__":
    unittest.main()
