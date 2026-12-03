"""Read-only prototype contract adapter; no customer authorization or controls."""
import asyncio
import datetime as dt
import json
import math
import threading
from pathlib import Path

CONTRACT = json.loads((Path(__file__).resolve().parents[2] / 'dist/readonly-contract.json').read_text())
SIGNALS = {s['key']: s for s in CONTRACT['signals']}
PATHS = {k: s['vssPath'] for k, s in SIGNALS.items()}


def normalize(key, sample, now, connected):
    sample = sample if isinstance(sample, dict) else {}
    value, observed = sample.get('value'), sample.get('observedAt')
    spec = SIGNALS[key]
    quality, reason = 'valid', None
    if value is None or observed is None:
        quality, reason = 'unavailable', 'missing_sample'
    elif ((spec['valueType'] == 'number' and
           (type(value) not in (int, float) or not 0 <= value <= 100 or not math.isfinite(value)))
          or (spec['valueType'] == 'boolean' and type(value) is not bool)):
        quality, reason = 'invalid', 'type_or_range'
    else:
        try:
            stamp = dt.datetime.fromisoformat(observed.replace('Z', '+00:00'))
            if stamp.tzinfo is None:
                raise ValueError('timezone required')
            age_ms = (now - stamp).total_seconds() * 1000
            if age_ms < 0:
                quality, reason = 'invalid', 'future_timestamp'
            elif not connected or age_ms > spec['staleAfterMs']:
                quality, reason = 'stale', 'disconnected' if not connected else 'expired_sample'
        except (TypeError, ValueError, AttributeError, OverflowError):
            quality, reason = 'invalid', 'malformed_timestamp'
    return {'value': value if quality in ('valid', 'stale') else None,
            'observedAt': observed if isinstance(observed, str) else None,
            'receivedAt': sample.get('receivedAt'),
            'quality': quality, 'reason': reason,
            'source': {'kind': 'synthetic-kuksa', 'path': spec['vssPath']}}


def error_kind(error):
    """Unknown failures fail closed; only known transport failures retain cache."""
    if isinstance(error, (TimeoutError, asyncio.TimeoutError, ConnectionError)):
        return 'disconnected'
    codes = []
    item = getattr(error, 'error', None)
    if isinstance(item, dict):
        codes.append(item.get('code'))
    for item in getattr(error, 'errors', []) or []:
        if isinstance(item, dict) and isinstance(item.get('error'), dict):
            codes.append(item['error'].get('code'))
    code = getattr(error, 'code', None)
    if callable(code):
        try:
            v = code().value
            codes.append(v[0] if isinstance(v, tuple) else v)
        except (AttributeError, TypeError, ValueError):
            pass
    if any(c in (7, 16, 401, 403) for c in codes):
        return 'access_denied'
    if codes and all(c in (4, 14, 503, 504) for c in codes):
        return 'disconnected'
    return 'source_error'


class StatusStore:
    def __init__(self, reader, clock=None):
        self.reader = reader
        self.clock = clock or (lambda: dt.datetime.now(dt.timezone.utc))
        self.cache = {}
        self.lock = threading.Lock()

    def snapshot(self):
        # Serialize upstream reads and cache updates: an old in-flight read cannot
        # restore values after a later access-denied request cleared the cache.
        with self.lock:
            state = 'connected'
            try:
                values = self.reader()
                if not isinstance(values, dict):
                    raise ValueError('invalid upstream response')
                received = self.clock().isoformat()
                self.cache = {k: {**s, 'receivedAt': received}
                              for k, s in values.items() if k in SIGNALS and isinstance(s, dict)}
            except Exception as error:
                state = error_kind(error)
                if state != 'disconnected':
                    self.cache = {}
            now = self.clock()
            signals = {k: normalize(k, self.cache.get(k), now, state == 'connected') for k in SIGNALS}
            available = any(s['quality'] in ('valid', 'stale') for s in signals.values())
            status = 403 if state == 'access_denied' else 200 if available else 503
            return status, {'contractVersion': CONTRACT['contractVersion'],
                            'scope': 'local-synthetic-prototype; not customer API',
                            'source': 'KUKSA 0.7.2 / TLS + scoped JWT / synthetic feed',
                            'connected': state == 'connected', 'connectionState': state,
                            'generatedAt': now.isoformat(),
                            'receivedAt': now.isoformat(),  # legacy UI field; use generatedAt
                            'signals': signals}
