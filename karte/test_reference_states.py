import unittest
from reference_states import summarize

def row(day,label,sid='1',i=0):
    return dict(i=i,day=day,label=label,source='UNOSAT',source_id=sid,confidence='High',epoch='test')

class ReferenceTests(unittest.TestCase):
    def test_no_future_leakage(self):
        rows=[row('2022-03-14','No Visible Damage'),row('2022-05-08','Destroyed')]
        self.assertEqual(summarize(rows,'2022-02-24'),{})
        self.assertEqual(summarize(rows,'2022-04-01')[0]['code'],'no_visible')
        self.assertEqual(summarize(rows,'2022-05-08')[0]['code'],'destroyed')
    def test_disagreement_is_not_maximum_damage(self):
        rows=[row('2022-03-14','Destroyed'),row('2022-05-08','No Visible Damage',sid='2')]
        s=summarize(rows,'2022-05-12')[0]
        self.assertEqual(s['code'],'mixed');self.assertEqual(s['first_day'],'2022-03-14')
    def test_same_day_conflict_retained(self):
        s=summarize([row('2022-03-14','Destroyed'),row('2022-03-14','Severe Damage')],'2022-03-14')[0]
        self.assertEqual(s['code'],'mixed')
    def test_duplicate_is_not_extra_source(self):
        r=row('2022-03-14','Destroyed');s=summarize([r,r],'2022-03-14')[0]
        self.assertEqual(s['points'],1);self.assertEqual(s['code'],'destroyed')
    def test_unknown_labels_not_undamaged(self):
        self.assertEqual(summarize([row('2022-03-14','Unknown')],'2022-03-14')[0]['code'],'unmapped')
    def test_bad_date_rejected(self):
        with self.assertRaises(ValueError):summarize([],'garbage')

if __name__=='__main__':unittest.main()
