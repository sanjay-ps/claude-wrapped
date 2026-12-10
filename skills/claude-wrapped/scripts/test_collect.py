#!/usr/bin/env python3
"""Self-check for the parts that guard privacy and read odd text. Run: python3 test_collect.py"""
import sys, os
sys.argv = ['collect.py', os.devnull]
sys.path.insert(0, os.path.dirname(__file__))
from collect import safe, hide, model_name, programs
from draft import compact, book, delta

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
print('ok')
