import unittest
from monitor import eligible, minute

class Rules(unittest.TestCase):
    def data(self, **changes):
        d=dict(minute=10,home_score=0,away_score=0,home_total=0,away_total=3,home_target=0,away_target=2)
        d.update(changes)
        return d
    def test_boundaries_and_both_sides(self):
        self.assertTrue(eligible(self.data()))
        self.assertFalse(eligible(self.data(minute=9)))
        self.assertFalse(eligible(self.data(away_target=1)))
        self.assertTrue(eligible(self.data(home_total=3,away_total=0,home_target=2,away_target=0)))
    def test_unknowns_inconsistent_and_nondraw(self):
        for key in self.data():
            self.assertFalse(eligible(self.data(**{key:None})))
        self.assertFalse(eligible(self.data(home_total=1)))
        self.assertFalse(eligible(self.data(away_total=1)))
        self.assertFalse(eligible(self.data(away_score=1)))
    def test_clock(self):
        self.assertEqual(minute('1st Half - 28:48'),28)
        self.assertEqual(minute('28:48'),28)
        self.assertEqual(minute('45+2'),47)
        self.assertEqual(minute('Half Time'),45)
        self.assertIsNone(minute(''))

if __name__=='__main__': unittest.main()
