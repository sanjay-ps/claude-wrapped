#!/usr/bin/env python3
"""Count a year with Claude Code (and Cowork) from what this computer keeps. Uploads nothing.
Usage: collect.py out_dir [year]   (the year defaults to this one, or last year during January)
Sources, in every Claude Code folder on this computer ($CLAUDE_CONFIG_DIR, ~/.config/claude, ~/.claude): the /stats
cache (stats-cache.json: every day's activity and tokens, kept after logs are deleted), the session logs (projects/,
deleted after cleanupPeriodDays) and the typed-prompt history (history.jsonl); plus Cowork's sessions.
Writes out_dir/stats.json and out_dir/prompts.jsonl (everything typed: keep out_dir private, delete it after).
Nothing about repos, files, languages or code is written to stats.json: quotes pass a privacy filter, commands an allowlist."""
import json, os, re, glob, sys, collections, statistics
from multiprocessing import Pool
from datetime import datetime, date, timedelta
from functools import partial

HOME = os.path.expanduser('~')
ROOTS = list(dict.fromkeys(os.path.realpath(r.strip()) for r in os.environ.get('CLAUDE_CONFIG_DIR', '').split(',') + [os.path.join(HOME, '.config', 'claude'), os.path.join(HOME, '.claude')]
                           if r.strip() and os.path.isdir(r.strip())))  # newer Claude Code may use ~/.config/claude; read every one that exists
BASE = ROOTS[0] if ROOTS else os.path.join(HOME, '.claude')
APPDATA = [os.path.join(HOME, 'Library/Application Support'), os.path.join(HOME, '.config'), os.environ.get('APPDATA') or '']
COWORK = [os.path.join(d, 'Claude', 'local-agent-mode-sessions') for d in APPDATA if os.path.isabs(d)]
YEAR = sys.argv[2] if len(sys.argv) > 2 else str(datetime.now().year - (datetime.now().month == 1))  # a Wrapped made in January is last year's
OUTDIR = sys.argv[1] if len(sys.argv) > 1 else '.'

NOT_TYPED = re.compile(r'TARGET REPO:|Background \(from the session that started|The app was quit while|The dev server failed to start|Your response above was cut off|Continue from where you left off|I hit my usage limit while you were working')
LIMIT = re.compile(r"(hit|reached) your .*limit", re.I)
RESET = re.compile(r'resets?\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)', re.I)
SECRET = re.compile(r'\b(?:sk|pk|rk|sb|whsec)[-_][A-Za-z0-9_-]{16,}|\bgh[a-z]_\w{20,}|\bgithub_pat_\w{20,}|\bxox[a-z]-[\w-]{10,}|\bAKIA[A-Z0-9]{16}|\bAIza[\w-]{30,}|\beyJ[\w-]{15,}\.[\w-]+(?:\.[\w-]+)?|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*|(?<=://)[^\s/:@]+:[^\s/@]+(?=@)|(?<![a-z])(?:password|passwd|secret|token|api[_ ]?key)\s*[:=]\s*\S+', re.I)
SHELL = re.compile(r'(claude|cd|sudo|curl|npm|npx|git|brew|ls)(\s|$)|~?/\S+$|\[Pasted text[^\]]*\]$')
# a quote may go on a slide only if it has none of these: URLs, paths, code, ticket ids, mentions, long numbers, emails
UNSAFE = re.compile(r'https?://|www\.|[/\\~`{}<>=$#@|]|\w\.[A-Za-z]{1,5}\b|\b[A-Za-z]{2,}-\d+\b|\w_\w|\(\)|\d{3,}')
COMMAND = re.compile(r'<command-name>/?([^<\s]+)</command-name>')
BUILT_IN = set('''add-dir agents autocompact bashes btw bug clear compact config context cost doctor exit export fast feedback help hooks ide init
install-github-app login logout loop mcp memory migrate-installer model output-style permissions plugin plugins pr-comments privacy-settings
release-notes reload-skills resume rewind sandbox schedule status statusline stats terminal-setup theme todos upgrade usage vim'''.split())  # app commands, not skills
STOP = set('a an the and or to of in on for is it this that be with as at by from i you we me my can do not are was will if so but what how'.split())
TOOLS = set('''grep rg head tail cat sed awk sort uniq wc echo printf ls find git gh npm npx pnpm yarn bun deno node python python3 pip pip3 uv poetry
curl wget jq yq make cmake docker kubectl helm terraform aws gcloud az mkdir rm mv cp touch chmod chown ssh scp tar zip unzip gzip ps kill pkill open xargs
diff tee date sleep which brew go cargo rustc java javac mvn gradle swift xcodebuild xcrun ffmpeg sqlite3 psql mysql redis-cli ruby bundle rails php
composer dotnet tsc eslint prettier pytest jest vitest playwright tree less more du df top env export source test basename dirname realpath cut tr nl
base64 shasum md5 openssl lsof netstat ping pbcopy pbpaste say osascript defaults plutil codesign security launchctl'''.split())
USES = [  # what a prompt asks Claude to do; one prompt can count for more than one
    ('Understanding', 'asking why, how, or for the short version', r'\bexplain|\bwhy\b|\bwhat (is|are|does)\b|\bhow (does|do|is|can)\b|short and simple|\bsummar|walk me through|\btell me\b'),
    ('Fixing', 'chasing bugs and errors', r'\bfix|\bbug|\berror|\bcrash|\bbroken|not working|\bissue|\bfail'),
    ('Building', 'adding and creating things', r'\badd\b|\bcreate|\bbuild|\bimplement|\bmake\b|\bgenerate|\bscaffold|\bnew\b'),
    ('Reviewing', 'reading changes and review comments', r'\breview|\bPR\b|pull request|\bcomments?\b|\bpost it\b'),
    ('Shipping', 'commit, push, merge, deploy', r'\bcommit|\bpush\b|\bmerge|\bdeploy|\brelease|\bpublish'),
    ('Testing', 'checking it really works', r'\btest|\bverify|\bcheck\b|\bpreview|\breproduce'),
    ('Planning', 'shaping the approach first', r'\bplan\b|\bdesign|\barchitect|\bapproach|\bpropos|\boptions\b'),
    ('Writing', 'drafting docs and messages', r'\bwrite\b|\bdraft|\bdocs?\b|\breadme|\bmessage|\bdescription|\bemail'),
    ('Data', 'questions about numbers and data', r'\bdata\b|\bquery|\bsql\b|\banalytics|\bmetrics?\b|\bchart|\bspreadsheet|\bcsv\b'),
]
CLAUDE_SAYS = [  # Claude's own habits, counted in its replies
    ('Let me…', r'\bLet me\b'), ('You’re right', r"\byou'?re (absolutely )?right\b"), ('You’re absolutely right', r"\byou'?re absolutely right\b"),
    ('Perfect!', r'^\s*Perfect[!.]'), ('Great question', r'\bgreat question\b'), ('Good catch', r'\bgood catch\b'), ('Done.', r'^\s*Done[.!]'),
    ('Sorry, my mistake', r"\b(I apologi[sz]e|sorry for the confusion|my apologies|my mistake)\b"), ('Excellent!', r'^\s*Excellent[!.]'),
    ('Now I see', r'\bnow I (see|understand)\b|\bI see the (issue|problem)\b'),
]


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    L = read_logs(YEAR)
    sessions = session_table(L['ev'])
    P = all_prompts(L['prompts'], L['briefs'], L['ev'], YEAR)
    if not P: sys.exit(f"No Claude Code prompts from {YEAR} found in {', '.join(ROOTS) or '~/.claude'}. Pass another year: collect.py {OUTDIR} {int(YEAR) - 1}")
    with open(os.path.join(OUTDIR, 'prompts.jsonl'), 'w', encoding='utf-8') as f:
        os.chmod(f.name, 0o600)
        for p in P: f.write(json.dumps({'when': p[0].strftime('%Y-%m-%d %H:%M'), 'text': p[1]}, ensure_ascii=False) + '\n')
    mains = [s for s, v in sessions.items() if v['has_main']]
    out = {'year': YEAR, 'all_usage': all_usage(L, YEAR)}
    out['human'] = human(P, L, mains)
    out.update(calendar(P))
    out.update(words(P))
    out['uses'] = uses(P)
    out.update(tooling(L))
    sk = L['skills'] + history_skills(L['ev'], YEAR)
    out['skills'], out['skills_total'], out['skills_count'] = [[k, n] for k, n in sk.most_common(8)], sum(sk.values()), len(sk)
    out.update(rhythm(P, L))
    out['claude_says'] = [[k, n] for k, n in sorted(L['says'].items(), key=lambda kv: -kv[1]) if n]
    out['models'] = models(out['all_usage'])
    out['usage_limits'] = comeback(L['limits'], P)
    out['previous_year'] = previous_year(str(int(YEAR) - 1))
    out['first_year'] = first_year(out['previous_year'])
    out['_meta'] = {'folders': ROOTS, 'log_files': L['files'], 'cache': bool(load_cache()), 'cleanup_period_days': cleanup_days(), 'timezone': str(datetime.now().astimezone().tzname()),
                    'missing_days': gap(out['all_usage'], L)}
    json.dump(out, open(os.path.join(OUTDIR, 'stats.json'), 'w', encoding='utf-8'), indent=1, default=str)
    a = out['all_usage']
    print(f"{YEAR}: {out['human']['prompts']:,} prompts, {a['sessions']:,} sessions, {a['active_days']} days, {a['tokens']['total']:,} tokens ({a['source']})")
    print('previous year:', 'found' if out['previous_year'] else 'none (first year)')
    print('read:', ', '.join(ROOTS) or 'no Claude Code folder found', f"({L['files']} log files)")
    if not L['files'] and not load_cache(): print('only typed prompts were found (history.jsonl): sessions, days, tokens and models need the session logs or the /stats cache')
    if out['_meta']['missing_days']: print(f"missing: {out['_meta']['missing_days']} days between the /stats cache and the oldest log were deleted before they were counted")
    keep = cleanup_days()
    print(f'session logs kept: {keep} days' + ('' if keep >= 365 else '. For a complete Wrapped next year, set "cleanupPeriodDays": 400 in ~/.claude/settings.json'))


# ---------- reading the logs ----------

def read_logs(year):
    found = {}
    for root in ROOTS:  # the same session can sit in two folders after a move: keep one copy, the larger
        for f in glob.glob(os.path.join(root, 'projects', '*', '*.jsonl')) + glob.glob(os.path.join(root, 'projects', '*', '*', 'subagents', '*.jsonl')):
            rel = os.path.relpath(f, os.path.join(root, 'projects'))
            if rel not in found or os.path.getsize(f) > os.path.getsize(found[rel]): found[rel] = f
    files = list(found.values())
    for c in COWORK: files += glob.glob(c + '/*/*/local_*/.claude/projects/**/*.jsonl', recursive=True)
    files.sort(key=os.path.getsize, reverse=True)
    L = {'msgs': {}, 'tools': {}, 'prompts': {}, 'ev': collections.defaultdict(list), 'limits': set(), 'stops': 0, 'briefs': set(),
         'compacts': 0, 'lines': [0, 0], 'progs': collections.Counter(), 'says': collections.Counter(), 'skills': collections.Counter(), 'cowork': set(), 'files': len(files)}
    with Pool(os.cpu_count()) as p:
        for r in p.imap_unordered(partial(process, year=year), files, chunksize=4):
            for k, v in r['msgs'].items():
                o = L['msgs'].get(k)
                if o is None: L['msgs'][k] = v
                else: o[1] = tuple(max(a, b) for a, b in zip(o[1], v[1]))
            L['tools'].update(r['tools']); L['prompts'].update(r['prompts'])
            L['stops'] += r['stops']; L['compacts'] += r['compacts']; L['lines'][0] += r['lines'][0]; L['lines'][1] += r['lines'][1]
            L['progs'].update(r['progs']); L['says'].update(r['says']); L['skills'].update(r['skills'])
            L['limits'].update(r['limits']); L['briefs'] |= r['briefs']; L['cowork'] |= r['cowork']
            for sid, ts, side in r['ev']: L['ev'][sid].append((ts, side))
    return L


def process(path, year):
    path = path.replace(os.sep, '/')
    sub, cw = '/subagents/' in path, '/local-agent-mode-sessions/' in path
    res = {'msgs': {}, 'tools': {}, 'prompts': {}, 'ev': [], 'briefs': set(), 'limits': [], 'stops': 0, 'compacts': 0, 'lines': [0, 0],
           'progs': collections.Counter(), 'says': collections.Counter(), 'skills': collections.Counter(), 'cowork': set(), 'seen': set()}
    try: fh = open(path, 'r', encoding='utf-8', errors='replace')
    except Exception: return res
    for line in fh:
        try: d = json.loads(line)
        except Exception: continue
        if not isinstance(d, dict): continue
        t, ts, sid = d.get('type'), d.get('timestamp'), d.get('sessionId')
        if t not in ('user', 'assistant') or not ts or not sid or ts[:4] != year: continue
        if cw: res['cowork'].add(sid)
        side = bool(d.get('isSidechain')) or sub
        res['ev'].append((sid, ts, side))
        msg = d.get('message')
        if not isinstance(msg, dict): continue
        if t == 'assistant': read_assistant(d, msg, ts, sid, side, res)
        elif d.get('isCompactSummary'): res['compacts'] += 1
        elif not side and not d.get('isMeta'): read_user(d, msg.get('content'), ts, sid, res)
    fh.close()
    res.pop('seen')
    return res


def read_assistant(d, msg, ts, sid, side, res):
    mid = msg.get('id') or d.get('uuid')
    u = msg.get('usage') or {}
    vals = (u.get('input_tokens') or 0, u.get('output_tokens') or 0, u.get('cache_read_input_tokens') or 0, u.get('cache_creation_input_tokens') or 0)
    rec = res['msgs'].get(mid)
    if rec is None: res['msgs'][mid] = [msg.get('model'), vals, ts, sid, side]
    else: rec[1] = tuple(max(a, b) for a, b in zip(rec[1], vals))
    content = msg.get('content')
    if not isinstance(content, list): return
    if d.get('isApiErrorMessage'):
        said = ' '.join(b.get('text', '') for b in content if isinstance(b, dict))
        if LIMIT.search(said): res['limits'].append((ts, said[:160]))
    for b in content:
        if not isinstance(b, dict): continue
        if b.get('type') == 'text' and not side:
            text = b.get('text') or ''; key = (mid, text[:40])
            if key not in res['seen']:
                res['seen'].add(key)
                for name, rx in CLAUDE_SAYS: res['says'][name] += len(re.findall(rx, text, re.I | re.M)) if name == 'Let me…' else bool(re.search(rx, text, re.I | re.M))
        if b.get('type') != 'tool_use': continue
        inp = b.get('input') if isinstance(b.get('input'), dict) else {}
        for k in ('prompt', 'message', 'remaining_plan'):
            if isinstance(inp.get(k), str) and len(inp[k]) >= 40: res['briefs'].add(brief_key(inp[k]))
        name = b.get('name') or '?'
        res['tools'][b.get('id') or (mid + str(len(res['tools'])))] = (name, ts, sid, side)
        if name in ('Edit', 'Write', 'MultiEdit'):
            a, r = changed_lines(name, inp); res['lines'][0] += a; res['lines'][1] += r
        if name == 'Bash': res['progs'].update(programs(str(inp.get('command', ''))))
        if name == 'Skill' and not side and skill_name(inp.get('skill')): res['skills'][skill_name(inp.get('skill'))] += 1


def read_user(d, content, ts, sid, res):
    if isinstance(content, str): text = content
    elif isinstance(content, list):
        if any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content): return
        text = '\n'.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
    else: return
    o = d.get('origin'); k = o.get('kind') if isinstance(o, dict) else None
    s = text.strip()
    if k in (None, 'human'):
        for c in COMMAND.findall(s[:400]):
            if skill_name(c): res['skills'][skill_name(c)] += 1
    if s.startswith('[Request interrupted'): res['stops'] += 1; return
    if k not in (None, 'human') or not s or s[0] == '<' or s.startswith(('Another Claude session', 'This session is being', 'Caveat:')) or NOT_TYPED.search(s): return
    res['prompts'][d.get('uuid') or ts] = (s[:2000], ts, sid, d.get('entrypoint'))


def session_table(ev):
    out = {}
    for sid, L in ev.items():
        L.sort()
        out[sid] = {'first': parse_ts(L[0][0]), 'has_main': any(not x[1] for x in L)}
    return out


def all_prompts(prompts, briefs, ev, year):
    P = [(parse_ts(ts), hide(txt), sid) for txt, ts, sid, ent in prompts.values()
         if ent != 'sdk-cli' and not (len(txt) >= 40 and brief_key(txt) in briefs)]
    logged = {(p[1][:200], p[0].strftime('%Y-%m-%d %H:%M')) for p in P}
    for d in history():  # terminal logs older than cleanupPeriodDays are deleted, but typed prompts stay here
        s = str(d.get('display') or '').strip()
        if not isinstance(d.get('timestamp'), (int, float)) or not s or s[0] in '/!<' or SHELL.match(s) or d.get('sessionId') in ev: continue
        when = datetime.fromtimestamp(d['timestamp'] / 1000).astimezone()
        if str(when.year) != year or any((hide(s)[:200], (when + timedelta(minutes=k)).strftime('%Y-%m-%d %H:%M')) in logged for k in (-1, 0, 1)): continue  # older history has no sessionId
        P.append((when, hide(s)[:2000], d.get('sessionId')))
    return sorted(P, key=lambda x: x[0])


def history_skills(ev, year):
    """Slash commands typed before the oldest surviving log: the logs that saw them are gone, so only history.jsonl has them."""
    stamps = [ts for e in ev.values() for ts, _ in e]
    oldest = parse_ts(min(stamps)) if stamps else None
    c = collections.Counter()
    for d in history():
        s, t = str(d.get('display') or '').strip(), d.get('timestamp')
        if not s.startswith('/') or not isinstance(t, (int, float)) or not s[1:].split(): continue
        when = datetime.fromtimestamp(t / 1000).astimezone()
        if str(when.year) == year and (oldest is None or when < oldest) and skill_name(s[1:].split()[0]): c[skill_name(s[1:].split()[0])] += 1
    return c


# ---------- all usage: the /stats cache, then the logs after it ----------

def all_usage(L, year):
    c = load_cache()
    cut = c.get('lastComputedDate', '0000-00-00') if c else '0000-00-00'
    daily, dsess, dtools, cats, bym = collections.Counter(), collections.Counter(), collections.Counter(), [0] * 4, collections.defaultdict(lambda: [0] * 4)
    whole = bool(c) and str(c.get('firstSessionDate', ''))[:4] == year  # modelUsage is all-time: it is this year's only if usage began this year
    if c:
        for x in c.get('dailyActivity') or []:
            if str(x.get('date', ''))[:4] == year and x['date'] <= cut:
                daily[x['date']] += x.get('messageCount', 0); dsess[x['date']] += x.get('sessionCount', 0); dtools[x['date']] += x.get('toolCallCount', 0)
        if whole:
            for m, u in (c.get('modelUsage') or {}).items():
                if not claude(m): continue
                v = [u.get(k, 0) or 0 for k in ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens')]
                for i in range(4): cats[i] += v[i]; bym[m][i] += v[i]
        else:  # per-day totals only (no input/output split) for the part of the year the cache has
            for x in c.get('dailyModelTokens') or []:
                if str(x.get('date', ''))[:4] == year and x['date'] <= cut:
                    for m, n in (x.get('tokensByModel') or {}).items():
                        if claude(m): bym[m][2] += n; cats[2] += n
    for sid, ev in L['ev'].items():
        if sid in L['cowork']: continue
        for ts, side in ev:
            if local_date(ts) > cut: daily[local_date(ts)] += 1
        mains = [x for x in ev if not x[1]]
        if mains and local_date(min(mains)[0]) > cut: dsess[local_date(min(mains)[0])] += 1
    for name, ts, sid, side in L['tools'].values():
        if sid not in L['cowork'] and local_date(ts) > cut: dtools[local_date(ts)] += 1
    for model, v, ts, sid, side in L['msgs'].values():
        if sid in L['cowork'] or local_date(ts) <= cut or not claude(model): continue
        for i in range(4): cats[i] += v[i]; bym[model or 'unknown'][i] += v[i]
    keys = ('input', 'output', 'cache_read', 'cache_write')
    alld = sorted(d for d, n in daily.items() if n)
    months, smonths = collections.Counter(), collections.Counter()
    for d, n in dsess.items(): smonths[d[:7]] += n
    btd = max(dtools.items(), key=lambda kv: kv[1]) if dtools else (None, 0)
    fresh = cats[0] + cats[2] + cats[3]
    return {'source': f'/stats cache to {cut}, then session logs' if c else 'session logs only', 'cache_date': cut if c else None, 'token_split_known': whole or not c,
            'tokens': dict(zip(keys, cats), total=sum(cats), cache_hit_rate=round(cats[2] / fresh, 4) if fresh else 0),
            'tokens_by_model': [dict(zip(keys, v), model=m, total=sum(v)) for m, v in sorted(bym.items(), key=lambda kv: -sum(kv[1])) if sum(v) and m != '<synthetic>'],
            'sessions': sum(dsess.values()), 'tool_calls': sum(dtools.values()), 'active_days': len(alld),
            'first_active_day': alld[0] if alld else None, 'last_active_day': alld[-1] if alld else None,
            'first_session': parse_ts(c['firstSessionDate']).strftime('%Y-%m-%d %H:%M') if c and whole else None,
            'longest_streak': streak({date.fromisoformat(d) for d in alld}), 'daily_activity': dict(sorted(daily.items())),
            'sessions_by_month': dict(sorted(smonths.items())), 'busiest_day': {'date': btd[0], 'actions': btd[1]}}


# ---------- the person's numbers ----------

def human(P, L, mains):
    w = [len(p[1].split()) for p in P]
    days = {p[0].date() for p in P}
    return {'prompts': len(P), 'words_typed': sum(w), 'longest_prompt_words': max(w, default=0), 'median_prompt_words': sorted(w)[len(w) // 2],
            'one_word_prompts': sum(1 for n in w if n == 1), 'questions': sum(1 for p in P if p[1].rstrip().endswith('?')),
            'days_with_prompts': len(days), 'prompts_per_day': round(len(P) / max(1, len(days)), 1),
            'hours_with_claude': active_hours(L['ev'], mains), 'first_prompt': safe(P[0][1]) and P[0][1][:60],
            'first_prompt_when': P[0][0].strftime('%Y-%m-%d %H:%M')}


def calendar(P):
    grid = [[0] * 24 for _ in range(7)]
    for p in P: grid[p[0].weekday()][p[0].hour] += 1
    hours = [sum(grid[d][h] for d in range(7)) for h in range(24)]
    wd = [sum(r) for r in grid]; T = max(1, sum(hours))
    peak = max(((d, h) for d in range(7) for h in range(24)), key=lambda x: grid[x[0]][x[1]])
    parts = {'morning': sum(hours[5:12]), 'afternoon': sum(hours[12:17]), 'evening': sum(hours[17:22]), 'night': sum(hours[22:]) + sum(hours[:5])}
    return {'weekday_hour_grid_mon_sun': grid, 'prompts_by_hour': hours,
            'peak_slot': {'weekday': 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()[peak[0]], 'hour': peak[1]},
            'day_parts': {k: round(v / T, 3) for k, v in parts.items()}, 'after_midnight': sum(hours[0:5]), 'weekend_share': round((wd[5] + wd[6]) / T, 3)}


def words(P):
    low = [re.sub(r'[\s.!?,]+$', '', re.sub(r'\s+', ' ', p[1].lower())) for p in P]
    rep = collections.Counter(t for t in low if 0 < len(t.split()) <= 8 and safe(t) and not t.isdigit())
    grams = collections.Counter()
    for t in low:
        w = re.findall(r"[a-z']+", re.sub(r'\S*(https?://|www\.|\.com)\S*', ' ', t))
        grams.update({' '.join(w[i:i + 3]) for i in range(len(w) - 2) if not set(w[i:i + 3]) <= STOP})
    def cnt(rx): return sum(1 for t in low if re.search(rx, t))
    return {'repeated_prompts': [x for x in rep.most_common(20) if x[1] >= 3], 'top_phrases': [x for x in grams.most_common(15) if x[1] >= 5 and safe(x[0])],
            'greetings': cnt(r'^(hi|hey|hello|yo|hiya|good morning)\W*$'), 'please': cnt(r'\bplease\b'), 'thanks': cnt(r'\bthanks?\b|\bthank you\b|\bty\b'),
            'sorry': cnt(r'\bsorry\b'), 'vibe_yes': cnt(r'^(do it|go ahead|yes|yep|continue|ok|okay|lgtm|ship it|go)\W*$'), 'ultrathink': cnt(r'ultrathink|think (hard|harder|deeply)'),
            'swears': cnt(r'\b(fuck\w*|shit\w*|damn\w*|wtf|crap)\b')}


def uses(P):
    c = collections.Counter()
    for p in P:
        for name, _, rx in USES:
            if re.search(rx, p[1], re.I): c[name] += 1
    desc = {n: d for n, d, _ in USES}
    return [{'name': k, 'what': desc[k], 'share': round(v / len(P), 3)} for k, v in c.most_common()]


def tooling(L):
    names = collections.Counter(v[0] for v in L['tools'].values())
    return {'tool_calls_logged': len(L['tools']), 'bash_commands': names['Bash'], 'subagents': names['Agent'] + names['Task'],
            'shell_programs': [[k, n] for k, n in L['progs'].most_common(40) if k in TOOLS][:8],
            'lines_written': L['lines'][0], 'lines_removed': L['lines'][1], 'context_compactions': L['compacts'], 'times_you_stopped_claude': L['stops']}


def rhythm(P, L):
    by = collections.defaultdict(list)
    for p in P: by[p[2]].append((p[0], 'p'))
    for v in L['msgs'].values():
        if not v[4]: by[v[3]].append((parse_ts(v[2]), 'a'))
    gaps = []
    for ev in by.values():
        ev.sort(key=lambda x: x[0]); last = None
        for ts, k in ev:
            if k == 'p':
                if last and 0 < (ts - last).total_seconds() < 7200: gaps.append((ts - last).total_seconds())
                last = None
            else: last = ts
    b = collections.defaultdict(set)
    for sid, ev in L['ev'].items():
        for ts, side in ev:
            if not side: b[ts[:15]].add(sid)
    k = max(b, key=lambda x: len(b[x])) if b else None
    return {'median_reply_seconds': round(statistics.median(gaps)) if gaps else None, 'actions_per_prompt': round(len(L['tools']) / max(1, len(P)), 1),
            'most_parallel_sessions': {'sessions': len(b[k]), 'when': fmt(k + '0:00Z')} if k else None}


def models(a):
    ms = [m for m in a['tokens_by_model'] if model_name(m['model'])]  # named Claude models; tokens from unlabeled messages still count in the total
    tot = sum(m['total'] for m in ms) or 1
    fam = collections.Counter()
    for m in ms: fam[model_name(m['model']).split()[0]] += m['total']
    return {'count': len(ms), 'top': [{'name': model_name(m['model']), 'tokens': m['total'], 'share': round(m['total'] / tot, 3)} for m in ms[:5]],
            'families': [{'name': k, 'share': round(v / tot, 3), 'tokens': v} for k, v in fam.most_common()]}


def comeback(limits, P):
    """Usage limits hit, and the fastest return after one reset: 'it reset at 5pm, you were back at 5:01'."""
    days = sorted({fmt(ts)[:10] for ts, _ in limits})
    best = None
    for ts, said in limits:
        m = RESET.search(said)
        if not m: continue
        hit = parse_ts(ts); hh = int(m.group(1)) % 12 + (12 if m.group(3).lower() == 'pm' else 0)
        reset = hit.replace(hour=hh, minute=int(m.group(2) or 0), second=0, microsecond=0)
        if reset < hit: continue
        nxt = next((p[0] for p in P if p[0] >= reset), None)
        if nxt and (nxt - reset).total_seconds() < 3 * 3600:
            mins = int((nxt - reset).total_seconds() // 60)
            if best is None or mins < best['minutes_after_reset']:
                best = {'minutes_after_reset': mins, 'reset_at': clock(reset, True), 'back_at': clock(nxt), 'date': nxt.strftime('%Y-%m-%d')}
    return {'days': len(days), 'fastest_comeback': best}


def previous_year(prev):
    """The same headline numbers for last year, only if this computer has any of it."""
    c = load_cache()
    has_cache = bool(c) and any(str(x.get('date', ''))[:4] == prev for x in c.get('dailyActivity') or [])
    hist = any(isinstance(d.get('timestamp'), (int, float)) and str(datetime.fromtimestamp(d['timestamp'] / 1000).year) == prev for d in history())
    if not has_cache and not hist: return None
    L = read_logs(prev)
    a = all_usage(L, prev)
    P = all_prompts(L['prompts'], L['briefs'], L['ev'], prev)
    out = {'year': prev, 'prompts': len(P) or None, 'sessions': a['sessions'] or None, 'active_days': a['active_days'] or None,
           'tokens': a['tokens']['total'] or None, 'lines_written': L['lines'][0] or None}
    return out if any(v for k, v in out.items() if k != 'year') else None


def first_year(prev):
    """The year this person first used Claude Code, as far as this computer knows."""
    y = str((load_cache() or {}).get('firstSessionDate', ''))[:4]
    ys = [x for x in (y, prev and prev['year'], YEAR) if x and x.isdigit()]
    return min(ys)


# ---------- helpers ----------

def active_hours(ev, sids, gap=900):
    iv = []
    for sid in sids:
        ts = sorted(parse_ts(x[0]).timestamp() for x in ev[sid] if not x[1])
        iv += [(a, b) for a, b in zip(ts, ts[1:]) if 0 < b - a < gap]
    tot, cs, ce = 0, None, None
    for a, b in sorted(iv):
        if cs is None or a > ce:
            if cs is not None: tot += ce - cs
            cs, ce = a, b
        else: ce = max(ce, b)
    return round((tot + (ce - cs if cs is not None else 0)) / 3600)


def changed_lines(name, inp):
    if name == 'Write': return (str(inp.get('content') or '').count('\n') + 1, 0)
    edits = inp.get('edits') if name == 'MultiEdit' and isinstance(inp.get('edits'), list) else [inp]
    a = sum(str(e.get('new_string') or '').count('\n') + 1 for e in edits if isinstance(e, dict) and e.get('new_string'))
    r = sum(str(e.get('old_string') or '').count('\n') + 1 for e in edits if isinstance(e, dict) and e.get('old_string'))
    return (a, r)


def programs(cmd):
    out = []
    for seg in re.split(r'&&|\|\||;|\|', cmd.split('\n')[0]):
        w = seg.strip().split()
        while w and re.match(r'^[A-Z_][A-Z0-9_]*=', w[0]): w = w[1:]
        if w and re.match(r'^[\w.-]+$', w[0]): out.append(w[0])
    return out


def cleanup_days():
    for root in ROOTS:
        for f in ('settings.json', 'settings.local.json'):
            try:
                v = json.load(open(os.path.join(root, f), encoding='utf-8')).get('cleanupPeriodDays')
                if v: return int(v)
            except Exception: pass
    return 30


def load_cache(_memo=[]):
    """The newest /stats cache among the Claude Code folders."""
    if not _memo:
        caches = []
        for root in ROOTS:
            try: caches.append(json.load(open(os.path.join(root, 'stats-cache.json'), encoding='utf-8')))
            except Exception: pass
        _memo.append(max((c for c in caches if isinstance(c, dict)), key=lambda c: str(c.get('lastComputedDate', '')), default=None))
    return _memo[0]


def history(_memo=[]):
    """Typed prompts from every folder's history.jsonl, each once."""
    if not _memo:
        seen, out = set(), []
        for root in ROOTS:
            try: lines = open(os.path.join(root, 'history.jsonl'), encoding='utf-8', errors='replace').read().splitlines()
            except Exception: continue
            for l in lines:
                try: d = json.loads(l)
                except Exception: continue
                if isinstance(d, dict) and (d.get('timestamp'), d.get('display')) not in seen: seen.add((d.get('timestamp'), d.get('display'))); out.append(d)
        _memo.append(out)
    return _memo[0]


def gap(a, L):
    """Days that neither the /stats cache nor the surviving logs cover: deleted before they were ever counted."""
    logs = sorted(local_date(ts) for ev in L['ev'].values() for ts, _ in ev)
    if not logs: return 0
    start = date.fromisoformat(a['cache_date']) + timedelta(days=1) if a.get('cache_date') else date(int(YEAR), 1, 1)
    start = max(start, date(int(YEAR), 1, 1), date.fromisoformat(a['first_active_day'] or logs[0]))
    return max(0, (date.fromisoformat(logs[0]) - start).days)


def model_name(m):
    """Claude model ids as people say them: claude-opus-4-1-20250805, us.anthropic.claude-sonnet-4-5-v1:0 and claude-3-5-sonnet all work."""
    m = re.sub(r'^(?:[a-z]{2,}\.)?anthropic\.', '', str(m or '').lower()).split('@')[0]
    x = re.match(r'claude-(opus|sonnet|haiku|fable|instant)-(\d+)(?:-(\d{1,2}))?(?!\d)', m)
    if x: return f"{x.group(1).title()} {x.group(2)}{'.' + x.group(3) if x.group(3) else ''}"
    x = re.match(r'claude-(\d+)(?:-(\d))?-(opus|sonnet|haiku)', m)  # the 2024 naming
    return f"{x.group(3).title()} {x.group(1)}{'.' + x.group(2) if x.group(2) else ''}" if x else None

def skill_name(raw):
    """A skill as people call it: plugin:skill when they differ, the skill alone when not; None for the app's own commands."""
    raw = str(raw or '').strip().lstrip('/').lower()
    plugin, _, skill = raw.rpartition(':')
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*', skill or '-') or (not plugin and skill in BUILT_IN): return None
    return skill if not plugin or plugin in (skill, 'anthropic-skills') else f'{plugin}:{skill}'


def claude(m): return m is None or m == 'unknown' or model_name(m) is not None  # a local or other model is not Claude's work

def safe(t): return bool(t) and not UNSAFE.search(t)
def streak(S):
    best = cur = 0; prev = bs = be = cs = None
    for d in sorted(S):
        if prev and (d - prev).days == 1: cur += 1
        else: cur, cs = 1, d
        if cur > best: best, bs, be = cur, cs, d
        prev = d
    return {'days': best, 'start': str(bs), 'end': str(be)}
def hide(s): return SECRET.sub('[hidden]', s)
def brief_key(s): return re.sub(r'\s+', ' ', s).strip()[:70]
def parse_ts(s): return datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone()
def local_date(ts): return parse_ts(ts).strftime('%Y-%m-%d')
def fmt(ts): return parse_ts(ts).strftime('%Y-%m-%d %H:%M')
def clock(t, short=False): s = f"{t.hour % 12 or 12}:{t.minute:02d}" + (('am' if t.hour < 12 else 'pm') if short else ''); return s.replace(':00', '') if short else s


if __name__ == '__main__':
    main()
