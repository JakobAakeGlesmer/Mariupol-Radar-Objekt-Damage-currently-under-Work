import unittest
from shapely.geometry import box
from shapely import STRtree
from import_references import polygon_match, valid_day
from reference_states import summarize

class ImportTests(unittest.TestCase):
    def test_adjacent_touch_is_not_second_building(self):
        gs=[box(0,0,10,10),box(10,0,20,10)]
        self.assertEqual(polygon_match(gs[0],gs,STRtree(gs)),(0,'matched'))
    def test_multi_building_polygon_requires_review(self):
        gs=[box(0,0,10,10),box(11,0,21,10)]
        self.assertEqual(polygon_match(box(0,0,21,10),gs,STRtree(gs)),(None,'multiple_overlap'))
    def test_small_overlap_rejected(self):
        gs=[box(0,0,10,10)]
        self.assertEqual(polygon_match(box(9,0,19,10),gs,STRtree(gs)),(None,'low_overlap'))
    def test_undated_does_not_change_dated_state(self):
        rows=[dict(i=1,source='HRW',source_id='1',day=None,label='Destroyed'),dict(i=1,source='MW',source_id='2',day='2022-03-25',label='Damaged')]
        self.assertEqual(summarize(rows,'2022-03-24'),{})
        self.assertEqual(summarize(rows,'2022-03-25')[1]['code'],'damaged')
    def test_sentinel_and_invalid_dates(self):
        self.assertIsNone(valid_day('2024-12-31'))
        self.assertIsNone(valid_day('2022-02-31'))
        self.assertEqual(valid_day('2022-03-25'),'2022-03-25')

if __name__=='__main__':unittest.main()
