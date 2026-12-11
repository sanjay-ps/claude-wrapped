#!/usr/bin/env python3
"""Draft story.json from stats.json: 16 screens in five acts, every number and comparison filled in.
Usage: draft.py stats.json story.json [FirstName]
Claude then rewrites the type description with the person, and checks every quote before building."""
import json, re, sys, subprocess
from datetime import date

REPO = 'https://github.com/sanjay-ps/claude-wrapped'
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
FULL = 'January February March April May June July August September October November December'.split()
BOOKS = [(17000, 'The Little Prince'), (30000, 'Animal Farm'), (47000, 'The Great Gatsby'), (77000, 'Harry Potter and the Philosopher’s Stone'),
         (100000, 'To Kill a Mockingbird'), (206000, 'Moby-Dick'), (587000, 'War and Peace')]  # well-known approximate word counts
FAMILY = {'Opus': '#D97757', 'Fable': '#141413', 'Sonnet': '#6A9BCC', 'Haiku': '#788C5D'}
REEL = [('start', 3), ('prompts', 3), ('days', 4), ('uses', 4), ('catchphrase', 3), ('tokens', 4), ('type', 4), ('finale', 5)]  # the 30-second video
TYPES = [  # name, score (the highest wins), and the description it starts from; Claude rewrites it with the person
    ('The Simplifier', lambda s: use(s, 'Understanding') / .12, 'You treat Claude like a sharp colleague you trust to cut to the point. {Understanding} of your prompts ask why, or for it simpler.'),
    ('The Reviewer', lambda s: use(s, 'Reviewing') / .10, 'You read before you ship. {Reviewing} of your prompts are about reviews: Claude does the legwork, you make the call.'),
    ('The Debugger', lambda s: use(s, 'Fixing') / .20, 'When something breaks, you are already in it with Claude. {Fixing} of your prompts chase a bug.'),
    ('The Builder', lambda s: use(s, 'Building') / .22, 'You come to Claude to make things. {Building} of your prompts start something new.'),
    ('The Shipper', lambda s: use(s, 'Shipping') / .10, 'Talk turns into commits fast. {Shipping} of your prompts are about getting it out the door.'),
    ('The Inspector', lambda s: use(s, 'Testing') / .15, 'Nothing is done until it is checked. {Testing} of your prompts test or verify.'),
    ('The Architect', lambda s: use(s, 'Planning') / .07, 'You settle the shape before a line is written. {Planning} of your prompts plan first.'),
    ('The Conductor', lambda s: s['subagents'] / max(1, s['all_usage']['sessions']) / 1.0, 'You run Claude like a team: {subagents} subagents sent out, and the work comes back done.'),
    ('The Night Owl', lambda s: s['day_parts']['night'] / .12, 'Your best ideas arrive after dark: {night} of your prompts came after 10pm.'),
]


def main():
    s = json.load(open(sys.argv[1], encoding='utf-8'))
    who = sys.argv[3] if len(sys.argv) > 3 else git_name()
    a, h, t, prev = s['all_usage'], s['human'], s['all_usage']['tokens'], s.get('previous_year') or {}
    ranked = sorted(TYPES, key=lambda x: -x[1](s))
    slides = [cover(s, who, prev), prompts(s, prev), sessions(s, prev), days(s, prev), hours(s), uses(s), toolbox(s), top_skills(s), lines(s, prev),
              on_repeat(s), catchphrase(s), claude_voice(s), fun_facts(s), tokens(s, prev), models(s), kind(s, ranked), finale(s, who, ranked), share()]
    story = {'title': f"{who}'s Claude Wrapped {s['year']}", 'who': who, 'year': s['year'], 'repo': REPO,
             'slides': [{k: v for k, v in x.items() if v is not None} for x in slides if x]}
    story['reel'] = reel([x['id'] for x in story['slides']])
    json.dump(story, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('drafted', sys.argv[2], len(story['slides']), 'screens; type:', ranked[0][0])


# ---------- act 1: how much, how often ----------

def cover(s, who, prev):
    a = s['all_usage']; first = a['first_active_day']
    nth = int(s['year']) - int(s.get('first_year') or s['year']) + 1
    text = f"Your *{ordinal(nth)} year* with Claude. Here is how it went." if prev or nth > 1 else (f"It started on *{nice(first)}*: your first year with Claude. Here is everything since." if first else "Your year with Claude, from what this computer kept.")
    return {'kind': 'cover', 'id': 'start', 'seconds': 6, 'mood': 'clay', 'spark': 'tr', 'eyebrow': f"Claude Wrapped · {s['year']}",
            'title': f"{who},\nyour year\nwith ==Claude==", 'text': text}


def prompts(s, prev):
    h = s['human']
    return {'kind': 'stat', 'id': 'prompts', 'seconds': 6, 'mood': 'ivory', 'spark': 'bl', 'eyebrow': 'Prompts', 'number': f"{h['prompts']:,}", 'unit': 'prompts sent',
            'delta': delta(h['prompts'], prev.get('prompts'), prev), 'text': f"*{h['words_typed']:,}* words in all: {book(h['words_typed'])}."}


def sessions(s, prev):
    a = s['all_usage']; sm = a['sessions_by_month']
    if not sm: return None
    big = max(sm, key=sm.get)
    return {'kind': 'months', 'id': 'sessions', 'seconds': 8, 'mood': 'sand', 'eyebrow': 'Sessions',
            'title': f"=={a['sessions']:,} sessions==.\nThen =={FULL[int(big[5:]) - 1]}== happened.", 'delta': delta(a['sessions'], prev.get('sessions'), prev),
            'bars': [[MONTHS[int(k[5:]) - 1], v, str(v)] for k, v in sorted(sm.items())],
            'text': f"About *{round(a['sessions'] / max(1, a['active_days']))}* on every day you showed up. *{sm[big]}* in {FULL[int(big[5:]) - 1]} alone."}


def days(s, prev):
    a = s['all_usage']
    if not a['first_active_day'] or not a['daily_activity']: return None
    span = (date.fromisoformat(a['last_active_day']) - date.fromisoformat(a['first_active_day'])).days + 1
    return {'kind': 'heatmap', 'id': 'days', 'seconds': 8, 'mood': 'ivory', 'eyebrow': 'Every day', 'title': f"=={a['active_days']} days==\nwith Claude.",
            'delta': delta(a['active_days'], prev.get('active_days'), prev, days=True), 'days': a['daily_activity'],
            'text': f"That is *{round(a['active_days'] / span * 100)}%* of the days since your first one. Longest run: *{a['longest_streak']['days']} days* in a row."}


def hours(s):
    pk, parts = s['peak_slot'], sorted(s['day_parts'].items(), key=lambda kv: -kv[1])
    night = s['after_midnight']; span = max(1, s['human']['days_with_prompts'])
    r = night / span
    rate = 'now and then' if r < .35 else 'about one every other night' if r < .75 else 'about one a night' if r < 1.5 else f"about {round(r)} a night"
    return {'kind': 'clock', 'id': 'hours', 'seconds': 8, 'mood': 'ember', 'eyebrow': 'Your hours', 'title': f"You found your hour:\n=={pk['weekday']}s, {hour(pk['hour'])}==.",
            'grid': s['weekday_hour_grid_mon_sun'],
            'text': f"Your Claude day: *{pct(parts[0][1])}* {parts[0][0]}, {pct(parts[1][1])} {parts[1][0]}." + (f" And *{night}* prompts after midnight, {rate}." if night else '')}


# ---------- act 2: what you did together ----------

def uses(s):
    top = s['uses'][:3]
    return {'kind': 'uses', 'id': 'uses', 'seconds': 8, 'mood': 'sand', 'eyebrow': 'What you use Claude for', 'title': 'Your top ==3 uses==.',
            'rows': [[u['name'], u['what'], round(u['share'] * 100)] for u in top], 'text': 'Share of your prompts. One prompt can do more than one thing.'} if top else None


def toolbox(s):
    if not s['shell_programs']: return None
    t = s['shell_programs'][0]
    skill = None if top_skills(s) else (s.get('skills') or [None])[0]  # one skill here, unless it has a screen of its own
    return {'kind': 'terminal', 'id': 'toolbox', 'seconds': 8, 'mood': 'ember', 'eyebrow': 'Claude’s toolbox', 'title': f"Claude ran\n=={s['bash_commands']:,} commands==.",
            'window': 'claude — commands', 'rows': [[k, f"{v:,}"] for k, v in s['shell_programs'][:6]],
            'text': f"*{t[0]}* alone: {t[1]:,} times. " + (f"Your top skill: */{skill[0]}*, {skill[1]:,} times." if skill else f"About {round(s['bash_commands'] / max(1, s['human']['prompts']))} commands for every prompt.")}


def top_skills(s):
    """A screen of its own only when skills are a habit: three or more, each used at least five times. The privacy check may swap or drop a name."""
    sk = [x for x in (s.get('skills') or []) if x[1] >= 5][:3]
    if len(sk) < 3: return None
    total = s.get('skills_total') or sum(n for _, n in s['skills'])
    return {'kind': 'uses', 'id': 'skills', 'seconds': 8, 'mood': 'sand', 'eyebrow': 'Skills usage', 'title': 'Your top ==3 skills==.',
            'rows': [[f"/{k}", f"{n:,} times", round(n / total * 100)] for k, n in sk],
            'text': f"*{total:,}* skill runs this year, across {s.get('skills_count') or len(s['skills'])} skills."}


def lines(s, prev):
    n = s['lines_written']
    if not n: return None
    pages = round(n / 50)  # 50 printed lines a page, 0.1 mm a sheet
    return {'kind': 'stat', 'id': 'lines', 'seconds': 6, 'mood': 'ivory', 'spark': 'bl', 'eyebrow': 'Lines written', 'number': f"{n:,}", 'unit': 'lines Claude wrote with you',
            'delta': delta(n, prev.get('lines_written'), prev), 'text': f"Printed, that is about *{pages:,} pages*: a stack {max(1, round(pages * .01))} cm tall. And {s['lines_removed']:,} lines cleared away."}


# ---------- act 3: the conversation ----------

def on_repeat(s):
    phrase = s['top_phrases'][0][0] if s['top_phrases'] else ''
    rows, merged, label = [], 0, ''
    for p, n in s['repeated_prompts']:
        if phrase and phrase in p: merged += n; label = label or p; continue
        rows.append([p, f"×{n}"])
    if merged: rows.insert(0, [label, f"×{merged}"])
    rows = rows[:8]
    if len(rows) < 3: return None
    total = sum(int(r[1][1:]) for r in rows)
    return {'kind': 'terminal', 'id': 'on-repeat', 'seconds': 8, 'mood': 'ember', 'spark': 'bl', 'eyebrow': 'Your voice · on repeat', 'title': 'Some things you said\n==again and again==.',
            'window': 'claude — history', 'rows': rows, 'text': f"These {len(rows)} lines alone: *{total}* prompts, {pct(total / s['human']['prompts'])} of everything you typed."}


def catchphrase(s):
    if not s['top_phrases']: return None
    phrase, n = s['top_phrases'][0]
    whole = next((p for p, c in s['repeated_prompts'] if phrase in p), phrase)
    return {'kind': 'quote', 'id': 'catchphrase', 'seconds': 6, 'mood': 'clay', 'spark': 'c', 'eyebrow': 'Your voice · catchphrase', 'quote': whole[:1].upper() + whole[1:] + '.',
            'text': f"*{n}* times: about {max(1, round(n / max(1, s['human']['days_with_prompts'])))} on every day you worked.", 'sign': 'Your catchphrase'}


def claude_voice(s):
    says = dict(s['claude_says'])
    if 'You’re absolutely right' in says and 'You’re right' in says: says.pop('You’re absolutely right')
    rows = sorted(says.items(), key=lambda kv: -kv[1])[:4]
    if not rows: return None
    top = rows[0]
    return {'kind': 'terminal', 'id': 'claude-voice', 'seconds': 8, 'mood': 'ember', 'spark': 'tr', 'eyebrow': 'Claude’s voice · on repeat', 'title': 'And Claude had\nits own ==catchphrases==.',
            'window': 'claude — replies', 'rows': [[k, f"×{v:,}"] for k, v in rows], 'text': f"Claude said “{top[0][0].lower() + top[0][1:].rstrip('.!')}” *{top[1]:,}* times." + (' It does like to narrate.' if top[0] == 'Let me…' else '')}


# ---------- act 4: a breather ----------

def fun_facts(s):
    h, w, lim = s['human'], s, s['usage_limits']
    pool = []  # in order of preference; each only when its number is worth a smile
    if w['greetings'] >= 5: pool.append([str(w['greetings']), 'times you just said “hi” or “hey”'])
    cb = lim.get('fastest_comeback')
    if cb and cb['minutes_after_reset'] <= 10:
        mins = cb['minutes_after_reset']
        pool.append([cb['back_at'], f"you were back {words_n(mins) + ' after' if mins else 'the minute'} your usage limit reset at {cb['reset_at']}"])
    if h['longest_prompt_words'] >= 150: pool.append([str(h['longest_prompt_words']), f"words in your longest prompt. {h['one_word_prompts']} prompts were one word."])
    pool.append([str(w['thanks']), f"thank-you{'' if w['thanks'] == 1 else 's'} all year, against {w['please']} please{'' if w['please'] == 1 else 's'}"])
    if w['vibe_yes'] >= 5: pool.append([str(w['vibe_yes']), 'times you just said “do it”, “yes” or “continue”'])
    if w['swears'] == 0: pool.append(['0', 'swear words. Claude appreciates it.'])
    right = dict(s['claude_says']).get('You’re absolutely right', 0)
    if right: pool.append([str(right), 'times Claude told you “you’re absolutely right”'])
    a = s['all_usage']; bd = a['busiest_day']['date']
    extra = ' '.join(x for x in [f"Your first prompt of the year: *“{h['first_prompt']}”*." if h.get('first_prompt') and len(h['first_prompt']) <= 30 else '',
                                 f"Your busiest day was a *{date.fromisoformat(bd).strftime('%A')}*." if bd else ''] if x)
    return {'kind': 'facts', 'id': 'fun-facts', 'seconds': 8, 'mood': 'sand', 'eyebrow': 'Fun facts', 'title': 'A few ==fun facts==.', 'tiles': pool[:4], 'text': extra}


# ---------- act 5: the reveal ----------

def tokens(s, prev):
    a = s['all_usage']; t = a['tokens']
    if not t['total']: return None
    read = t['input'] + t['cache_read'] + t['cache_write']
    years = round(read * .75 / 250 / 60 / 24 / 365)  # 0.75 words a token, 250 words a minute, nonstop
    text = (f"Claude’s replies alone would fill about *{novels(t['output']):,}* novels. " if a['token_split_known'] and t['output'] else '') + \
           (f"Reading what it read would take a person *{years:,} years*, nonstop." if years >= 2 else '')
    note = f"Cache read {compact(t['cache_read'])} · cache write {compact(t['cache_write'])} · output {compact(t['output'])} · input {compact(t['input'])}" if a['token_split_known'] else ''
    return {'kind': 'stat', 'id': 'tokens', 'seconds': 8, 'mood': 'ember', 'spark': 'tr', 'eyebrow': 'The big number', 'number': compact(t['total']), 'unit': 'tokens',
            'delta': delta(t['total'], prev.get('tokens'), prev), 'text': text, 'note': note}


def models(s):
    m = s['models']
    if not m['top']: return None
    fam = m['families']; lead = fam[0]
    fable = next((f for f in fam if f['name'] == 'Fable'), None)
    in_top = any(x['name'].startswith('Fable') for x in m['top'][:3])
    best_fable = next((x for x in m['top'] if x['name'].startswith('Fable')), None)
    return {'kind': 'uses', 'id': 'models', 'seconds': 8, 'mood': 'sand', 'eyebrow': f"Models · {m['count']} in all",
            'title': f"=={lead['name']}== did the\nheavy lifting.", 'rows': [[x['name'], f"{compact(x['tokens'])} tokens", round(x['share'] * 100)] for x in m['top'][:3]],
            'families': [[f['name'], round(f['share'] * 100), FAMILY.get(f['name'], '#D4A27F')] for f in fam],
            'mention': (f"Special mention: *{best_fable['name'] if best_fable else 'Fable'}*, {compact(fable['tokens'])} tokens" if fable and not in_top else None)}


def kind(s, ranked):
    name, _, line = ranked[0]
    vals = {u['name']: pct(u['share']) for u in s['uses']}
    vals.update(subagents=f"{s['subagents']:,}", night=pct(s['day_parts']['night']))
    second = ranked[1][2].split('. ')[0] + '.'
    tags = [f"{pct(u['share'])} {u['name'].lower()}" for u in s['uses'][:2]] + [f"{round(s['actions_per_prompt'])} actions per prompt"]
    return {'kind': 'profile', 'id': 'type', 'seconds': 8, 'mood': 'clay', 'spark': 'tr', 'eyebrow': 'Your Claude type', 'name': name,
            'text': fill(line, vals) + ' ' + fill(second, vals).replace('You ', 'And you ', 1), 'tags': tags}


def finale(s, who, ranked):
    a, h = s['all_usage'], s['human']; sm = a['sessions_by_month']
    big = max(sm, key=sm.get) if sm else None
    phrase = s['top_phrases'][0][0] if s['top_phrases'] else None
    model = s['models']['top'][0]['name'] if s['models']['top'] else None
    big_tile = [compact(a['tokens']['total']), 'tokens', 'l', 'hot'] if a['tokens']['total'] else [compact(h['prompts']), 'prompts', 'l', 'hot']
    tiles = [big_tile, [ranked[0][0].replace('The ', ''), 'your type', 'w', 'dark']]
    tiles += [[model, 'top model', 'w']] if model else []  # beside the tokens and the type, at the top
    tiles += [t for t in ([compact(h['prompts']), 'prompts', 's'], [compact(a['sessions']), 'sessions', 's'], [str(a['active_days']), 'days', 's'], [compact(s['lines_written']), 'lines', 's'])
              if t[0] not in ('0', '') and t[1] != big_tile[1]]
    skill = (s.get('skills') or [None])[0]  # the top skill; with none, the top use keeps the grid full
    tiles += [[f"/{skill[0].split(':')[-1]}", 'top skill', 'w']] if skill else [[s['uses'][0]['name'], 'top use', 'w']] if s['uses'] else []
    tiles += [[f"“{phrase}”", 'catchphrase', 'w']] if phrase else []
    extra = [t for t in ([MONTHS[int(big[5:]) - 1] if big else '', 'busiest month', 's'], [pct(a['tokens']['cache_hit_rate']) if a['tokens']['total'] else '', 'from cache', 's'],
             [compact(h['hours_with_claude']), 'hours', 's'], [compact(h['questions']), 'questions', 's'], [str(h['days_with_prompts']), 'days typing', 's'])
             if t[0] not in ('', '0')]  # spare tiles, only with something in them
    while cells(tiles) < 16 and extra: tiles.append(extra.pop(0))  # four full rows of four, which the square and wide shapes need
    tiles += [[f"{a['longest_streak']['days']}-day streak", 'your year', 'bars']] if sm else []  # the sessions screen's months as bars under the grid, with this note
    whose = 'Your' if who == 'You' else f"{who}’s"
    return {'kind': 'bento', 'id': 'finale', 'seconds': 12, 'mood': 'ivory', 'eyebrow': f"Claude Wrapped · {s['year']}", 'title': f"{whose} whole ==year==.", 'tiles': tiles}


def reel(ids):
    """The video's cut: the key screens, 30 seconds in all; a missing screen's time goes to the finale."""
    out = [[i, n] for i, n in REEL if i in ids]
    if out: out[-1][1] += 30 - sum(n for _, n in out)
    return out


def share():
    return {'kind': 'share', 'id': 'share', 'seconds': 6, 'mood': 'clay', 'spark': 'tr', 'eyebrow': 'Your turn', 'title': 'Share your ==year==.',
            'text': 'Post the card, or send the link: it opens this whole story on any phone.'}


# ---------- helpers ----------

def delta(now, before, prev, days=False):
    if not before or not now: return None
    y = prev['year']
    if days: d = now - before; return f"{'▲' if d >= 0 else '▼'} {abs(d)} {'more' if d >= 0 else 'fewer'} days than {y}"
    r = now / before
    if r >= 1.5: return f"▲ {r:.1f}× vs {y}"
    return f"{'▲' if r >= 1 else '▼'} {abs(round((r - 1) * 100))}% vs {y}"

def cells(tiles): return sum({'s': 1, 'w': 2, 'l': 4, 'bars': 0}[t[2]] for t in tiles)
def use(s, name): return next((u['share'] for u in s['uses'] if u['name'] == name), 0)
def book(words):
    best = [b for b in BOOKS if b[0] <= words]
    if words >= 2 * BOOKS[-1][0]: return f"about *{words // BOOKS[-1][0]}* copies of *War and Peace*"
    return f"more words than *{best[-1][1]}*" if best else f"about {round(words / 250)} pages"
def novels(out): n = out * .75 / 90000; return int(round(n, -2 if n >= 1000 else -1 if n >= 100 else 0))  # 90,000 words a novel
def compact(n):
    for b, u in ((1e9, 'B'), (1e6, 'M'), (1e3, 'K')):
        if n >= b:
            v = f"{n / b:.1f}" if n / b < 100 else f"{n / b:.0f}"
            return v.removesuffix('.0') + u
    return str(n)
def pct(x): return f"{round(x * 100)}%"
def nice(d): return f"{MONTHS[int(d[5:7]) - 1]} {int(d[8:10])}" if d else ''
def hour(h): return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"
def words_n(n): return 'one minute' if n == 1 else f"{n} minutes"
def ordinal(n): return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
def fill(t, vals): return re.sub(r'\{(\w+)\}', lambda m_: str(vals.get(m_.group(1), '')), t)
def git_name():
    try: return (subprocess.run(['git', 'config', 'user.name'], capture_output=True, text=True).stdout.strip() or 'You').split()[0]
    except Exception: return 'You'


if __name__ == '__main__':
    main()
