import json
import time
import unittest
from unittest.mock import patch
import urllib.error

from planner.cloud_state import CloudState, CloudStateError, encode, decode
from planner.demo import businesses
from planner.server import App


class FakeCloudState(CloudState):
    """Share a simulated object store across app instances without any cloud calls."""
    def __init__(self):
        super().__init__('test-trip-state')
        self.objects={}

    def _read(self,name):
        value=self.objects.get(name)
        return (json.loads(value[0]),str(value[1])) if value else (None,'0')

    def _write(self,name,value,generation='0'):
        current=self.objects.get(name)
        expected=str(current[1]) if current else '0'
        if generation!=expected:
            raise urllib.error.HTTPError('https://example.invalid',412,'precondition',{},None)
        self.objects[name]=(json.dumps(value),int(expected)+1)
        return {}


class CloudSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.app=App('',demo=True)
        self.store=FakeCloudState()
        self.app.cloud_state=self.store

    def test_plan_survives_fresh_app_instance_and_replans(self):
        p=self.app.plan(dict(day='Saturday',interests=['food','culture'],required_meals=['Lunch'],budget=80,travel_mode='walking'))
        original=p['days'][0]['stops']
        fresh=App('',demo=True)
        fresh.cloud_state=self.store
        revised=fresh.replan(dict(plan_id=p['plan_id'],completed_count=1,current_time=original[0]['end'],closed_ids=[original[1]['dataset_id']]))
        self.assertEqual(revised['recovery']['status'],'replanned')
        self.assertEqual(revised['days'][0]['stops'][0]['dataset_id'],original[0]['dataset_id'])
        self.assertTrue(revised['days'][0]['stops'][0]['completed'])
        self.assertNotIn(original[1]['dataset_id'],[s['dataset_id'] for s in revised['days'][0]['stops']])
        self.assertLessEqual(revised['total_cost'],80)

    def test_expired_snapshot_rejected_even_if_object_still_exists(self):
        token='a'*32
        self.store.objects['sessions/'+token+'.json']=(json.dumps({'created_at':time.time()-7201,'state':[]}),1)
        self.assertIsNone(self.store.load(token,self.app.catalog))
        self.assertIsNone(self.store.load('../invalid',self.app.catalog))

    def test_daily_budget_persists_across_limiter_restarts(self):
        self.assertTrue(self.store.take_daily(2))
        self.assertTrue(self.store.take_daily(2))
        self.assertFalse(self.store.take_daily(2))
        next_instance=FakeCloudState();next_instance.objects=self.store.objects
        self.assertFalse(next_instance.take_daily(2))

    def test_daily_counter_retries_generation_conflict_without_overwriting(self):
        original=self.store._write
        attempts=[]
        def collide(name,value,generation):
            attempts.append(1)
            if len(attempts)==1:
                self.store.objects[name]=(json.dumps({'count':1}),1)
                raise urllib.error.HTTPError('https://example.invalid',412,'conflict',{},None)
            return original(name,value,generation)
        with patch.object(self.store,'_write',side_effect=collide):
            self.assertTrue(self.store.take_daily(2))
        self.assertFalse(self.store.take_daily(2))

    def test_state_outage_fails_closed(self):
        with patch.object(self.store,'_read',side_effect=OSError('simulated outage')):
            with self.assertRaises(CloudStateError): self.store.take_daily(2)
            with self.assertRaises(CloudStateError): self.store.load('a'*32,self.app.catalog)

    def test_codec_only_accepts_known_types_and_catalog_records(self):
        b=businesses()[0]
        self.assertEqual(encode(b),{'record_id':b.gmap_id})
        self.assertIs(decode(encode(b),{b.gmap_id:b}),b)
        with self.assertRaises(ValueError): decode({'type':'Execute','fields':{}},{})
        with self.assertRaises(ValueError): decode({'type':'Execute','items':[]},{})
        with self.assertRaises(ValueError): encode(object())


if __name__=='__main__': unittest.main()
