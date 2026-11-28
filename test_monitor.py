import unittest
from monitor import eligible, eligible2, minute, candidate_rules, state_key, RULE, RULE2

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
    def test_rule2_thresholds_and_any_score(self):
        # Exactly 3 on target / 5 total difference is below both strict thresholds.
        self.assertFalse(eligible2(self.data(home_total=6, away_total=1, home_target=3, away_target=0)))
        target_gap = self.data(home_total=5, away_total=1, home_target=4, away_target=0, home_score=2)
        self.assertTrue(eligible2(target_gap))
        self.assertFalse(eligible(target_gap))
        self.assertTrue(eligible2(self.data(home_total=1, away_total=7, home_target=0, away_target=0, away_score=1)))
        self.assertTrue(eligible2(self.data(home_total=1, away_total=5, home_target=0, away_target=4)))
        self.assertFalse(eligible2(dict(target_gap, minute=9)))
        self.assertFalse(eligible2(dict(target_gap, home_target=6)))
        self.assertTrue(eligible2(dict(target_gap, away_total=0)))
        self.assertTrue(eligible2(self.data(home_total=0, away_total=6, home_target=0, away_target=0)))
        self.assertTrue(eligible2(self.data(home_total=0, away_total=4, home_target=0, away_target=4)))
        self.assertFalse(eligible2(self.data(home_total=0, away_total=5, home_target=0, away_target=3)))
        for key in target_gap:
            self.assertFalse(eligible2(dict(target_gap, **{key: None})))

    def test_rule_specific_history_and_candidate_scores(self):
        row = dict(url='https://www.flashscore.com/match/football/example/?mid=match123', clock='10', hs='2', aws='1')
        self.assertEqual(candidate_rules(row, {}), [RULE2])
        row['aws'] = '2'
        self.assertEqual(candidate_rules(row, {}), [RULE, RULE2])
        self.assertEqual(candidate_rules(row, {state_key(row['url']): 1}), [RULE2])
        self.assertEqual(candidate_rules(row, {state_key(row['url'], RULE2): 1}), [RULE])
        self.assertEqual(candidate_rules(row, {state_key(row['url']): 1, state_key(row['url'], RULE2): 1}), [])
        self.assertNotEqual(state_key(row['url']), state_key(row['url'], RULE2))
        row['clock'] = '9'
        self.assertEqual(candidate_rules(row, {}), [])

    def test_clock(self):
        self.assertEqual(minute('1st Half - 28:48'),28)
        self.assertEqual(minute('28:48'),28)
        self.assertEqual(minute('45+2'),47)
        self.assertEqual(minute('Half Time'),45)
        self.assertIsNone(minute(''))

if __name__=='__main__': unittest.main()
