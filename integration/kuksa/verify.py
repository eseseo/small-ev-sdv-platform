"""Local synthetic values only. No target writes or physical actuators."""
import asyncio
import json
from pathlib import Path
from kuksa_client.grpc import Datapoint
from kuksa_client.grpc.aio import VSSClient

ROOT = Path(__file__).resolve().parent
MAPPING = json.loads((ROOT / '../../dist/signal-mapping.json').read_text())
PATHS = {s['key']: s['path'] for s in MAPPING['signals'] if s['classification'] == '표준'}

def initial_values():
    return {path: (70.0 if key == 'battery.soc' else not key.endswith('isOpen'))
            for key, path in PATHS.items()}

async def verify():
    expected = initial_values()
    # Separate producer and consumer, even on a local unauthenticated test broker.
    async with VSSClient('127.0.0.1', 55556) as producer, VSSClient('127.0.0.1', 55556) as reader:
        await producer.set_current_values({p: Datapoint(v) for p,v in expected.items()}, timeout=5)
        actual = await reader.get_current_values(list(expected), timeout=5)
        assert set(actual) == set(expected), 'Missing signals'
        assert all(actual[p] is not None and actual[p].value == v for p,v in expected.items()), 'Readback mismatch'
        checks = [{'id':'K-R01', 'status':'passed', 'detail':f'{len(expected)} signals read back exactly'}]
        path = PATHS['battery.soc']
        stream = reader.subscribe_current_values([path], timeout=10)
        try:
            first = await asyncio.wait_for(anext(stream), 5)
            assert first[path].value == 70.0, 'Unexpected initial subscription value'
            await producer.set_current_values({path: Datapoint(71.0)}, timeout=5)
            async def changed():
                async for update in stream:
                    if path in update and update[path].value == 71.0:
                        return
                raise AssertionError('Subscription ended before change')
            await asyncio.wait_for(changed(), 5)
            checks.append({'id':'K-R02', 'status':'passed', 'detail':'Subscription observed 70 -> 71'})
        finally:
            await stream.aclose()
        updates = {PATHS['doors.frontLeft.isLocked']:False, PATHS['doors.frontLeft.isOpen']:False,
                   PATHS['charge.isCharging']:False, PATHS['charge.connectorConnected']:True}
        await producer.set_current_values({p:Datapoint(v) for p,v in updates.items()}, timeout=5)
        actual = await reader.get_current_values(list(updates), timeout=5)
        assert all(actual[p].value == v for p,v in updates.items()), 'Independent state mismatch'
        checks.append({'id':'K-R03', 'status':'passed', 'detail':'Closed/unlocked and connected/not charging remain distinct'})
        return checks

if __name__ == '__main__':
    print(json.dumps(asyncio.run(asyncio.wait_for(verify(), 25)), indent=2))
