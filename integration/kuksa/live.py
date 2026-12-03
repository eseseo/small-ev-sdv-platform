"""Loopback-only synthetic feed + read-only HTTP viewer, NOT a remote service."""
import argparse, asyncio, datetime, json, threading, time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from status_contract import PATHS, StatusStore
ROOT=Path(__file__).resolve().parent
RUNTIME=None
BROKER_PORT=55557
def broker(role):
    from kuksa_client.grpc.aio import VSSClient
    if RUNTIME is None: raise RuntimeError('TLS runtime required')
    return VSSClient('127.0.0.1',BROKER_PORT,root_certificates=RUNTIME/'ca.pem',token=(RUNTIME/(role+'.token')).read_text(),ensure_startup_connection=False)
async def feed():
    from kuksa_client.grpc import Datapoint
    from verify import initial_values
    i=0
    async with broker('provider') as client:
        while True:
            values=initial_values()
            values[PATHS['battery.soc']]=70.0+(i%2)
            values[PATHS['doors.frontLeft.isLocked']]=(i%2==0)
            values[PATHS['charge.isCharging']]=(i%2==0)
            stamp=datetime.datetime.now(datetime.timezone.utc)
            await client.set_current_values({p:Datapoint(v,stamp) for p,v in values.items()},timeout=3)
            print(f'Published synthetic frame {i}',flush=True)
            i+=1
            await asyncio.sleep(5)

async def read():
    async with broker('reader') as client:
        data=await client.get_current_values(list(PATHS.values()),timeout=3)
        return {key:{'value':data[path].value if data.get(path) else None,
                     'observedAt':data[path].timestamp.isoformat() if data.get(path) and data[path].timestamp else None}
                for key,path in PATHS.items()}
def read_sync():
    return asyncio.run(asyncio.wait_for(read(), 4))

class Handler(BaseHTTPRequestHandler):
    def send(self,status,payload,kind='application/json'):
        raw=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        # No permissive CORS and no arbitrary upstream/vehicle/path selection.
        port = self.server.server_port
        if self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}'):
            return self.send(403,{'error':'host denied'})
        if self.headers.get('Origin') not in (None,f'http://127.0.0.1:{port}',f'http://localhost:{port}'):
            return self.send(403,{'error':'origin denied'})
        if self.path in ('/','/live.html'):
            return self.send(200,(ROOT/'live.html').read_bytes(),'text/html')
        if self.path!='/api/status':return self.send(404,{'error':'not found'})
        status, payload = self.server.status_store.snapshot()
        self.send(status, payload)
    def do_POST(self):self.send(405,{'error':'read only'})
    do_PUT=do_POST
    do_PATCH=do_POST
    do_DELETE=do_POST
def make_server(port=8793, reader=read_sync, clock=None):
    server = ThreadingHTTPServer(('127.0.0.1',port), Handler)
    server.status_store = StatusStore(reader, clock)
    return server

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['feed','serve']);parser.add_argument('--runtime',type=Path,required=True);args=parser.parse_args();RUNTIME=args.runtime
    if args.mode=='feed':asyncio.run(feed())
    else:
        print('Local read-only viewer: http://127.0.0.1:8793',flush=True)
        make_server().serve_forever()
