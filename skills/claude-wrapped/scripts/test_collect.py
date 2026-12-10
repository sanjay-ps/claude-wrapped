#!/usr/bin/env python3
"""Self-check for the parts that guard privacy and read odd text. Run: python3 test_collect.py"""
import sys, os, json, base64, zlib
sys.argv = ['collect.py', os.devnull]
sys.path.insert(0, os.path.dirname(__file__))
from collect import safe, hide, model_name, programs
from draft import compact, book, delta, reel
from build import link, SITE
import qr

for ok in ('in short and simple terms', 'post it', 'commit and push', 'who are you', 'hi'):
    assert safe(ok), ok
for bad in ('fix https://x.io', 'open src/app.ts', 'see APP-1234', 'ask @dana', 'run npm_install', 'call getUser()', 'order 48213', 'look at foo.py'):
    assert not safe(bad), bad
assert '[hidden]' in hide('use sk-ant-abcdefghijklmnop1234 now') and '[hidden]' in hide('password: hunter22')
assert model_name('claude-opus-5-5-20261001') == 'Opus 5.5' and model_name('claude-fable-5') == 'Fable 5' and model_name('claude-haiku-4-5-20251001') == 'Haiku 4.5'
assert programs('FOO=1 grep x | head -3 && git status') == ['grep', 'head', 'git']
assert compact(71_748_700_725) == '71.7B' and compact(297_015_266) == '297M' and compact(950) == '950'
assert 'Gatsby' in book(51_000) and 'War and Peace' in book(2_000_000)
assert delta(3000, 1000, {'year': '2025'}) == '▲ 3.0× vs 2025' and delta(900, 1000, {'year': '2025'}).startswith('▼ 10%') and delta(5, None, {}) is None
story = {'title': 'Alex’s Claude Wrapped 2026', 'slides': [{'kind': 'bento', 'id': 'finale', 'title': 'Alex’s whole ==year==.', 'delta': '▲ 2.8× vs 2025', 'tiles': [['24.9B', 'tokens', 'l', 'hot']]}]}
url = link(story)
assert url.startswith(SITE + 'w/#s=') and '?' not in url and '=' not in url.split('#s=')[1], url  # after #, never ?s=; base64url without padding
packed = url.split('#s=')[1]
assert json.loads(zlib.decompress(base64.urlsafe_b64decode(packed + '=' * (-len(packed) % 4)), -15)) == story  # survives encode and decode
assert sum(n for _, n in reel(['start', 'prompts', 'days', 'uses', 'catchphrase', 'tokens', 'type', 'finale', 'share'])) == 30
assert reel(['start', 'tokens', 'finale']) == [['start', 3], ['tokens', 4], ['finale', 23]]  # a missing screen's time goes to the finale
# the QR code: ISO/IEC 18004's worked example ("01234567", 1-M) gives these error-correction codewords
assert qr.remainder([0x10, 0x20, 0x0C, 0x56, 0x61, 0x80] + [0xEC, 0x11] * 5, qr.divisor(10)) == [0xA5, 0x24, 0xD4, 0xC1, 0xED, 0x36, 0xC7, 0x87, 0x2C, 0x55]
g = qr.qr(SITE + 's/k3Xb9Qe2Lm')
assert len(g) == 33 and all(g[0][:7]) and all(g[-1][:7]) and all(g[0][-7:]) and not g[7][7]  # a short link is version 4, with its three finders
assert qr.png(g).startswith(b'\x89PNG')
print('ok')
