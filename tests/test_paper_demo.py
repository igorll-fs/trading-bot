import asyncio
import os
import unittest
from decimal import Decimal
from unittest.mock import patch

from backend.bot.paper_demo import DemoReadOnly, paper_quote_balance, public_paper_fields, validate_demo_environment


DEMO = {'PAPER_DEMO': 'true', 'PAPER_TRADE': 'true', 'DB_NAME': 'trading_paper_brl',
        'MONGO_URL': 'mongodb://127.0.0.1:27743',
        'PAPER_INITIAL_BRL': '21342.34', 'PAPER_BRL_PER_USDT': '5.7629847540'}


class PaperDemoTest(unittest.TestCase):
    def test_seed_is_converted_then_round_trips_to_exact_brl_cents(self):
        with patch.dict(os.environ, DEMO, clear=True):
            validate_demo_environment()
            quote = paper_quote_balance()
            self.assertLess(quote, 4000)
            self.assertEqual(Decimal(str(public_paper_fields(quote)['balance_brl'])), Decimal('21342.34'))
            self.assertEqual(public_paper_fields(quote)['paper_initial_brl'], 21342.34)

    def test_invalid_demo_environment_is_rejected(self):
        for override in ({'PAPER_TRADE': 'false'}, {'KRAKEN_API_SECRET': 'synthetic'},
                         {'MONGO_URL': 'mongodb://db.example.invalid:27017'},
                         {'DB_NAME': 'prod'}, {'PAPER_BRL_PER_USDT': 'NaN'},
                         {'PAPER_BRL_PER_USDT': '0'}, {'PAPER_INITIAL_BRL': '0.001'}):
            with self.subTest(override=override), patch.dict(os.environ, DEMO | override, clear=True):
                with self.assertRaises(ValueError):
                    validate_demo_environment()

    def test_legacy_paper_balance_is_unchanged(self):
        with patch.dict(os.environ, {'PAPER_TRADE_BALANCE': '8000'}, clear=True):
            self.assertEqual(paper_quote_balance(), 8000)
            self.assertEqual(public_paper_fields(8000), {})

    def test_asgi_allows_only_public_reads_in_demo(self):
        async def request(method, path):
            responses = []
            entered = []
            async def send(message):
                responses.append(message)
            async def app(scope, receive, send):
                entered.append(True)
                await send({'type': 'http.response.start', 'status': 200, 'headers': []})
            await DemoReadOnly(app)({'type': 'http', 'method': method, 'path': path}, None, send)
            return responses[0]['status'], entered
        with patch.dict(os.environ, DEMO, clear=True):
            for method, path, allowed in [('GET', '/api/bot/status', True), ('GET', '/api/realtime', True),
                                          ('POST', '/api/bot/control', False), ('PATCH', '/api/config', False),
                                          ('GET', '/api/config', False), ('GET', '/docs', False),
                                          ('GET', '/api/unknown', False)]:
                with self.subTest(method=method, path=path):
                    self.assertEqual(asyncio.run(request(method, path)), (200, [True]) if allowed else (403, []))
