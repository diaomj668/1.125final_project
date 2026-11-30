"""Private Cloud Storage snapshots for Cloud Run, using its service identity.

No browser credentials, service-account key files or unsafe pickle loading.
"""
from dataclasses import fields, is_dataclass
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .agent import PlanResult
from .checker import Violation
from .data import Business
from .planner import Request, Itinerary, Stop

TYPES = {c.__name__: c for c in (Request, Itinerary, Stop, PlanResult, Violation)}


class CloudStateError(Exception):
    pass


def encode(value):
    if isinstance(value, Business):
        return {'record_id': value.gmap_id}
    if is_dataclass(value):
        if type(value).__name__ not in TYPES:
            raise ValueError('Unsupported snapshot type')
        return {'type': type(value).__name__, 'fields': {f.name: encode(getattr(value, f.name)) for f in fields(value)}}
    if isinstance(value, (tuple, set, frozenset)):
        return {'type': type(value).__name__, 'items': [encode(x) for x in value]}
    if isinstance(value, list): return [encode(x) for x in value]
    if isinstance(value, dict): return {k: encode(v) for k,v in value.items()}
    if value is None or isinstance(value, (str, int, float, bool)): return value
    raise ValueError('Unsupported snapshot value')


def decode(value, catalog):
    if isinstance(value, list): return [decode(x, catalog) for x in value]
    if not isinstance(value, dict): return value
    if set(value) == {'record_id'}: return catalog[value['record_id']]
    if set(value) == {'type', 'items'}:
        constructor = {'tuple':tuple, 'set':set, 'frozenset':frozenset}.get(value['type'])
        if constructor is None: raise ValueError('Unsupported collection')
        return constructor(decode(x, catalog) for x in value['items'])
    if set(value) == {'type', 'fields'}:
        constructor = TYPES.get(value['type'])
        if constructor is None: raise ValueError('Unsupported snapshot type')
        return constructor(**{k:decode(v,catalog) for k,v in value['fields'].items()})
    return {k:decode(v,catalog) for k,v in value.items()}


class CloudState:
    def __init__(self, bucket):
        if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{1,220}[a-z0-9]', bucket):
            raise ValueError('Invalid state bucket')
        self.bucket = bucket
        self.access_token = None
        self.token_expires = 0
        self.lock = threading.Lock()

    def _token(self):
        with self.lock:
            if time.time() < self.token_expires: return self.access_token
            request = urllib.request.Request(
                'http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token',
                headers={'Metadata-Flavor':'Google'})
            with urllib.request.urlopen(request,timeout=5) as response: result=json.load(response)
            self.access_token=result['access_token']
            self.token_expires=time.time()+max(0,result['expires_in']-60)
            return self.access_token

    def _read(self, name):
        quoted=urllib.parse.quote(name,safe='')
        url=f'https://storage.googleapis.com/storage/v1/b/{self.bucket}/o/{quoted}'
        headers={'Authorization':'Bearer '+self._token()}
        try:
            with urllib.request.urlopen(urllib.request.Request(url+'?alt=media',headers=headers),timeout=10) as response:
                body=json.load(response); generation=response.headers.get('x-goog-generation')
            if generation is None:
                with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=10) as response:
                    generation=json.load(response)['generation']
                with urllib.request.urlopen(urllib.request.Request(url+'?alt=media&generation='+str(generation),headers=headers),timeout=10) as response:
                    body=json.load(response)
            return body,str(generation)
        except urllib.error.HTTPError as error:
            if error.code==404:
                error.close()
                return None,'0'
            raise

    def _write(self, name, value, generation='0'):
        query=urllib.parse.urlencode({'uploadType':'media','name':name,'ifGenerationMatch':generation})
        request=urllib.request.Request(f'https://storage.googleapis.com/upload/storage/v1/b/{self.bucket}/o?{query}',
            data=json.dumps(value,allow_nan=False).encode(),
            headers={'Authorization':'Bearer '+self._token(),'Content-Type':'application/json'},method='POST')
        with urllib.request.urlopen(request,timeout=10) as response: return json.load(response)

    def save(self, token, state):
        if not re.fullmatch(r'[A-Za-z0-9_-]{32}',token): raise ValueError('Invalid plan ID')
        try:
            self._write('sessions/'+token+'.json',{'created_at':time.time(),'state':encode(state)})
        except (OSError,ValueError,KeyError) as error:
            raise CloudStateError('Could not save this plan to cloud storage. Try again.') from error

    def load(self, token, catalog):
        if not re.fullmatch(r'[A-Za-z0-9_-]{32}',token): return None
        try:
            value,_=self._read('sessions/'+token+'.json')
            if value is None: return None
            age=time.time()-value['created_at']
            if not 0<=age<7200: return None
            return (time.monotonic()-age,*decode(value['state'],catalog))
        except (OSError,ValueError,KeyError,TypeError) as error:
            raise CloudStateError('Could not retrieve the saved plan. Try again.') from error

    def take_daily(self, limit):
        name='quota/'+time.strftime('%Y-%m-%d',time.gmtime())+'.json'
        try:
            for _ in range(8):
                value,generation=self._read(name)
                count=(value or {}).get('count',0)
                if count>=limit: return False
                try:
                    self._write(name,{'count':count+1},generation)
                    return True
                except urllib.error.HTTPError as error:
                    if error.code!=412: raise
                    error.close()
            raise CloudStateError('Chat is busy. Try again shortly.')
        except (OSError,ValueError,KeyError,TypeError) as error:
            raise CloudStateError('Chat budget could not be checked. Try again later.') from error
