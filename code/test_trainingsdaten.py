import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('audit',Path(__file__).with_name('02_pruefe_trainingsdaten.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def obs(day,value,n=10,f=1,scene='a'):
    return dict(day=day,n=n,f=f,scene=scene,**{k:value for k in m.METRICS})
class Tests(unittest.TestCase):
    def test_future_values_excluded(self):
        r=m.features([obs('2022-02-01',2),obs('2022-03-13',4),obs('2022-03-15',99999)],'2022-03-14')
        self.assertEqual(r['red_delta'],2);self.assertEqual(r['n_recent_days'],1);self.assertEqual(r['lag_days'],1)
    def test_one_scene_per_day_after_quality_filter(self):
        r=m.features([obs('2022-03-13',10,n=20,f=.2),obs('2022-03-13',4,n=10),obs('2022-03-13',5,n=8)],'2022-03-14')
        self.assertEqual(r['red_recent'],4);self.assertEqual(r['n_recent_days'],1)
    def test_old_values_not_carried_forward(self):
        r=m.features([obs('2022-03-13',4)],'2022-05-12');self.assertEqual(r['n_recent_days'],0);self.assertIsNone(r['red_recent'])
if __name__=='__main__':unittest.main()
