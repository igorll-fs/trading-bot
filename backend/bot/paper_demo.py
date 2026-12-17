"""Optional hosted paper demo; real trading remains outside this deployment."""

import os
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal('0.01')
DEMO_DB = 'trading_paper_brl'
PUBLIC_READS = frozenset({
    '/api/healthz', '/api/bot/status', '/api/performance', '/api/trades',
    '/api/sparkline', '/api/realtime', '/api/stream', '/api/market/prices',
    '/api/market/signals', '/api/market/btc-health', '/api/market/regime',
    '/api/market/monitored-coins', '/api/learning/stats',
    '/api/llm/status', '/api/llm/market-analyzer/status',
})


def demo_enabled():
    return os.getenv('PAPER_DEMO', '').strip().lower() == 'true'


def _positive_decimal(name):
    try:
        value = Decimal(os.getenv(name, ''))
        if not value.is_finite() or value <= 0:
            raise ValueError(f'{name} must be positive and finite')
        return value
    except InvalidOperation as exc:
        raise ValueError(f'{name} must be a decimal') from exc


def funding():
    initial = _positive_decimal('PAPER_INITIAL_BRL')
    rate = _positive_decimal('PAPER_BRL_PER_USDT')
    if initial != initial.quantize(CENT):
        raise ValueError('PAPER_INITIAL_BRL must be expressed in cents')
    return initial, rate


def validate_demo_environment():
    if not demo_enabled():
        return
    if os.getenv('PAPER_TRADE', '').strip().lower() != 'true':
        raise ValueError('Hosted paper demo requires explicit PAPER_TRADE=true')
    if os.getenv('DB_NAME') != DEMO_DB:
        raise ValueError('Hosted paper demo requires its dedicated database')
    if not re.fullmatch(r'mongodb://(?:127\.0\.0\.1|\[::1\]):[0-9]{1,5}/?', os.getenv('MONGO_URL', '')):
        raise ValueError('Hosted paper demo requires its own MongoDB on loopback')
    if any(os.getenv(key) for key in ('BINANCE_API_KEY', 'BINANCE_API_SECRET',
                                      'KRAKEN_API_KEY', 'KRAKEN_API_SECRET', 'TELEGRAM_BOT_TOKEN')):
        raise ValueError('Hosted paper demo must start without private exchange or Telegram credentials')
    funding()


def paper_quote_balance(default=8000):
    if not demo_enabled():
        return float(os.getenv('PAPER_TRADE_BALANCE', default))
    initial, rate = funding()
    return float(initial / rate)


def public_paper_fields(available):
    if not demo_enabled():
        return {}
    initial, rate = funding()
    brl = (Decimal(str(available)) * rate).quantize(CENT, rounding=ROUND_HALF_UP)
    return {'balance_brl': float(brl), 'paper_initial_brl': float(initial),
            'paper_brl_per_usdt': float(rate), 'paper_demo': True}


class DemoReadOnly:
    """Only the dashboard's enumerated read routes are exposed in demo mode."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (demo_enabled() and scope['type'] == 'http' and
                (scope['method'] not in ('GET', 'HEAD') or scope['path'] not in PUBLIC_READS)):
            await send({'type': 'http.response.start', 'status': 403,
                        'headers': [(b'content-type', b'application/json')]})
            await send({'type': 'http.response.body', 'body': b'{"detail":"Demo is read-only"}'})
            return
        await self.app(scope, receive, send)
