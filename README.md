<p align="center">
  <img src="docs/hero.jpg" alt="claude-wrapped: your year with Claude Code, wrapped" width="100%">
</p>

Your year with Claude Code, as a Spotify-Wrapped-style story in Claude's colours. Claude reads what Claude Code already keeps on your computer, counts your year, and tells it back to you in up to 17 screens, with its own music, then asks you to share it.

## What you get

<p align="center">
  <img src="docs/collage.jpg" alt="Every screen of a Claude Wrapped" width="100%">
</p>
<p align="center"><sub>Made-up data for a person called Alex (<a href="docs/example/story.json">docs/example/story.json</a>). Yours is counted from your own Claude Code files.</sub></p>

- **A link to your story**, given first. Say yes to a short link and it comes with a QR code (`site/qr.png`); that saves your story on claudewrapped.pages.dev. Say no and you get the long link, which keeps everything inside the link itself.
- `site/index.html`: the story to tap through, with music. Tap to go on, hold to pause, and share any screen as an image.
- `site/share/wrapped-story.png`, `wrapped-square.png` and `wrapped-wide.png`: your whole year on one card, in 9:16, 1:1 and 16:9.
- `site/share/claude-wrapped.mp4`: a 30-second 1080×1920 video of the key screens, with music, ready for a story or a post.
- `site/share/collage.png`, plus one PNG per screen.

The story, in five acts:

1. **How much:** prompts (and which famous book you out-wrote), sessions by month, a heatmap of every day, your hours.
2. **What you did together:** your top 3 uses, Claude's toolbox, your top 3 skills, lines written.
3. **The conversation:** what you said again and again, your catchphrase, and Claude's own catchphrases.
4. **Fun facts:** your hellos, how fast you came back after a usage limit, your longest prompt, thank-yous against pleases.
5. **The reveal:** the token total, the models you used, your Claude type, and the whole year in one screen, with your months as bars.

If this computer has last year's data, each screen shows how you compare: "▲ 2.8× vs 2025".

## Share it anywhere

<p align="center">
  <img src="docs/share.jpg" alt="The share sheet, and the last screen in wide 16:9 and square 1:1" width="100%">
</p>

Every screen has a share button that turns it into an image, right in the page, and gives you a link to your whole story. On the whole-year card, pick the shape for where you post it: **Story 9:16** for Instagram and WhatsApp, **Square 1:1** for most feeds, **Wide 16:9** for LinkedIn and X. On a phone, Share opens the phone's own share sheet; anywhere else, Save image downloads it. The story ends on a screen that asks you to share it.

## Install

```bash
claude plugin install wrapped --marketplace sanjay-ps/claude-wrapped
```

Or inside Claude Code:

```
/plugin marketplace add sanjay-ps/claude-wrapped
/plugin install wrapped@claude-wrapped
```

Then ask Claude: **"make my Claude wrapped"**.

To get a newer version later:

```bash
claude plugin update wrapped@claude-wrapped
```

Or turn on auto-update for this marketplace under `/plugin` → Marketplaces.

## Needs

- Claude Code on your own computer (the data lives there)
- Python 3
- For the images and the video: Node, Google Chrome, ffmpeg and Playwright. Claude asks before installing anything.

## Private by default

- Everything is counted on your computer, and making your Wrapped uploads nothing. The page is one file that works offline: its fonts are inside it, and the share images are made in your browser.
- Most people use Claude for work, so nothing about repos, projects, files, languages or code is ever shown. Quotes with links, paths, code, ticket numbers or @mentions are dropped, and Claude shows you every quote before building.
- Your raw prompts stay in a `private/` folder that Claude offers to delete at the end.
- Sharing is up to you. Your link keeps the story after the `#`, so opening it sends nothing to a server. Only Copy link uploads: it saves your story on claudewrapped.pages.dev for 400 days to give you a short link. Anyone with either link can see your whole story.

## Get more of your year

Claude Code deletes session logs after 30 days. The totals survive in the `/stats` cache, but the details (your prompts, hours, catchphrases) do not. For a complete Wrapped next year, add this to `~/.claude/settings.json`, keeping your other settings:

```json
{ "cleanupPeriodDays": 400 }
```

That keeps a whole year of logs with room to spare. Claude offers to set it at the end of a run.

## Not affiliated

An unofficial, fan-made project, not made or endorsed by Anthropic. The spark is an original drawing, not Claude's logo. Anthropic's typefaces are used only if you have them installed; otherwise Space Grotesk and JetBrains Mono (both SIL Open Font License). The music is generated in the page.

## License

[MIT](LICENSE)
