"""Behavioral regressions: coherent optional visits, immutable meal obligations."""
from dataclasses import replace
import unittest

from planner.agent import plan_with_checks
from planner.checker import check_itinerary
from planner.planner import Request
from planner.recovery import replan_remaining
from planner.server import App
from test_planner import biz


class PacingTests(unittest.TestCase):
    def setUp(self):
        self.bs = [biz(f'museum-{i}', 42.3601, -71.0589, '9AM–8PM',
                       cats=('Museum',), price=None, reviews=500-i) for i in range(4)]
        self.bs += [biz(f'food-{i}', 42.3601, -71.0589, 'Open 24 hours',
                        price='$', reviews=300-i) for i in range(3)]
        self.req = Request('Saturday', ('food', 'culture'), 70,
                           required_meals=('Lunch',), max_stops=4)

    def plan(self, req=None, bs=None):
        req, bs = req or self.req, self.bs if bs is None else bs
        catalog = {b.gmap_id: b for b in bs}
        result = plan_with_checks(bs, catalog, req)
        self.assertIsNotNone(result.itinerary)
        self.assertEqual(check_itinerary(result.itinerary, catalog), [])
        return result.itinerary

    def test_afternoon_activity_replaces_unrequired_dinner_without_losing_stops(self):
        it = self.plan()
        self.assertEqual(len(it.stops), 4)
        self.assertEqual(sum(s.interest == 'culture' for s in it.stops), 3)
        self.assertEqual([s.meal for s in it.stops if s.meal], ['Lunch'])
        self.assertLessEqual(max(s.start_min-s.arrival_min for s in it.stops), 30)

    def test_fewer_stops_preferred_to_appending_long_wait_optional_meal(self):
        bs = self.bs[:2] + self.bs[4:]
        it = self.plan(bs=bs)
        self.assertEqual(len(it.stops), 3)
        self.assertNotIn('Dinner', [s.meal for s in it.stops])

    def test_required_dinner_kept_with_budget_and_stop_slots_reserved(self):
        it = self.plan(replace(self.req, required_meals=('Lunch', 'Dinner'), budget=54))
        self.assertEqual({s.meal for s in it.stops if s.meal}, {'Lunch', 'Dinner'})
        self.assertEqual(len(it.stops), 4)
        self.assertLessEqual(it.total_cost, 54)
        self.assertNotEqual(it.stops[0].meal, 'Dinner')

    def test_required_meal_can_wait_long_when_no_intermediate_activity_exists(self):
        req = replace(self.req, interests=('food',), required_meals=('Dinner',), max_stops=1)
        it = self.plan(req, [self.bs[-1]])
        self.assertEqual(it.stops[0].meal, 'Dinner')
        self.assertGreater(it.stops[0].start_min-it.stops[0].arrival_min, 30)

    def test_optional_visit_cannot_consume_last_required_meal_slot(self):
        it = self.plan(replace(self.req, max_stops=2, required_meals=('Lunch', 'Dinner'), budget=24))
        self.assertEqual([s.meal for s in it.stops], ['Lunch', 'Dinner'])

    def test_recovery_preserves_completed_lunch_and_required_dinner(self):
        req = replace(self.req, required_meals=('Lunch', 'Dinner'), budget=70)
        original = self.plan(req)
        completed_count = next(i+1 for i, s in enumerate(original.stops) if s.meal == 'Lunch')
        closed = original.stops[-1].business.gmap_id
        result = replan_remaining(original, self.bs, {b.gmap_id: b for b in self.bs},
            completed_count=completed_count, now=original.stops[completed_count-1].end_min,
            closed_ids=[closed])
        self.assertEqual(result.completed, original.stops[:completed_count])
        self.assertIsNotNone(result.result.itinerary)
        self.assertEqual({s.meal for s in result.completed+result.result.itinerary.stops if s.meal}, {'Lunch', 'Dinner'})
        self.assertNotIn(closed, {s.business.gmap_id for s in result.result.itinerary.stops})

    def test_demo_payload_explains_long_required_meal_wait(self):
        payload = App('', demo=True).plan({'start_time':'15:00', 'required_meals':['Dinner'],
            'interests':['food'], 'max_stops':1, 'budget':70, 'travel_mode':'walking'})
        stop = payload['days'][0]['stops'][0]
        self.assertGreater(stop['waiting_min'], 30)
        self.assertIn('required dinner', stop['waiting_reason'].lower())


if __name__ == '__main__':
    unittest.main()
