---
name: claude-wrapped
description: Make a Claude Wrapped, a vertical Spotify-Wrapped-style story of your year with Claude Code, in Claude's colours. Prompts and words, sessions by month, a day heatmap, your hours, your top uses, Claude's toolbox, lines written, your voice on repeat and your catchphrase, Claude's own catchphrases, fun facts, the token total, the models you used, your Claude type and a bento of the whole year, compared with last year when that data exists. Nothing about repos or code is shown. Makes a link that opens the story on any phone, an HTML story with music, a share image per screen, a collage and a video. Use for "Claude wrapped", "my year with Claude", "my Claude stats" or a year in review.
---

# Claude Wrapped

A vertical story of one person's year with Claude Code, told by Claude. It ends in:

- **The link** (`site/link.txt`): opens the whole story on any phone or computer, nothing to host. Give it first: a short link with a QR code (`site/qr.png`) if the person agrees to save the story on the site, the long link otherwise.
- `site/index.html`: the story to tap through, with music. Its share button turns any screen into an image and shows the link, and a closing screen asks them to share.
- `site/share/wrapped-story.png` (1080×1920), `wrapped-square.png` (1080×1080) and `wrapped-wide.png` (1920×1080): the whole-year card, ready to post. Square suits most feeds; wide suits LinkedIn and X.
- `site/share/claude-wrapped.mp4`: a 30-second 1080×1920 video of the key screens, with music
- `site/share/collage.png`: every screen in one image, plus one PNG per screen

`SKILL` below is this skill's folder. Work in a folder named `claude-wrapped`, outside any repo (if it sits inside one, add it to `.git/info/exclude`: `private/` holds everything the person typed).

This needs Claude Code on the person's own computer, because the data lives there. In a chat or a cloud session, stop and say so.

## Before you start

- **Required:** Python 3 (on Windows the command may be `python` rather than `python3`).
- **For images and video:** Node, Google Chrome, ffmpeg, and `npm i playwright` in the work folder. Ask before installing anything.
- **Nothing is uploaded without a yes.** Counting happens on this computer. `build.py` fetches the two fonts from Google Fonts once and puts them inside the page, so the page needs no network. The music and the share images are made in the page. The only uploads are the short link: after a yes in step 6, or when someone taps Copy link in the page.

## Where the numbers come from

`collect.py` reads every Claude Code folder on this computer: `$CLAUDE_CONFIG_DIR` (several, comma-separated), `~/.config/claude` (used by some versions) and `~/.claude`, each session once, plus Cowork's sessions. In each folder:

| Source | Has | Misses |
|---|---|---|
| `stats-cache.json` (the `/stats` cache) | Every day's sessions and tool calls, and tokens by model, up to `lastComputedDate`. Kept after logs are deleted. | Prompts. Anything after its date. |
| Session logs, `projects/` | Prompts, tools, lines, Claude's replies | Sessions older than `cleanupPeriodDays` (default 30) |
| `history.jsonl` | Typed terminal prompts, kept longer than the logs | Tokens |

Totals (tokens, sessions, days, months) come from the cache plus the logs after it. The rest comes from what survives. Tokens and models count Claude models only, whatever the provider writes (Anthropic, Amazon Bedrock, Google Vertex); local or other models are left out.

It cannot see Claude Code sessions run in the cloud or on another computer, or claude.ai chats: say so if the person uses those. Claude Code keeps session logs for `cleanupPeriodDays` days, 30 by default; `collect.py` prints the value, and step 10 offers to raise it.

## Steps

1. **Count.** `python3 SKILL/scripts/collect.py claude-wrapped/private [year]`. The year is this one, or last year during January. It writes `private/stats.json` and `private/prompts.jsonl`, and prints what it read. Before drafting, tell the person in a line what is missing, if anything: when it prints `missing: N days` (deleted before the /stats cache counted them), `only typed prompts were found` (no logs or cache, so no sessions, tokens or models), or no last year.
2. **Draft.** `python3 SKILL/scripts/draft.py claude-wrapped/private/stats.json claude-wrapped/story.json [FirstName]`. Every number and comparison is filled in. Show the plan as a short table (#, screen, the numbers) and confirm it.
3. **Read and rewrite.** Say you will read their prompts in this session, then skim `private/prompts.jsonl` for what only they do. Rewrite, in `story.json` only:
   - the type's `text`: 2 or 3 lines on how this person uses Claude, from their prompts
   - any title or line that reads flat. Count anything new you state.
4. **Privacy check.** Most people use Claude for work. Show every quote, repeated prompt, fact, the first prompt and the skill names before building. A skill's name can give away a company or an internal tool: if one does, use the next from `skills` in `stats.json` (on the skills screen, the toolbox line and the whole-year card's top skill tile), or drop it. Remove anything that names a company, client, product, repo, person, ticket, file or code, even if the filter let it through. Never add repo or project names, languages or file types.
5. **Build.** `python3 SKILL/scripts/build.py claude-wrapped/story.json claude-wrapped/site`.
6. **Give the link, first.** Before anything else, ask once: "A short link saves your story on claudewrapped.pages.dev for 400 days, so it fits in a message and gets a QR code. Anyone with it can see your whole story. Make one?"
   - **Yes:** build again with `--short`. It prints the short link, puts it in `site/link.txt` and in the page, and writes `site/qr.png`. Lead your next message with the short link and send the QR. A signed-in Claude account keeps one link: making it again later replaces the story at the same link. Only hashes of the account's email and id are sent, never the email.
   - **No, or the site can't be reached:** give the long link from `site/link.txt`. It keeps the story after `#`, so opening it never sends the story to a server. It is too long for a QR code.
   - Either way, say that anyone with the link can see every screen, and post or send it anywhere outside this chat only after a clear yes. Any change to `story.json` changes the long link: build again, with `--short` if they said yes (their short link stays the same).
7. **Render the images.** `node SKILL/scripts/render.cjs claude-wrapped/site` (pass `PLAYWRIGHT=<work folder>/node_modules/playwright`). It writes one PNG per screen, the collage, and the whole-year card in three shapes (`wrapped-story`, `wrapped-square`, `wrapped-wide`). Look at every PNG in `site/share/`: fix clipped words, overlaps with the footer and empty cards, then rebuild. The square and wide shapes have less room: keep the finale's title to one line and the haiku's lines short.
8. **Confirm, then record.** Send `share/collage.png` and wait for the person's OK. Recording runs in real time and starts over after any change. Then `node SKILL/scripts/render.cjs claude-wrapped/site --video` (also needs `npx playwright install ffmpeg`). The video plays only the story's `reel`: the key screens, 30 seconds in all.
9. **Offer a claude.ai page**, and publish only after a clear yes: `site/index.html` as a new claude.ai artifact with the story's title. It starts private. Then declare the `downloads` capability, so Save image works there; a claude.ai link refuses Web Share, so the page hides its Share button and offers Save.
10. **Clean up.** Offer to delete `private`. Never publish anything from it. If the collector said session logs are kept under 365 days, suggest adding `"cleanupPeriodDays": 400` to `~/.claude/settings.json`, so next year's Wrapped has every session and not just the totals. Add it only on a yes, keeping the file's other settings. Close with the link again, then the files.

## The story

Five acts. The cover opens, the whole-year card and the share screen close.

1. **How much:** cover, prompts (words against a famous book), sessions by month, every day (heatmap, share of days since the first), your hours (the Claude day split, after midnight).
2. **What you did together:** top 3 uses, Claude's toolbox (well-known shell commands only), your top 3 skills (a screen of its own when three or more skills were used at least five times each; otherwise the top skill is a line on the toolbox screen), lines written (printed pages, stack height).
3. **The conversation:** your voice on repeat, your catchphrase (per day), Claude's catchphrases.
4. **A breather:** fun facts, a 2×2 of real smiles (hellos, the fastest comeback after a usage limit, the longest prompt, thank-yous against pleases).
5. **The reveal:** the token total (novels, years of reading), the models (top 3, family shares, a special mention for Fable when it is not in the top 3), your Claude type, the bento with your months as bars, and the share screen: the card in three shapes, with Share image, Copy link and Generate yours.

**Sharing.** Every screen has a share button. It draws that screen into a 1080×1920 PNG in the page and opens a sheet with Share (the phone's share sheet), Save image, and the story's link. Copy link saves the story on the viewer site and copies a short link; the sheet says so before anyone taps it. On the whole-year card and the share screen the button reads "Share your year", and the sheet adds Story 9:16, Square 1:1 and Wide 16:9.

When last year's data exists, screens carry a pill ("▲ 2.4× vs 2025") and the cover says which year this is. Otherwise the cover says it is the first.

## Voice

- Claude narrates, talking to the person: warm, dry, concrete, short. Sentence case, no exclamation marks.
- A claim, not a label. Every number has its unit and, where one fits, a comparison a person can picture.
- Key words go in orange: `==word==`, one or two per screen. Bold: `*word*`. Line break: `\n`.
- About 0.3 s of screen time per word: a 6 s screen holds about 20 words.

## story.json

Top level: `title`, `who`, `year`, `repo` (the plugin's GitHub; the footer shows the viewer site, which links to it), `pace` (optional, default 1.35: the page holds each screen that much longer than the video), `reel`, `slides`.

`reel` is the video's cut: `[id, seconds]` pairs, 30 seconds in all. The drafter picks cover 3, prompts 3, every day 4, top uses 4, catchphrase 3, tokens 4, type 4 and the whole-year card 5. Keep it at 30 seconds and end on the whole-year card.

Every screen: `kind`, `id` (a-z, 0-9, -), `seconds` (even; its length in the video), `mood` (`ivory`, `sand`, `clay`, `ember`; ember is dark). Optional: `spark` (`tr`, `bl`, `c`: a large faded spark), `note` (a small source line), `delta` (the vs-last-year pill; `▼` turns it orange).

Numbers roll up like an odometer. Keep them short: `71.7B`, `3,067`, `97%`.

| kind | fields |
|---|---|
| cover | eyebrow, title, text |
| stat | eyebrow, number, unit, text, note, delta |
| months | eyebrow, title, bars `[label, n, shown]`, text, delta |
| heatmap | eyebrow, title, days `{"YYYY-MM-DD": n}`, text, delta |
| clock | eyebrow, title, grid (7 rows Mon–Sun × 24 hours), text |
| uses | eyebrow, title, rows `[name, line, share %]` (3), text; for models also families `[name, %, colour]` and mention |
| terminal | eyebrow, title, window, rows `[line, value]` (8 at most), text |
| quote | eyebrow, quote, text, sign |
| facts | eyebrow, title, tiles `[value, label]` (4), text |
| profile | eyebrow, name, text, tags (3) |
| bento | eyebrow, title, tiles `[value, label, size, "hot" or "dark"?]`; size `s` 1×1, `w` 2×1, `l` 2×2, `bars` the sessions screen's months as bars under the grid (value: a short note under them), four columns, 16 cells, numbers over 999 as 4.2K, 1.3M, 24.9B. The whole-year card; it is also drawn square and wide. |
| share | eyebrow, title, text. The closing screen: the page adds the three shapes and the Share image and Copy link buttons. |

## The Claude type

`draft.py` scores nine types against a typical level and takes the highest: Simplifier (asks why, or for it simpler), Reviewer, Debugger, Builder, Shipper, Inspector (tests and checks), Architect (plans first), Conductor (subagents), Night Owl. Override it if the prompts say otherwise.

## Not affiliated

An unofficial, fan-made project, not made or endorsed by Anthropic. The spark is an original drawing, not Claude's logo. Anthropic's typefaces are used only if the person has them installed; otherwise Space Grotesk and JetBrains Mono.
