"""Isolated local TLS/JWT verification. Runtime secrets are never written to source."""
import asyncio,datetime,ipaddress,json,os,subprocess,tempfile,time,sys
from pathlib import Path
import jwt,grpc
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from kuksa_client.grpc import Datapoint,VSSClientError
from kuksa_client.grpc.aio import VSSClient
from verify import PATHS,initial_values
ROOT=Path(__file__).resolve().parent

def setup():
    path=Path(tempfile.mkdtemp(prefix='sev-kuksa-secure-',dir='/private/tmp'))
    os.chmod(path,0o700)
    now=datetime.datetime.now(datetime.timezone.utc)
    def key():return rsa.generate_private_key(public_exponent=65537,key_size=2048)
    ca=key();server=key();signer=key()
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'SEV local test CA')])
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(ca.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1)).not_valid_after(now+datetime.timedelta(days=1)).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).sign(ca,hashes.SHA256()))
    leaf=(x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'localhost')])).issuer_name(name).public_key(server.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1)).not_valid_after(now+datetime.timedelta(days=1)).add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost'),x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False).add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True).sign(ca,hashes.SHA256()))
    files={'ca.pem':cert.public_bytes(serialization.Encoding.PEM),'server.pem':leaf.public_bytes(serialization.Encoding.PEM),'server.key':server.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()),'jwt.pub':signer.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo),'vss.json':(ROOT/'vss.json').read_bytes()}
    for n,b in files.items(): (path/n).write_bytes(b);os.chmod(path/n,0o600)
    def token(scope,exp=None,aud='kuksa.val',signing_key=signer):
        t=int(time.time());return jwt.encode({'sub':'sev-local-test','iss':'sev-test','aud':[aud],'iat':t,'exp':exp or t+3600,'scope':scope},signing_key,algorithm='RS256')
    reader=token(' '.join('read:'+p for p in PATHS.values()))
    provider=token(' '.join('provide:data:'+p for p in PATHS.values()))
    for n,v in [('reader.token',reader),('provider.token',provider)]: (path/n).write_text(v);os.chmod(path/n,0o600)
    return path,token,reader,provider,key

async def tests(path,token,reader,provider,key,results):
    def client(tok=reader,secure=True,name=None):
        return VSSClient('127.0.0.1',55557,token=tok,root_certificates=path/'ca.pem' if secure else None,ensure_startup_connection=False,tls_server_name=name)
    async def get(tok=reader,secure=True,name=None,signal=None):
        async with client(tok,secure,name) as c:return await c.get_current_values([signal or PATHS['battery.soc']],timeout=3)
    def record(id,detail):results.append({'id':id,'status':'passed','detail':detail})
    async def denied(id,call,allowed):
        try:await asyncio.wait_for(call(),5)
        except VSSClientError as e:
            codes=([e.error['code']] if 'code' in e.error else [])+[item['error']['code'] for item in e.errors if 'code' in item.get('error',{})]
            assert codes and all(code in allowed for code in codes),(id,codes)
            record(id,'Rejected with SDK/broker codes '+str(codes));return
        except grpc.RpcError as e:
            code=e.code().value[0];assert code in allowed,(id,code)
            record(id,'Rejected with SDK/broker code '+str(code));return
        raise AssertionError(id+' unexpectedly allowed')
    # Confirm TLS transport readiness before counting denial tests.
    for i in range(30):
        try:
            async with client(provider) as p:
                await p.set_current_values({k:Datapoint(v) for k,v in initial_values().items()},timeout=2)
            break
        except Exception:
            if i==29:raise
            await asyncio.sleep(.5)
    async with client() as r:
        actual=await r.get_current_values(list(PATHS.values()),timeout=3)
        assert all(actual[k].value==v for k,v in initial_values().items())
    record('SEC-T01','Trusted TLS + scoped provider + reader: all 11 values match')
    await denied('SEC-T02',lambda:get(None),{7,16,401,403})
    await denied('SEC-T03',lambda:get(token('read:Vehicle',exp=int(time.time())-3600)),{7,16,401,403})
    await denied('SEC-T04',lambda:get(token('read:Vehicle',aud='wrong-service')),{7,16,401,403})
    await denied('SEC-T05',lambda:get(token('read:Vehicle',signing_key=key())),{7,16,401,403})
    await denied('SEC-T06',lambda:get(token('read:'+PATHS['battery.soc']),signal=PATHS['doors.frontLeft.isOpen']),{7,16,401,403})
    async def write_current():
        async with client() as c:await c.set_current_values({PATHS['battery.soc']:Datapoint(99.0)},timeout=3)
    await denied('SEC-T07',write_current,{7,16,401,403})
    async def write_target(tok=reader):
        async with client(tok) as c:await c.set_target_values({PATHS['doors.frontLeft.isLocked']:Datapoint(False)},timeout=3)
    await denied('SEC-T08',write_target,{7,16,401,403})
    await denied('SEC-T09',lambda:write_target(provider),{7,16,401,403})
    await denied('SEC-T10',lambda:get(reader,False),{14})
    await denied('SEC-T11',lambda:get(reader,True,'wrong-host.invalid'),{14})
    # A new RPC after expiry on an existing channel must be denied.
    short=token('read:'+PATHS['battery.soc'],exp=int(time.time())+3)
    async with client(short) as c:
        await c.get_current_values([PATHS['battery.soc']],timeout=3)
        await asyncio.sleep(5)
        await denied('SEC-T12',lambda:c.get_current_values([PATHS['battery.soc']],timeout=3),{7,16,401,403})
    assert (await get())[PATHS['battery.soc']].value==70.0
    record('SEC-T13','Denied write did not change SOC; valid reader still works')
    return results

if __name__=='__main__':
    path,token,reader,provider,key=setup()
    env={**os.environ,'SEV_SECURE_RUNTIME':str(path)}
    compose=['docker','compose','-f',str(ROOT/'compose.secure.yaml')]
    report={'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'failed','checks':[],'scope':'local broker TLS/JWT; synthetic data; not customer login or production PKI'}
    try:
        subprocess.run(compose+['up','-d'],env=env,check=True,capture_output=True,timeout=90)
        asyncio.run(tests(path,token,reader,provider,key,report['checks']));report['status']='passed'
    except Exception as e:
        report['error']=type(e).__name__+': '+str(e)
    finally:
        (ROOT/'security-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
        # Active TLS broker retained for the local viewer; only public runtime path is printed.
        print(json.dumps(report,ensure_ascii=False,indent=2));print('Runtime directory:',path)

    sys.exit(0 if report['status']=='passed' else 1)
