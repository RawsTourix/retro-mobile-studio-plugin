import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent if (Path(__file__).resolve().parent/'spatial_regions.py').exists() else Path(__file__).resolve().parents[1]/'scripts'))
import spatial_regions as s


def run(rows):
    return s.segment({'size':[len(rows[0]),len(rows)],'palette':[[0,0,0],[255,255,255]],'labels':[v for row in rows for v in row]})


class SpatialTests(unittest.TestCase):
    def test_diagonal_separate(self):
        r=run([[0,1],[1,0]]);self.assertEqual(len(r['regions']),4);self.assertEqual(len(r['adjacency']),4)
    def test_ring(self):
        r=run([[0,0,0],[0,1,0],[0,0,0]]);a=r['regions'][0]
        self.assertEqual(a['area'],8);self.assertEqual(sorted(l['signed_area2'] for l in a['loops']),[-2,18]);self.assertEqual(a['boundary_edges'],16)
        self.assertEqual(r['adjacency'],[{'regions':[0,1],'shared_edges':4}])
    def test_unknown_gap(self):
        r=run([[0,-1,1],[0,-1,1]]);self.assertEqual(r['regions'][1]['adjacent_known_labels'],[0,1]);self.assertEqual(r['unknown_pixels'],2);self.assertEqual(len(r['adjacency']),2)
    def test_enclosed_unknown(self):
        r=run([[0,0,0],[0,-1,0],[0,0,0]]);self.assertFalse(r['regions'][1]['touches_canvas']);self.assertEqual(r['regions'][1]['label'],-1)
    def test_pinch(self):
        r=run([[0,0,0],[0,1,0],[0,0,1]]);self.assertTrue(r['contours_roundtrip']);self.assertEqual(r['regions'][0]['area'],7)
    def test_random_roundtrip(self):
        rng=random.Random(17)
        for _ in range(100):
            rows=[[rng.choice([-1,0,1]) for _ in range(8)] for _ in range(7)];r=run(rows)
            self.assertEqual([r['regions'][i]['label'] for i in r['region_ids']],[v for row in rows for v in row]);self.assertTrue(r['contours_roundtrip'])
    def test_invalid(self):
        for rows in ([[2]], [[-2]], [[True]]):
            with self.assertRaises(ValueError):run(rows)
    def test_deterministic(self):
        rows=[[0,1,1],[0,-1,1],[0,0,0]];self.assertEqual(run(rows),run(rows))

if __name__=='__main__':unittest.main()
