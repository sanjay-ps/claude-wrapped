---
name: claude-wrapped
description: Make a Claude Wrapped, a vertical Spotify-Wrapped-style story of your year with Claude Code, in Claude's colours. Prompts and words, sessions by month, a day heatmap, your hours, your top uses, Claude's toolbox, lines written, your voice on repeat and your catchphrase, Claude's own catchphrases, fun facts, the token total, the models you used, your Claude type and a bento of the whole year, compared with last year when that data exists. Nothing about repos or code is shown. Makes an HTML story with music, a share image per screen, a collage and a video. Use for "Claude wrapped", "my year with Claude", "my Claude stats" or a year in review.
---

# Claude Wrapped

A vertical story of one person's year with Claude Code, told by Claude. It ends in:

- `site/index.html`: the story to tap through, with music. A share button turns any screen into an image, and the last screen comes in three shapes.
- `site/share/wrapped-story.png` (1080×1920), `wrapped-square.png` (1080×1080) and `wrapped-wide.png` (1920×1080): the last screen, ready to post. Square suits most feeds; wide suits LinkedIn and X.
- `site/share/claude-wrapped.mp4`: the same story as a 1080×1920 video
- `site/share/collage.png`: every screen in one image, plus one PNG per screen
- `site/link.txt`: a link that opens the story in the viewer on any device, with the whole story inside it

`SKILL` below is this skill's folder. Work in a folder named `claude-wrapped`, outside any repo (if it sits inside one, add it to `.git/info/exclude`: `private/` holds everything the person typed).

This needs Claude Code on the person's own computer, because the data lives there. In a chat or a cloud session, stop and say so.

## Before you start

- **Required:** Python 3.
- **For images and video:** Node, Google Chrome, ffmpeg, and `npm i playwright` in the work folder. Ask before installing anything.
- **Nothing is uploaded.** `build.py` fetches the two fonts from Google Fonts once and puts them inside the page, so the page needs no network. The music and the share images are made in the page.

## Where the numbers come from

| Source | Has | Misses |
|---|---|---|
| `~/.claude/stats-cache.json` (the `/stats` cache) | Every day's sessions and tool calls, and tokens by model, up to `lastComputedDate`. Kept after logs are deleted. | Prompts. Anything after its date. |
| Session logs, `~/.claude/projects` | Prompts, tools, lines, Claude's replies | Sessions older than `cleanupPeriodDays` (default 30) |
| `~/.claude/history.jsonl` | Typed terminal prompts, kept longer than the logs | Tokens |

Totals (tokens, sessions, days, months) come from the cache plus the logs after it. The rest comes from what survives. Suggest the person raises `cleanupPeriodDays` and runs `/stats` now and then, so next year is complete.

## Steps

1. **Count.** `python3 SKILL/scripts/collect.py claude-wrapped/private [year]`. It writes `private/stats.json` and `private/prompts.jsonl`, and says whether last year's data exists.
2. **Draft.** `python3 SKILL/scripts/draft.py claude-wrapped/private/stats.json claude-wrapped/story.json [FirstName]`. Every number and comparison is filled in. Show the plan as a short table (#, screen, the numbers) and confirm it.
3. **Read and rewrite.** Say you will read their prompts in this session, then skim `private/prompts.jsonl` for what only they do. Rewrite, in `story.json` only:
   - the type's `text`: 2 or 3 lines on how this person uses Claude, from their prompts
   - the finale's `haiku`: 5-7-5, about their year, with their catchphrase or habit in it
   - any title or line that reads flat. Count anything new you state.
4. **Privacy check.** Most people use Claude for work. Show every quote, repeated prompt, fact and the first prompt before building. Remove anything that names a company, client, product, repo, person, ticket, file or code, even if the filter let it through. Never add repo or project names, languages or file types.
5. **Build.** `python3 SKILL/scripts/build.py claude-wrapped/story.json claude-wrapped/site`.
6. **Render the images.** `node SKILL/scripts/render.cjs claude-wrapped/site` (pass `PLAYWRIGHT=<work folder>/node_modules/playwright`). It writes one PNG per screen, the collage, and the last screen in three shapes (`wrapped-story`, `wrapped-square`, `wrapped-wide`). Look at every PNG in `site/share/`: fix clipped words, overlaps with the footer and empty cards, then rebuild. The square and wide shapes have less room: keep the finale's title to one line and the haiku's lines short.
7. **Offer the viewer link.** `build.py` wrote it to `site/link.txt` and printed it. It opens the story on any phone or computer, with nothing to host. Tell the person plainly that the link holds the whole story: anyone who has it can see every screen. Share it, or paste it anywhere outside this chat, only after a clear yes. The story sits after `#`, so opening the link never sends it to the server. After any change to `story.json`, build again: the link changes too.
8. **Confirm, then record.** Send `share/collage.png` and wait for the person's OK. Recording runs in real time and starts over after any change. Then `node SKILL/scripts/render.cjs claude-wrapped/site --video` (also needs `npx playwright install ffmpeg`).
9. **Offer a claude.ai page**, and publish only after a clear yes: `site/index.html` as a new claude.ai artifact with the story's title. It starts private. Then declare the `downloads` capability, so Save image works there; a claude.ai link refuses Web Share, so the page hides its Share button and offers Save.
10. **Clean up.** Offer to delete `private`. Never publish anything from it.

## The story

Five acts. The first and last screens stay put.

1. **How much:** cover, prompts (words against a famous book), sessions by month, every day (heatmap, share of days since the first), your hours (the Claude day split, after midnight).
2. **What you did together:** top 3 uses, Claude's toolbox (well-known shell commands only), lines written (printed pages, stack height).
3. **The conversation:** your voice on repeat, your catchphrase (per day), Claude's catchphrases.
4. **A breather:** fun facts, a 2×2 of real smiles (hellos, the fastest comeback after a usage limit, the longest prompt, thank-yous against pleases).
5. **The reveal:** the token total (novels, years of reading), the models (top 3, family shares, a special mention for Fable when it is not in the top 3), your Claude type, and the bento with the haiku.

**Sharing.** Every screen has a share button. It draws that screen into a 1080×1920 PNG in the page and opens a sheet with Share (the phone's share sheet) and Save image. On the last screen the button reads "Share your year", the sheet adds Story 9:16, Square 1:1 and Wide 16:9, and it opens by itself when the story ends.

When last year's data exists, screens carry a pill ("▲ 2.4× vs 2025") and the cover says which year this is. Otherwise the cover says it is the first.

## Voice

- Claude narrates, talking to the person: warm, dry, concrete, short. Sentence case, no exclamation marks.
- A claim, not a label. Every number has its unit and, where one fits, a comparison a person can picture.
- Key words go in orange: `==word==`, one or two per screen. Bold: `*word*`. Line break: `\n`.
- About 0.3 s of screen time per word: a 6 s screen holds about 20 words.

## story.json

Top level: `title`, `who`, `year`, `repo` (the footer link), `pace` (optional, default 1.35: the page holds each screen that much longer than the video), `slides`.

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
| bento | eyebrow, title, haiku, tiles `[value, label, size, "hot" or "dark"?]`; size `s` 1×1, `w` 2×1, `l` 2×2, four columns, about 20 cells. Last screen; it is also drawn square and wide. |

## The Claude type

`draft.py` scores nine types against a typical level and takes the highest: Simplifier (asks why, or for it simpler), Reviewer, Debugger, Builder, Shipper, Inspector (tests and checks), Architect (plans first), Conductor (subagents), Night Owl. Override it if the prompts say otherwise.

## Not affiliated

An unofficial, fan-made project, not made or endorsed by Anthropic. The spark is an original drawing, not Claude's logo. Anthropic's typefaces are used only if the person has them installed; otherwise Space Grotesk and JetBrains Mono.
