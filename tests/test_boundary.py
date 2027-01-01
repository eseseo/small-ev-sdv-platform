import json
import unittest
from pathlib import Path


class BoundaryTests(unittest.TestCase):
    def test_published_projection(self):
        dist = Path(__file__).resolve().parents[1] / 'dist'
        baseline = json.loads((dist / 'platform-baseline.json').read_text())
        source = json.loads((dist / baseline['sources']['function_allocation']).read_text())
        page = (dist / 'lite-system-architecture.html').read_text()
        self.assertEqual(page, (dist / 'lite-sdv-allocation.html').read_text())
        self.assertIn(baseline['lite_product']['battery_capacity_basis'], page)
        self.assertEqual([row[0] for row in source['flow']],
                         ['oem', 'gateway', 'service', 'cloud', 'phone'])
        for edge in source['connections']:
            for field in ('id', 'path', 'owner', 'limit'):
                self.assertTrue(edge[field])
                self.assertIn(edge[field], page)
            if edge['id'] in ('E06', 'E10'):
                self.assertTrue({edge['source'], edge['target']} <= {'sensors', 'adas', 'oem'})
