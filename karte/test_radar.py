import unittest
from radar_data import pair_features, radar_series
from import_radar import number

def radar(day, hour='03', **kw):
    return dict(day=day,acquired=f'{day}T{hour}:00:00Z',scene=day+hour,vv_db=-5.,vh_db=-12.,vv_count=10,vh_count=10,full_scene_footprint=1,**kw)
def optical(day,hour='08',n=10,f=1.):
    return dict(day=day,acquired=f'{day}T{hour}:00:00Z',scene=day+str(n),n=n,f=f,ndvi=.2)
class RadarTests(unittest.TestCase):
    def test_future_and_age(self):
        o=[optical('2022-03-16')]
        self.assertEqual(pair_features(o,[radar('2022-03-16','09')])['pairs'],[])
        self.assertEqual(pair_features(o,[radar('2022-03-04')])['pairs'],[])
        p=pair_features(o,[radar('2022-03-16')])['pairs']
        self.assertEqual(len(p),1);self.assertGreater(p[0]['lag_days'],0)
    def test_quality_before_daily_selection(self):
        rows=[optical('2022-03-16',n=100,f=.1),optical('2022-03-16',n=10)]
        p=pair_features(rows,[radar('2022-03-16')])['pairs']
        self.assertEqual(p[0]['optical_scene'],'2022-03-1610')
    def test_baseline_and_missing(self):
        rows=[radar(d) for d in ['2022-01-03','2022-01-15','2022-01-27']]
        self.assertEqual(radar_series(rows)['baseline']['vv_db'],-5.)
        rows[0]['vv_db']=None
        self.assertIsNone(radar_series(rows)['baseline']['vv_db'])
        self.assertFalse(radar_series(rows)['observations'][0]['usable'])
    def test_nonfinite_and_counts(self):
        for v in ['NaN','inf','-inf']:
            with self.assertRaises(ValueError):number(v)
        for v in ['-1','1.5']:
            with self.assertRaises(ValueError):number(v,True)
        self.assertIsNone(number(''))
    def test_empty(self):
        self.assertEqual(pair_features([],[])['pairs'],[])
if __name__=='__main__':unittest.main()
