"""Disruption recovery, failure paths and request obligations (synthetic fixtures)."""
from dataclasses import replace
import time
import unittest
from unittest.mock import patch

from planner.agent import plan_with_checks
from planner.checker import check_itinerary
from planner.demo import businesses, DemoRouter
from planner.planner import Request, Itinerary, build_plan
from planner.recovery import replan_remaining
from planner.server import App, HttpError, build_request
from planner.routing import RoutingError


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.bs = businesses()
        self.catalog = {b.gmap_id: b for b in self.bs}
        self.router = DemoRouter()
        self.req = Request("Saturday", ("food", "culture"), 80, required_meals=("Lunch",))
        self.it = plan_with_checks(self.bs, self.catalog, self.req, router=self.router).itinerary
        self.assertIsNotNone(self.it)

    def test_closed_future_stop_replaced_completed_lunch_and_budget_retained(self):
        closed = self.it.stops[1].business.gmap_id
        r = replan_remaining(self.it, self.bs, self.catalog, completed_count=1,
                             now=self.it.stops[0].end_min, closed_ids=[closed], router=self.router)
        self.assertEqual(r.status, "replanned")
        self.assertIn("unavailable", [v.rule for v in r.before_violations])
        self.assertEqual(r.completed, self.it.stops[:1])
        self.assertEqual(r.remaining_request.budget, 80-self.it.stops[0].cost)
        self.assertEqual(r.remaining_request.end_min, self.req.end_min)
        ids = {s.business.gmap_id for s in r.result.itinerary.stops}
        self.assertNotIn(closed, ids)
        self.assertNotIn(self.it.stops[0].business.gmap_id, ids)
        self.assertFalse(check_itinerary(r.result.itinerary, self.catalog, self.router))
        self.assertEqual(sum(s.meal == "Lunch" for s in r.completed+r.result.itinerary.stops), 1)

    def test_expensive_replacement_does_not_unnecessarily_drop_later_visits(self):
        req = replace(self.req, budget=70)
        original = plan_with_checks(self.bs, self.catalog, req, router=self.router).itinerary
        closed = next(s.business.gmap_id for s in original.stops if s.meal == "Lunch")
        expensive = replace(self.bs[3], gmap_id="expensive", name="Expensive replacement", price="$$$", n_reviews=100000)
        bs = self.bs + [expensive]
        catalog = {b.gmap_id: b for b in bs}
        first = plan_with_checks(bs, catalog, replace(req, unavailable_ids=frozenset([closed])), router=self.router)
        self.assertIn("expensive", {s.business.gmap_id for s in first.itinerary.stops})
        r = replan_remaining(original, bs, catalog, completed_count=0, now=req.start_min, closed_ids=[closed], router=self.router)
        self.assertGreater(len(r.result.itinerary.stops), len(first.itinerary.stops))
        self.assertNotIn("expensive", {s.business.gmap_id for s in r.result.itinerary.stops})
        self.assertTrue(r.search_notes)
        self.assertFalse(check_itinerary(r.result.itinerary, catalog, self.router))
        self.assertLessEqual(sum(s.cost for s in r.result.itinerary.stops), req.budget)

    def test_late_start_catches_old_times_and_reschedules(self):
        r = replan_remaining(self.it, self.bs, self.catalog, completed_count=0,
                             now=12*60, router=self.router)
        self.assertIn("within_day", [v.rule for v in r.before_violations])
        self.assertEqual(r.status, "replanned")
        self.assertTrue(all(s.start_min >= 12*60 for s in r.result.itinerary.stops))

    def test_missing_required_meal_rejected_without_relaxing_window(self):
        req = replace(self.req, start_min=15*60, end_min=17*60)
        result = plan_with_checks(self.bs, self.catalog, req, router=self.router)
        self.assertIsNone(result.itinerary)
        self.assertIn("required_meal", [v.rule for v in result.attempts[-1]['violations']])

    def test_impossible_budget_no_checked_plan(self):
        result = plan_with_checks(self.bs, self.catalog, replace(self.req, budget=0), router=self.router)
        self.assertIsNone(result.itinerary)

    def test_bounded_rebuild_excludes_failed_record(self):
        actual_build = build_plan
        invalid = self.it
        calls = []
        def first_bad_then_real(bs, req, exclude, router):
            calls.append(exclude)
            return invalid if len(calls) == 1 else actual_build(bs, req, exclude, router)
        bad_id = invalid.stops[0].business.gmap_id
        changed_catalog = dict(self.catalog)
        changed_catalog[bad_id] = replace(changed_catalog[bad_id], hours={"Saturday": "Closed"})
        with patch('planner.agent.build_plan', side_effect=first_bad_then_real):
            r = plan_with_checks(self.bs, changed_catalog, self.req, router=self.router)
        self.assertIsNotNone(r.itinerary)
        self.assertGreater(len(r.attempts), 1)
        self.assertIn("open_hours", [v.rule for v in r.attempts[0]['violations']])
        self.assertIn(bad_id, calls[1])

    def test_all_routes_unreachable_rejects_plan(self):
        class Blocked(DemoRouter):
            def minutes_at(self, origin, destinations, *args):
                return [(float('inf'), 'unreachable') for _ in destinations]
        self.assertIsNone(plan_with_checks(self.bs, self.catalog, self.req, router=Blocked()).itinerary)

    def test_route_service_failure_is_explicit(self):
        class Failed(DemoRouter):
            def minutes_at(self, *args):
                raise RoutingError('Simulated route service outage')
        with self.assertRaises(RoutingError):
            replan_remaining(self.it, self.bs, self.catalog, completed_count=0, now=600, router=Failed())

    def test_closure_with_no_replacement_does_not_return_invalid_original(self):
        ids = [s.business.gmap_id for s in self.it.stops]
        r = replan_remaining(self.it, self.bs, self.catalog, completed_count=0, now=600,
                             closed_ids=list(self.catalog), router=self.router)
        self.assertEqual(r.status, 'no_checked_plan')
        self.assertIsNone(r.result.itinerary)
        self.assertTrue(r.before_violations)

    def test_finished_day_checks_endpoint_and_keeps_completed(self):
        it = replace(self.it, request=replace(self.req, end_point=(42.9, -73.5)))
        r = replan_remaining(it, self.bs, self.catalog, completed_count=len(it.stops),
                             now=it.stops[-1].end_min, router=self.router)
        self.assertEqual(r.status, 'no_checked_plan')
        self.assertIn('end_leg', [v.rule for v in r.result.attempts[0]['violations']])

    def test_original_search_area_is_retained_when_position_changes(self):
        r = replan_remaining(self.it, self.bs, self.catalog, completed_count=0, now=600,
                             current=[42.4, -71.05], router=self.router)
        self.assertEqual(r.remaining_request.area_anchor, self.req.anchor)
        self.assertEqual(r.remaining_request.anchor, (42.4, -71.05))
        self.assertEqual(r.remaining_request.radius_km, self.req.radius_km)

    def test_finished_day_at_deadline_is_valid_when_no_obligation_remains(self):
        r = replan_remaining(self.it, self.bs, self.catalog, completed_count=len(self.it.stops),
                             now=self.req.end_min, router=self.router)
        self.assertEqual(r.status, 'finished')
        self.assertEqual(r.completed, self.it.stops)

    def test_invalid_completion_position_and_time_rejected(self):
        for kwargs in [dict(completed_count=True, now=600), dict(completed_count=1, now=600),
                       dict(completed_count=0, now=600, current=[float('nan'), -71]),
                       dict(completed_count=1, now=850, closed_ids=[self.it.stops[0].business.gmap_id])]:
            with self.assertRaises(ValueError):
                replan_remaining(self.it, self.bs, self.catalog, router=self.router, **kwargs)


class RecoveryApiTests(unittest.TestCase):
    def setUp(self):
        self.app = App('', demo=True)
        self.body = dict(day='Saturday', interests=['food', 'culture'], required_meals=['Lunch'],
                         budget=80, travel_mode='walking')
        self.plan = self.app.plan(self.body)

    def test_saved_plan_recovery_and_repeat_preserve_completed(self):
        stops = self.plan['days'][0]['stops']
        update = dict(plan_id=self.plan['plan_id'], completed_count=1, current_time=stops[0]['end'], closed_ids=[stops[1]['dataset_id']])
        r = self.app.replan(update)
        self.assertEqual(r['recovery']['status'], 'replanned')
        self.assertTrue(r['days'][0]['stops'][0]['completed'])
        self.assertEqual(r['days'][0]['stops'][0]['dataset_id'], stops[0]['dataset_id'])
        r2 = self.app.replan(dict(plan_id=r['plan_id'], completed_count=1, current_time=stops[0]['end']))
        self.assertEqual(r2['recovery']['status'], 'replanned')
        self.assertNotIn(stops[1]['dataset_id'], [s['dataset_id'] for s in r2['days'][0]['stops']])
        self.assertLessEqual(r2['total_cost'], self.body['budget'])
        with self.assertRaises(HttpError):
            self.app.replan(dict(plan_id=r['plan_id'], completed_count=0, current_time='10:00'))

    def test_failed_revision_retains_completed_cost_and_original_for_retry(self):
        stops = self.plan['days'][0]['stops']
        r = self.app.replan(dict(plan_id=self.plan['plan_id'], completed_count=1,
                           current_time='19:59', closed_ids=[stops[1]['dataset_id']]))
        self.assertEqual(r['recovery']['status'], 'no_checked_plan')
        self.assertFalse(r['days'][0]['planned'])
        self.assertEqual(len(r['days'][0]['stops']), 1)
        self.assertEqual(r['total_cost'], stops[0]['cost'])
        self.assertEqual(r['plan_id'], self.plan['plan_id'])
        retry = self.app.replan(dict(plan_id=r['plan_id'], completed_count=1, current_time=stops[0]['end']))
        self.assertEqual(retry['recovery']['status'], 'replanned')

    def test_other_day_visits_not_reused(self):
        p = self.app.plan(dict(self.body, days=2, max_stops=2))
        first = p['days'][0]['stops']
        r = self.app.replan(dict(plan_id=p['plan_id'], completed_count=0, current_time='10:00', closed_ids=[first[0]['dataset_id']]))
        ids = [s['dataset_id'] for d in r['days'] for s in d['stops']]
        self.assertEqual(len(ids), len(set(ids)))

    def test_expired_and_malformed_requests(self):
        for body in [dict(plan_id='missing'), dict(plan_id=[]), dict(plan_id=self.plan['plan_id'], day_index=True)]:
            with self.assertRaises(HttpError): self.app.replan(body)
        token = self.plan['plan_id']
        state = self.app.sessions[token]
        self.app.sessions[token] = (time.monotonic()-7201,) + state[1:]
        with self.assertRaises(HttpError) as error: self.app.replan(dict(plan_id=token))
        self.assertEqual(error.exception.status, 410)

    def test_required_meal_api_validation_and_food_inclusion(self):
        req, *_ = build_request(dict(self.body, interests=['culture']), self.app.geocoder)
        self.assertIn('food', req.interests)
        for value in ['Lunch', [True], ['brunch']]:
            with self.assertRaises(HttpError):
                build_request(dict(self.body, required_meals=value), self.app.geocoder)


if __name__ == '__main__':
    unittest.main()
