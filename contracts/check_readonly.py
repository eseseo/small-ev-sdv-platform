"""Offline contract reference only; not wired into the running HTTP service."""
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def quality(value, observed_at, now, connected=True, numeric=False):
    if value is None or observed_at is None:
        return 'unavailable'
    valid = (type(value) in (float, int) and 0 <= value <= 100) if numeric else type(value) is bool
    if not valid:
        return 'invalid'
    try:
        stamp = dt.datetime.fromisoformat(observed_at.replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            return 'invalid'
        age = (now - stamp).total_seconds()
    except (ValueError, TypeError, AttributeError):
        return 'invalid'
    if age < 0:
        return 'invalid'
    return 'valid' if connected and age <= 15 else 'stale'


def check():
    contract = json.loads((ROOT/'dist/readonly-contract.json').read_text())
    mapping = json.loads((ROOT/'dist/signal-mapping.json').read_text())
    standard = {s['key']: s['path'] for s in mapping['signals'] if s['classification'] == '\uD45C\uC900'}
    assert len(contract['signals']) == 11
    assert {s['key']: s['vssPath'] for s in contract['signals']} == standard
    assert all(s['variants'] == ['Lite', 'Standard'] for s in contract['signals'])
    vss = json.loads((ROOT/'integration/kuksa/vss.json').read_text())
    # The pinned broker fixture must contain each of the mapped standard paths.
    def lookup(path):
        node = vss
        for part in path.split('.'):
            node = node[part]
            if 'children' in node:
                node = node['children']
        return node
    for path in standard.values():
        lookup(path)
    now = dt.datetime(2026, 11, 24, tzinfo=dt.timezone.utc)
    stamp = lambda seconds: (now-dt.timedelta(seconds=seconds)).isoformat()
    cases = [
        ('false-is-valid', False, stamp(0), True, False, 'valid'),
        ('soc-zero', 0, stamp(0), True, True, 'valid'),
        ('soc-maximum', 100, stamp(0), True, True, 'valid'),
        ('soc-boolean-denied', True, stamp(0), True, True, 'invalid'),
        ('soc-range', 101, stamp(0), True, True, 'invalid'),
        ('bool-number-denied', 0, stamp(0), True, False, 'invalid'),
        ('fresh-boundary', True, stamp(15), True, False, 'valid'),
        ('stale-boundary', True, stamp(15.001), True, False, 'stale'),
        ('disconnected-cache', True, stamp(0), False, False, 'stale'),
        ('missing-value', None, stamp(0), True, False, 'unavailable'),
        ('missing-time', True, None, True, False, 'unavailable'),
        ('future-time', True, stamp(-1), True, False, 'invalid'),
        ('malformed-time', True, 'bad', True, False, 'invalid'),
        ('no-timezone', True, '2026-11-24T00:00:00', True, False, 'invalid'),
        ('soc-nan', float('nan'), stamp(0), True, True, 'invalid'),
    ]
    checks = [{'id':'RO-C01', 'status':'passed', 'detail':'11 standard paths match mapping and pinned VSS fixture; both variants declared'}]
    for name, value, observed, connected, numeric, expected in cases:
        assert quality(value, observed, now, connected, numeric) == expected, name
        checks.append({'id':name, 'status':'passed'})
    checks.extend([{'id': key, 'status':'passed', 'detail':detail} for key,detail in [('RO-C02','type/range cases'),('RO-C03','freshness boundary cases'),('RO-C04','missing/disconnected/future/malformed time cases')]])
    result = {'status':'passed', 'scope':'offline contract reference, not deployed API or vehicle validation', 'checkedAt':dt.datetime.now(dt.timezone.utc).isoformat(), 'checks':checks}
    (ROOT/'dist/readonly-contract-checks.json').write_text(json.dumps(result, indent=2)+'\n')
    print('11 paths and 15 quality cases passed; reference only')


if __name__ == '__main__':
    check()
