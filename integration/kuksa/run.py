"""Run only this project's broker; preserve existing Docker workloads."""
import asyncio, datetime, json, subprocess, sys, time, tempfile, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
report={'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'broker':'0.7.2','sdk':'0.6.0','vss':'5.0 subset','status':'blocked','checks':[],
        'scope':'loopback synthetic data; no TLS/JWT or vehicle validation'}
cmd=['docker','compose','-f',str(ROOT/'compose.yaml'),'-p','sev-kuksa-readonly']
started=False
stage='docker_preflight'
runtime=tempfile.TemporaryDirectory(prefix='sev-kuksa-',dir='/private/tmp' if sys.platform=='darwin' else None)
schema=Path(runtime.name)/'vss.json'
schema.write_bytes((ROOT/'vss.json').read_bytes())
os.environ['SEV_KUKSA_SCHEMA']=str(schema)
try:
    subprocess.run(['docker','version','--format','{{.Server.Version}}'],check=True,capture_output=True,text=True,timeout=20)
    stage='broker_start'
    # Mark before up so partial creation is cleaned up too.
    started=True
    subprocess.run(cmd+['up','-d'],check=True,capture_output=True,text=True,timeout=180)
    stage='broker_readiness'
    from kuksa_client.grpc.aio import VSSClient
    async def ready():
        deadline=time.monotonic()+20
        while True:
            try:
                async with VSSClient('127.0.0.1',55556) as client:
                    await asyncio.wait_for(client.get_server_info(),2)
                    return
            except Exception:
                if time.monotonic()>deadline: raise TimeoutError('Broker gRPC not ready')
                await asyncio.sleep(.5)
    asyncio.run(ready())
    stage='integration'
    from verify import verify
    report['checks']=asyncio.run(asyncio.wait_for(verify(),25))
    report['status']='passed'
except Exception as e:
    report['stage']=stage
    report['reason']=type(e).__name__+': '+str(e)
    if isinstance(e,subprocess.CalledProcessError): report['detail']=(e.stderr or '')[-2000:]
    if stage=='integration': report['status']='failed'
finally:
    if started:
        try:
            logs=subprocess.run(cmd+['logs','--no-color'],capture_output=True,text=True,timeout=15)
            (ROOT/'broker.log').write_text(logs.stdout+logs.stderr)
            subprocess.run(cmd+['down'],capture_output=True,check=True,timeout=30)
        except Exception as e: report['cleanupWarning']=str(e)
    runtime.cleanup()
    (ROOT/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))
sys.exit(0 if report['status']=='passed' else 1)
