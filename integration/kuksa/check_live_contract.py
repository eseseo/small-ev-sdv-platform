"""Disposable real KUKSA TLS/JWT -> SDK -> HTTP contract integration test."""
import asyncio
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid

from kuksa_client.grpc import Datapoint
from kuksa_client.grpc.aio import VSSClient
import live
from security import setup
from verify import initial_values, PATHS

ROOT = Path(__file__).resolve().parents[2]
IMAGE = 'ghcr.io/eclipse-kuksa/kuksa-databroker:0.7.2@sha256:27a134f15e3caf79156c72434123babb26e9b80bd5423434c85061d074f74658'
name = 'small-ev-contract-' + uuid.uuid4().hex[:10]
checks = []
runtime = None
server = None
created = False
report = {'checkedAt':dt.datetime.now(dt.timezone.utc).isoformat(), 'status':'failed',
          'scope':'Real pinned KUKSA 0.7.2 + SDK 0.6.0 + TLS/JWT + loopback HTTP; synthetic signals, not vehicle/customer authorization',
          'checks':checks}

def docker(*args):
    return subprocess.run(['docker', *args], check=True, capture_output=True, text=True, timeout=90).stdout.strip()

def record(id, detail):
    checks.append({'id':id, 'status':'passed', 'detail':detail})
    print(id + ' passed', flush=True)

def request():
    try:
        r = urllib.request.urlopen(f'http://127.0.0.1:{server.server_port}/api/status', timeout=8)
    except urllib.error.HTTPError as e:
        r = e
    with r:
        return r.status, json.load(r)

async def publish():
    for attempt in range(25):
        try:
            async with VSSClient('127.0.0.1', live.BROKER_PORT, token=provider,
                                 root_certificates=runtime/'ca.pem', ensure_startup_connection=False) as c:
                stamp = dt.datetime.now(dt.timezone.utc)
                await c.set_current_values({k:Datapoint(v,stamp) for k,v in initial_values().items()}, timeout=2)
            return
        except Exception:
            if attempt == 24: raise
            await asyncio.sleep(.3)

try:
    runtime, token, reader, provider, key = setup()
    docker('run','--detach','--name',name,'--cap-drop','ALL','--security-opt','no-new-privileges:true',
           '--publish','127.0.0.1::55555','--volume',str(runtime)+':/config:ro',IMAGE,
           '--address','0.0.0.0','--vss','/config/vss.json','--tls-cert','/config/server.pem',
           '--tls-private-key','/config/server.key','--jwt-public-key','/config/jwt.pub')
    created = True
    live.RUNTIME = runtime
    live.BROKER_PORT = int(docker('port',name,'55555/tcp').rsplit(':',1)[1])
    server = live.make_server(0)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    asyncio.run(publish())
    status, p = request()
    assert status == 200 and len(p['signals']) == 11
    assert all(s['quality']=='valid' for s in p['signals'].values()), p['connectionState']
    assert all(p['signals'][k]['value']==initial_values()[v] for k,v in PATHS.items())
    record('LIVE-C01','TLS/JWT provider writes 11 synthetic signals; actual HTTP reader returns matching valid values')
    previous = p['signals']['battery.soc']
    docker('stop','--time','1',name)
    status,p = request()
    assert status==200 and p['connectionState']=='disconnected', (status,p['connectionState'])
    assert all(s['quality']=='stale' for s in p['signals'].values())
    assert p['signals']['battery.soc']['observedAt']==previous['observedAt']
    assert p['signals']['battery.soc']['receivedAt']==previous['receivedAt']
    record('LIVE-C02','Actual broker stop classified as disconnected; cached samples stale and timestamps unchanged')
    docker('start',name);live.BROKER_PORT=int(docker('port',name,'55555/tcp').rsplit(':',1)[1]);asyncio.run(publish());status,p=request()
    assert status==200 and all(s['quality']=='valid' for s in p['signals'].values())
    record('LIVE-C03','Broker restart and republish recover all 11 current values')
    (runtime/'reader.token').write_text(token('read:'+PATHS['battery.soc']))
    status,p=request()
    assert status==403 and p['connectionState']=='access_denied', (status,p['connectionState'])
    assert all(s['value'] is None for s in p['signals'].values())
    record('LIVE-C04','Actual JWT scope denial from SDK becomes HTTP 403; entire cache cleared')
    docker('stop','--time','1',name);status,p=request()
    assert status==503 and all(s['value'] is None for s in p['signals'].values())
    record('LIVE-C05','Connection failure after denial does not resurrect cached values')
    docker('start',name);live.BROKER_PORT=int(docker('port',name,'55555/tcp').rsplit(':',1)[1]);asyncio.run(publish())
    (runtime/'reader.token').write_text(token('read:Vehicle',exp=int(time.time())-3600))
    status,p=request()
    assert status==403 and p['connectionState']=='access_denied', (status,p['connectionState'])
    record('LIVE-C06','Expired real JWT rejected and HTTP does not return cached values')
    (runtime/'reader.token').write_text(reader)
    status,p=request()
    assert status==200 and all(s['quality']=='valid' for s in p['signals'].values())
    record('LIVE-C07','Restoring authorized reader recovers normal query')
    report['status']='passed'
except Exception as e:
    # Never include exception bodies: SDK errors may include sensitive material.
    report['errorType']=type(e).__name__
    from status_contract import error_kind
    report['errorKind']=error_kind(e)
    print('Integration failed: '+type(e).__name__,flush=True)
finally:
    if server:
        server.shutdown();server.server_close()
    if created:
        try:
            docker('rm','--force',name)
        except Exception as e:
            report['cleanupErrorType']=type(e).__name__
            report['status']='failed'
    if runtime:
        shutil.rmtree(runtime)
    report['cleanup']='completed' if 'cleanupErrorType' not in report else 'failed'
    (ROOT/'dist/readonly-live-checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)
raise SystemExit(0 if report['status']=='passed' else 1)
