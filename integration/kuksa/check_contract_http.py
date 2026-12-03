"""Exercise the real HTTP handler with injected source faults, no live broker."""
import datetime as dt
import json
import threading
import urllib.request
import urllib.error
from pathlib import Path
from live import make_server
from status_contract import PATHS

now = dt.datetime(2026, 11, 26, tzinfo=dt.timezone.utc)
mode = {'values': {}, 'error': None}
checks = []

def reader():
    if mode['error']:
        raise mode['error']
    return mode['values']

def fresh():
    mode['error'] = None
    mode['values'] = {k:{'value':50 if k=='battery.soc' else False, 'observedAt':now.isoformat()} for k in PATHS}

class Denied(Exception):
    error = {'code': 403}

class RpcCode:
    value = (14, 'unavailable')

class Transport(Exception):
    def code(self): return RpcCode()

server = make_server(0, reader, lambda: now)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
base = f'http://127.0.0.1:{server.server_port}'

def request(method='GET', path='/api/status', headers=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(base+path, method=method, headers=headers or {}), timeout=6)
    except urllib.error.HTTPError as e:
        r = e
    with r:
        raw = r.read().decode()
        assert 'NaN' not in raw and 'Infinity' not in raw
        return r.code, json.loads(raw)

def record(name): checks.append({'id':name,'status':'passed'})

def expect_quality(value, stamp, expected, numeric=False):
    fresh()
    key = 'battery.soc' if numeric else 'doors.frontLeft.isOpen'
    mode['values'][key] = {'value':value,'observedAt':stamp}
    status, payload = request()
    assert status == 200 and len(payload['signals']) == 11
    assert payload['signals'][key]['quality'] == expected, (key, payload)
    if expected in ('invalid', 'unavailable'):
        assert payload['signals'][key]['value'] is None

try:
    mode['error'] = ConnectionError()
    status, p = request()
    assert status == 503 and len(p['signals']) == 11
    assert all(s['quality']=='unavailable' and s['value'] is None for s in p['signals'].values())
    record('HTTP-C01-cold-disconnect')
    fresh(); status,p=request()
    assert status==200 and all(s['quality']=='valid' for s in p['signals'].values())
    assert p['signals']['doors.frontLeft.isOpen']['value'] is False
    record('HTTP-C02-eleven-signals-and-false')
    for name,value,stamp,expected,numeric in [
        ('zero',0,now.isoformat(),'valid',True),
        ('max',100,now.isoformat(),'valid',True),
        ('range',101,now.isoformat(),'invalid',True),
        ('bool-as-soc',True,now.isoformat(),'invalid',True),
        ('number-as-bool',0,now.isoformat(),'invalid',False),
        ('nan',float('nan'),now.isoformat(),'invalid',True),
        ('malformed-time',True,'bad','invalid',False),
        ('future-time',True,(now+dt.timedelta(seconds=1)).isoformat(),'invalid',False),
        ('no-zone',True,'2026-11-26T00:00:00','invalid',False),
        ('missing-time',True,None,'unavailable',False),
        ('missing-value',None,now.isoformat(),'unavailable',False),
        ('boundary',True,(now-dt.timedelta(seconds=15)).isoformat(),'valid',False),
        ('over-boundary',True,(now-dt.timedelta(seconds=15.001)).isoformat(),'stale',False)]:
        expect_quality(value,stamp,expected,numeric);record('HTTP-value-'+name)
    fresh();del mode['values']['charge.isCharging'];status,p=request()
    assert len(p['signals'])==11 and p['signals']['charge.isCharging']['quality']=='unavailable'
    record('HTTP-C03-partial-missing')
    fresh();_,before=request();mode['error']=Transport();status,p=request()
    assert status==200 and not p['connected'] and all(s['quality']=='stale' for s in p['signals'].values())
    assert p['signals']['battery.soc']['observedAt']==before['signals']['battery.soc']['observedAt']
    assert p['signals']['battery.soc']['receivedAt']==before['signals']['battery.soc']['receivedAt']
    record('HTTP-C04-disconnect-cache-time-preserved')
    fresh();mode['values']['battery.soc']['value']=60;status,p=request()
    assert status==200 and p['connected'] and p['signals']['battery.soc']['value']==60
    record('HTTP-C05-reconnect')
    mode['error']=Denied();status,p=request()
    assert status==403 and all(s['value'] is None for s in p['signals'].values())
    mode['error']=ConnectionError();status,p=request()
    assert status==503 and all(s['value'] is None for s in p['signals'].values())
    record('HTTP-C06-permission-purges-cache')
    fresh();request();mode['error']=ValueError('unexpected');status,p=request()
    assert status==503 and p['connectionState']=='source_error' and all(s['value'] is None for s in p['signals'].values())
    record('HTTP-C07-unknown-fails-closed')
    for method,path,headers,expected in [('GET','/missing',{},404),('GET','/api/status',{'Host':'example.com'},403),('GET','/api/status',{'Origin':'https://example.com'},403)]+[(m,'/api/status',{},405) for m in ('POST','PUT','PATCH','DELETE')]:
        status,p=request(method,path,headers);assert status==expected
        record('HTTP-boundary-'+method+'-'+str(expected))
    result={'checkedAt':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'passed','scope':'Real loopback HTTP handler with injected source; no live KUKSA/TLS or vehicle validation','checks':checks}
    out=Path(__file__).resolve().parents[2]/'dist/readonly-runtime-checks.json'
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(f'{len(checks)} HTTP checks passed; injected source, not live broker')
finally:
    server.shutdown();server.server_close();thread.join(timeout=2)
