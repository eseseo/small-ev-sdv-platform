"""Run with live.py serve + feed active. Tests the local read-only HTTP boundary."""
import datetime,json,urllib.request,urllib.error
from pathlib import Path
base='http://127.0.0.1:8793'
x=json.load(urllib.request.urlopen(base+'/api/status',timeout=8))
assert x['connected'] and len(x['signals'])==11
assert all(s['quality']=='valid' for s in x['signals'].values())
checks=[{'id':'W-R01','result':'passed','detail':'11 current signals from actual broker'}]
for method,path,headers,expect in [('POST','/api/status',{},405),('GET','/missing',{},404),('GET','/api/status',{'Origin':'https://example.com'},403),('GET','/api/status',{'Host':'example.com'},403)]:
    try:
        urllib.request.urlopen(urllib.request.Request(base+path,method=method,headers=headers),timeout=8)
        raise AssertionError('Unexpected success')
    except urllib.error.HTTPError as e:
        assert e.code==expect
        checks.append({'method':method,'path':path,'result':'passed','expectedStatus':expect})
report={'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':checks,'scope':'local HTTP only; not JWT/TLS or user authorization validation'}
Path(__file__).with_name('http-result.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
