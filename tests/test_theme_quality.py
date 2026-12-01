"""Semantic regressions independent of the twenty observed AI ratings."""
from dataclasses import replace
import unittest

from planner.agent import plan_with_checks
from planner.checker import check_itinerary
from planner.optimizer import improve_route, schedule
from planner.planner import Request, Itinerary, Stop, build_plan
from planner.preferences import activity_family, planning_notes
from planner.server import App
from test_planner import biz


class ThemeQualityTests(unittest.TestCase):
    def plan(self, bs, req):
        result=plan_with_checks(bs,{b.gmap_id:b for b in bs},req)
        self.assertIsNotNone(result.itinerary)
        self.assertEqual(check_itinerary(result.itinerary,{b.gmap_id:b for b in bs}),[])
        return result.itinerary

    def test_nightlife_scheduled_in_evening_and_optimizer_keeps_it_there(self):
        bs=[biz(str(i),42.3601+i*.001,-71.0589,'10AM–11PM',cats=('Bar',),price='$') for i in range(3)]
        req=Request('Saturday',('nightlife',),60,max_stops=2)
        it=self.plan(bs,req)
        self.assertTrue(all(s.start_min>=17*60 for s in it.stops))
        self.assertTrue(all(s.start_min>=17*60 for s in improve_route(it).stops))
        self.assertTrue(all(s.start_min>=17*60 for s in schedule(it.stops,req,None).stops))
        self.assertIn('evening', ' '.join(planning_notes(it,req)).lower())

    def test_daytime_only_window_does_not_return_morning_bar_as_nightlife(self):
        b=biz('bar',42.3601,-71.0589,'Open 24 hours',cats=('Bar',))
        req=Request('Saturday',('nightlife',),50,end_min=16*60)
        self.assertEqual(build_plan([b],req).stops,[])
        self.assertIn('cannot fit', ' '.join(planning_notes(None,req)))

    def test_specialist_culture_beats_far_more_popular_generic_park(self):
        museum=biz('museum',42.3601,-71.0589,'9AM–6PM',cats=('Art museum','Museum'),reviews=100)
        park=biz('park',42.3602,-71.0589,'Open 24 hours',cats=('Park','Tourist attraction'),reviews=100000)
        it=self.plan([park,museum],Request('Saturday',('culture',),30,max_stops=1))
        self.assertEqual(it.stops[0].business.gmap_id,'museum')

    def test_park_still_eligible_for_broad_culture_when_no_specialist_fits(self):
        park=biz('park',42.3601,-71.0589,'Open 24 hours',cats=('Park','Tourist attraction'))
        it=self.plan([park],Request('Saturday',('culture',),30,max_stops=1))
        self.assertIn('broad tourist', ' '.join(planning_notes(it,it.request)))

    def test_culture_day_prefers_distinct_art_and_history_experiences(self):
        bs=[biz('art-a',42.3601,-71.0589,'9AM–6PM',cats=('Art museum','Museum'),reviews=800),
            biz('art-b',42.3601,-71.0589,'9AM–6PM',cats=('Art museum','Museum'),reviews=700),
            biz('history',42.3601,-71.0589,'9AM–6PM',cats=('History museum','Museum'),reviews=500)]
        it=self.plan(bs,Request('Saturday',('culture',),60,max_stops=2))
        self.assertEqual({activity_family(s.business,s.interest) for s in it.stops},{'art','history'})

    def test_food_day_adds_real_snack_variety_and_keeps_lunch(self):
        bs=[biz('bakery',42.3601,-71.0589,'9AM–6PM',cats=('Bakery',),price='$',reviews=200),
            biz('cafe',42.3601,-71.0589,'9AM–6PM',cats=('Cafe',),price='$',reviews=150),
            biz('lunch',42.3601,-71.0589,'11AM–8PM',price='$',reviews=100)]
        it=self.plan(bs,Request('Saturday',('food',),40,max_stops=4,required_meals=('Lunch',)))
        self.assertEqual(len(it.stops),3)
        self.assertEqual([s.meal for s in it.stops if s.meal],['Lunch'])
        self.assertEqual(sum(not s.meal for s in it.stops),2)
        self.assertLessEqual(it.total_cost,40)
        self.assertIsNotNone(schedule(it.stops,it.request,None))

    def test_snack_cannot_satisfy_required_lunch(self):
        cafe=biz('cafe',42.3601,-71.0589,'Open 24 hours',cats=('Cafe',),price='$')
        req=Request('Saturday',('food',),40,required_meals=('Lunch',))
        self.assertIsNone(plan_with_checks([cafe],{'cafe':cafe},req).itinerary)

    def test_unlabelled_full_restaurant_and_after_hours_snack_are_rejected(self):
        restaurant=biz('restaurant',42.3601,-71.0589,'Open 24 hours',price='$')
        cafe=biz('cafe',42.3601,-71.0589,'Open 24 hours',cats=('Cafe',),price='$')
        req=Request('Saturday',('food',),40)
        for b,start in [(restaurant,12*60),(cafe,18*60)]:
            stop=Stop(b,'food',start,start,start+60,0,12,'test',meal='')
            self.assertIn('meal_time',[v.rule for v in check_itinerary(Itinerary(req,[stop]),{b.gmap_id:b})])

    def test_secondary_cafe_tag_does_not_turn_a_park_into_a_snack_stop(self):
        park=biz('park-cafe',42.3601,-71.0589,'Open 24 hours',cats=('Park','Cafe'),price='$')
        req=Request('Saturday',('food',),40)
        stop=Stop(park,'food',12*60,12*60,13*60,0,12,'test',meal='')
        self.assertIn('meal_time',[v.rule for v in check_itinerary(Itinerary(req,[stop]),{park.gmap_id:park})])

    def test_recovery_notes_include_interests_already_completed(self):
        app=App('',demo=True)
        p=app.plan({'interests':['food','culture'],'required_meals':['Lunch'],'budget':80})
        stops=p['days'][0]['stops']
        count=next(i+1 for i,s in enumerate(stops) if s['meal']=='Lunch')
        self.assertLess(count,len(stops))
        revised=app.replan({'plan_id':p['plan_id'],'day_index':0,'completed_count':count,
            'current_time':stops[count-1]['end'],'closed_ids':[stops[-1]['dataset_id']]})
        self.assertTrue(revised['days'][0]['planned'])
        notes=' '.join(revised['days'][0]['planning_notes'])
        self.assertNotIn('No visit for food',notes)
        self.assertNotIn('No visit for culture',notes)


if __name__=='__main__':
    unittest.main()
