import unittest
from monitor import eligible, eligible2, minute, candidate_rules, state_key, RULE, RULE2, ALLOWED_LEAGUES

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
    def test_rule2_thresholds_draw_and_zero_shots(self):
        below = self.data(home_total=6, away_total=1, home_target=2, away_target=0)
        self.assertFalse(eligible2(below))
        target_gap = self.data(home_total=4, away_total=1, home_target=3, away_target=0)
        self.assertTrue(eligible2(target_gap))
        self.assertFalse(eligible2(dict(target_gap, home_score=1)))
        self.assertFalse(eligible2(dict(target_gap, away_score=1)))
        self.assertTrue(eligible2(dict(target_gap, home_score=2, away_score=2)))
        self.assertTrue(eligible2(self.data(home_total=1, away_total=7, home_target=0, away_target=0)))
        self.assertTrue(eligible2(self.data(home_total=0, away_total=3, home_target=0, away_target=3)))
        self.assertTrue(eligible2(self.data(home_total=0, away_total=6, home_target=0, away_target=0)))
        self.assertFalse(eligible2(self.data(home_total=0, away_total=5, home_target=0, away_target=2)))
        self.assertFalse(eligible2(dict(target_gap, minute=9)))
        self.assertFalse(eligible2(dict(target_gap, home_target=5)))
        for key in target_gap:
            self.assertFalse(eligible2(dict(target_gap, **{key: None})))

    def test_rule_specific_history_and_candidate_scores(self):
        row = dict(league='/football/england/premier-league/', url='https://www.flashscore.com/match/football/example/?mid=match123', clock='10', hs='2', aws='1')
        self.assertEqual(candidate_rules(row, {}), [])
        row['aws'] = '2'
        self.assertEqual(candidate_rules(row, {}), [RULE, RULE2])
        self.assertEqual(candidate_rules(row, {state_key(row['url']): 1}), [RULE2])
        self.assertEqual(candidate_rules(row, {state_key(row['url'], RULE2): 1}), [RULE])
        self.assertEqual(candidate_rules(row, {state_key(row['url']): 1, state_key(row['url'], RULE2): 1}), [])
        self.assertNotEqual(state_key(row['url']), state_key(row['url'], RULE2))
        row['clock'] = '9'
        self.assertEqual(candidate_rules(row, {}), [])

    def test_only_twenty_exact_top_divisions(self):
        self.assertEqual(len(ALLOWED_LEAGUES), 20)
        row = dict(url='https://www.flashscore.com/match/football/example/?mid=match123', clock='10', hs='0', aws='0')
        for league in ALLOWED_LEAGUES:
            self.assertEqual(candidate_rules(dict(row, league=league), {}), [RULE, RULE2])
        for league in ('', '/football/england/championship/', '/football/italy/serie-b/',
                       '/football/spain/laliga2/', '/football/turkey/1-lig/',
                       '/football/england/fa-cup/', '/football/world/club-friendly/',
                       '/football/england/premier-league-2/', '/football/england/women-super-league/',
                       '/football/russia/premier-league/'):
            self.assertEqual(candidate_rules(dict(row, league=league), {}), [])

    def test_clock(self):
        self.assertEqual(minute('1st Half - 28:48'),28)
        self.assertEqual(minute('28:48'),28)
        self.assertEqual(minute('45+2'),47)
        self.assertEqual(minute('Half Time'),45)
        self.assertIsNone(minute(''))

if __name__=='__main__': unittest.main()
