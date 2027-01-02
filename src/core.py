import datetime
import json

import requests

GAMMA_URL = 'https://gamma-api.polymarket.com/markets'
DATA_URL = 'https://data-api.polymarket.com'
MODES = ('marketOdds', 'whaleTrades', 'leaderboard')
PERIODS = ('DAY', 'WEEK', 'MONTH', 'ALL')
ORDERS = ('PNL', 'VOL')
HEADERS = {'User-Agent': 'apify-polymarket-tool/0.1', 'Accept': 'application/json'}
MAX_OFFLINE = 5000


def _num(v):
    if isinstance(v, bool):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _list(v):
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return []
    return v if isinstance(v, list) else []


def _int_field(data, name, default, lo, hi):
    v = data.get(name, default)
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, bool) or not isinstance(v, int) or v < lo or v > hi:
        raise ValueError(f'"{name}" must be an integer between {lo} and {hi}')
    return v


def _market_row(m):
    outcomes = [str(o) for o in _list(m.get('outcomes'))]
    prices = [_num(p) for p in _list(m.get('outcomePrices'))]
    lead = None
    for i, p in enumerate(prices):
        if p is not None and (lead is None or p > prices[lead]):
            lead = i
    slug = m.get('slug')
    volume = _num(m.get('volumeNum'))
    if volume is None:
        volume = _num(m.get('volume'))
    liquidity = _num(m.get('liquidityNum'))
    if liquidity is None:
        liquidity = _num(m.get('liquidity'))
    return {
        'status': 'ok',
        'question': m.get('question'),
        'slug': slug,
        'url': f'https://polymarket.com/market/{slug}' if slug else None,
        'outcomes': outcomes,
        'prices': prices,
        'leadingOutcome': outcomes[lead] if lead is not None and lead < len(outcomes) else None,
        'leadingProbabilityPct': round(prices[lead] * 100, 2) if lead is not None else None,
        'volumeUsd': volume,
        'liquidityUsd': liquidity,
        'endDate': m.get('endDate'),
        'closed': bool(m.get('closed', False)),
    }


def _trade_row(t):
    size = _num(t.get('size'))
    price = _num(t.get('price'))
    ts = _num(t.get('timestamp'))
    when = None
    if ts is not None:
        if ts > 1e12:
            ts = ts / 1000
        when = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    value = round(size * price, 2) if size is not None and price is not None else None
    slug = t.get('slug')
    return {
        'status': 'ok',
        'tradeTime': when,
        'side': t.get('side'),
        'outcome': t.get('outcome'),
        'price': price,
        'shares': size,
        'valueUsd': value,
        'market': t.get('title'),
        'slug': slug,
        'url': f'https://polymarket.com/market/{slug}' if slug else None,
        'transactionHash': t.get('transactionHash'),
    }


def _leader_row(p, idx):
    rank = _num(p.get('rank'))
    vol = p.get('vol') if p.get('vol') is not None else p.get('volume')
    return {
        'status': 'ok',
        'rank': int(rank) if rank is not None else idx,
        'userName': p.get('userName') or p.get('name') or p.get('pseudonym'),
        'pnlUsd': _num(p.get('pnl')),
        'volumeUsd': _num(vol),
    }


def _get(url, params):
    r = requests.get(url, params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def run(data: dict) -> list[dict]:
    mode = data.get('mode', 'marketOdds')
    if mode not in MODES:
        raise ValueError('"mode" must be one of: ' + ', '.join(MODES))
    query = data.get('query', '')
    if query is None:
        query = ''
    if not isinstance(query, str) or len(query) > 200:
        raise ValueError('"query" must be a string of at most 200 characters')
    limit = _int_field(data, 'limit', 10, 1, 100)
    min_usd = _int_field(data, 'minTradeUsd', 10000, 100, 10_000_000)
    period = data.get('leaderboardPeriod', 'WEEK')
    if period not in PERIODS:
        raise ValueError('"leaderboardPeriod" must be one of: ' + ', '.join(PERIODS))
    order = data.get('leaderboardOrderBy', 'PNL')
    if order not in ORDERS:
        raise ValueError('"leaderboardOrderBy" must be PNL or VOL')
    offline = data.get('offlineData') or []
    if not isinstance(offline, list) or len(offline) > MAX_OFFLINE:
        raise ValueError(f'"offlineData" must be a JSON array of at most {MAX_OFFLINE} objects')
    if any(not isinstance(x, dict) for x in offline):
        raise ValueError('"offlineData" must contain only JSON objects')

    words = query.lower().split()

    if offline:
        raw = offline
    else:
        try:
            if mode == 'marketOdds':
                params = {'active': 'true', 'closed': 'false', 'order': 'volumeNum',
                          'ascending': 'false', 'limit': 500 if words else limit}
                raw = _get(GAMMA_URL, params)
            elif mode == 'whaleTrades':
                raw = _get(DATA_URL + '/trades', {'limit': min(500, limit * 5), 'filterType': 'CASH',
                                                  'filterAmount': min_usd, 'takerOnly': 'true'})
            else:
                raw = _get(DATA_URL + '/v1/leaderboard', {'category': 'OVERALL', 'timePeriod': period,
                                                          'orderBy': order, 'limit': limit})
        except (requests.RequestException, ValueError) as exc:
            return [{'status': 'error', 'message': 'Polymarket API request failed: ' + type(exc).__name__}]
    if isinstance(raw, dict):
        raw = raw.get('data') or raw.get('markets') or []
    if not isinstance(raw, list):
        return [{'status': 'error', 'message': 'Unexpected response format from Polymarket API'}]
    raw = [x for x in raw if isinstance(x, dict)]

    rows = []
    if mode == 'marketOdds':
        for m in raw:
            hay = ((m.get('question') or '') + ' ' + (m.get('slug') or '')).lower()
            if all(w in hay for w in words):
                rows.append(_market_row(m))
    elif mode == 'whaleTrades':
        for t in raw:
            row = _trade_row(t)
            if row['valueUsd'] is not None and row['valueUsd'] >= min_usd:
                rows.append(row)
    else:
        rows = [_leader_row(p, i + 1) for i, p in enumerate(raw)]

    rows = rows[:limit]
    if not rows:
        return [{'status': 'not_found', 'message': 'No Polymarket data matched the request'}]
    return rows
