#!/usr/bin/env python3
"""Build the Claude Wrapped page. Usage: build.py story.json out_dir [--short]
Writes out_dir/index.html: one self-contained file. Its fonts (Space Grotesk and JetBrains Mono, both SIL OFL) are put
inside it, fetched from Google Fonts once and cached, so the page works offline and the images it makes keep their type.
Offline on the first run, the page links Google Fonts instead. The music is made in the page.
Writes out_dir/publish.txt: the files that may go into a shared page.
Writes out_dir/link.txt: a link that opens the story in the viewer on any device. It holds the whole story.
--short (only after the person says yes: it sends their story to the site) saves the story on the site for a short
link (/s/<id>, kept 400 days) and writes out_dir/qr.png for it. The long link is too long for a QR code.
A signed-in Claude account gets one link: running --short again overwrites the story at the same link. Only hashes of the
account's email (which link) and account id (proof it is theirs) are sent; without an account the link follows the story."""
import base64, hashlib, json, os, pathlib, re, sys, urllib.error, urllib.request, zlib
import qr

KINDS = {'cover', 'stat', 'months', 'heatmap', 'clock', 'uses', 'terminal', 'quote', 'facts', 'profile', 'bento', 'share'}
MOODS = {'ivory', 'sand', 'clay', 'ember'}
SPARKS = {'tr', 'bl', 'c'}
HERE = pathlib.Path(__file__).parent.parent
SITE = 'https://claudewrapped.pages.dev/'  # the viewer that opens a story link
FONT_CACHE = pathlib.Path.home() / '.cache/claude-wrapped/fonts.css'
BROWSER = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'}  # Google sends woff2 to browsers


def main():
    story, out = json.load(open(sys.argv[1], encoding='utf-8')), pathlib.Path(sys.argv[2])
    check(story)
    out.mkdir(parents=True, exist_ok=True)
    t = (HERE / 'assets/template.html').read_text(encoding='utf-8')
    t = t.replace('<title>Claude Wrapped</title>', '<title>' + esc(story.get('title', 'Claude Wrapped')) + '</title>')
    t = inline_fonts(t)
    url = link(story)
    if '--short' in sys.argv:
        try: url = short(url)
        except Exception as err: print(f'short link not made ({err}): using the long link')
    page = dict(story, link=url, site=SITE)  # site: the footer  # the page's Copy link button; the link itself holds the story without it
    (out / 'index.html').write_text(t.replace('/*STORY*/', json.dumps(page, ensure_ascii=False).replace('<', '\\u003c')), encoding='utf-8')
    (out / 'publish.txt').write_text('index.html\n', encoding='utf-8')
    (out / 'link.txt').write_text(url + '\n', encoding='utf-8')
    print('built', out / 'index.html', len(story['slides']), 'screens')
    print('link:', url)
    if '/s/' in url:
        (out / 'qr.png').write_bytes(qr.png(qr.qr(url)))
        print('qr:', out / 'qr.png')


def check(story):
    ids = [s.get('id', '') for s in story['slides']]
    if len(ids) != len(set(ids)) or not all(re.fullmatch(r'[a-z0-9-]+', i) for i in ids): sys.exit('slide ids must be unique: a-z, 0-9 and -')
    for s in story['slides']:
        if s.get('kind') not in KINDS: sys.exit(f"'{s['id']}': kind must be one of {sorted(KINDS)}")
        if s.get('mood', 'ivory') not in MOODS: sys.exit(f"'{s['id']}': mood must be one of {sorted(MOODS)}")
        if s.get('spark') and s['spark'] not in SPARKS: sys.exit(f"'{s['id']}': spark must be one of {sorted(SPARKS)}")
        if s.get('seconds', 6) % 2: sys.exit(f"'{s['id']}': use an even number of seconds")
    for r in story.get('reel', []):
        if r[0] not in ids: sys.exit(f"reel: no screen '{r[0]}'")


def link(story):
    """The story after #s=, never ?s=: text after # stays on the viewer's device and never reaches the server."""
    raw = json.dumps(story, ensure_ascii=False, separators=(',', ':')).encode()
    z = zlib.compressobj(9, zlib.DEFLATED, -15)  # raw deflate: what the viewer's DecompressionStream('deflate-raw') reads
    return SITE + 'w/#s=' + base64.urlsafe_b64encode(z.compress(raw) + z.flush()).decode().rstrip('=')


def short(url):
    """Save the story on the site and return its short link: the account's own link, or else one that follows the story."""
    story, who = url.split('#s=')[1], account()
    def post(body, kind):
        req = urllib.request.Request(SITE + 'api/share', data=body.encode(), method='POST', headers={'Content-Type': kind, 'User-Agent': 'claude-wrapped'})
        return json.load(urllib.request.urlopen(req, timeout=20))['url']
    try: got = post(json.dumps(dict(who, s=story)), 'application/json') if who else post(story, 'text/plain')
    except urllib.error.HTTPError as err:
        if err.code != 409: raise
        print('this account\'s link was made with a different key: using a link that follows the story')
        got = post(story, 'text/plain')
    if not got.startswith(SITE + 's/'): raise ValueError(f'unexpected answer {got!r}')
    return got


def account():
    """Hashes of the signed-in Claude account: the email picks the link, the account id proves it is theirs. None without one."""
    f = pathlib.Path(os.environ.get('CLAUDE_CONFIG_DIR') or pathlib.Path.home()) / '.claude.json'
    try: a = json.loads(f.read_text(encoding='utf-8')).get('oauthAccount') or {}
    except Exception: return None
    email, uid = str(a.get('emailAddress') or '').strip().lower(), str(a.get('accountUuid') or '')
    if not email or not uid: return None
    h = lambda t: hashlib.sha256(t.encode()).hexdigest()
    return {'owner': h('claude-wrapped:' + email), 'key': h('claude-wrapped-key:' + uid)}


def inline_fonts(t):
    link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', t)
    if not link: return t
    css = FONT_CACHE.read_text(encoding='utf-8') if FONT_CACHE.exists() else ''
    if not css:
        try:
            raw = fetch(link.group(1).replace('&amp;', '&')).decode()
            css = merge(''.join('/* ' + b for b in raw.split('/* ')[1:] if re.match(r'latin(-ext)? \*/', b)))  # Latin only: keeps the page small
            for u in sorted(set(re.findall(r'https://fonts\.gstatic\.com/[^)\s]+', css))):
                css = css.replace(u, 'data:font/woff2;base64,' + base64.b64encode(fetch(u)).decode())
            FONT_CACHE.parent.mkdir(parents=True, exist_ok=True); FONT_CACHE.write_text(css, encoding='utf-8')
        except Exception as err:
            print(f'fonts not put in the page ({err}): it links Google Fonts instead'); return t
    t = re.sub(r'<link rel="preconnect"[^>]*>', '', t)
    return t.replace(link.group(0), '<style id="faces">' + css + '</style>')


def merge(css):
    """Both fonts are variable: Google lists the same file once per weight, so keep one face per file with a weight range."""
    faces = {}
    for f in re.findall(r'@font-face \{[^}]*\}', css):
        get = lambda k: re.search(k + r':\s*([^;]+);', f).group(1)
        key = (get('font-family'), get('font-style'), get('src'), get('unicode-range'))
        faces.setdefault(key, []).append(int(get('font-weight')))
    return ''.join(f"@font-face{{font-family:{fam};font-style:{st};font-weight:{min(w)} {max(w)};font-display:block;src:{src};unicode-range:{ur}}}\n"
                   for (fam, st, src, ur), w in faces.items())


def fetch(url): return urllib.request.urlopen(urllib.request.Request(url, headers=BROWSER), timeout=20).read()


def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;')


if __name__ == '__main__':
    main()
