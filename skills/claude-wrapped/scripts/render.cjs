#!/usr/bin/env node
// Usage: node render.cjs out_dir [--video]
// Writes out_dir/share/<screen>.png (1080x1920), share/collage.png (every screen in story order), the whole-year card as
// share/wrapped-story.png (1080x1920), wrapped-square.png (1080x1080) and wrapped-wide.png (1920x1080) and,
// with --video, share/claude-wrapped.mp4: the story's reel (its key screens, 30 seconds), 1080x1920, 30 fps, with the page's own music.
// Needs Playwright (npm i playwright; set PLAYWRIGHT to its path if it isn't next to this script), Google Chrome and ffmpeg.
const fs = require('fs'), path = require('path'), os = require('os'), { execFileSync } = require('child_process');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');
const out = path.resolve(process.argv[2] || '.'), share = path.join(out, 'share'), HOST = 'http://wrapped.invalid/';
const serve = r => {
  const f = path.resolve(out, '.' + decodeURIComponent(new URL(r.request().url()).pathname).replace(/\/$/, '/index.html'));
  if (!f.startsWith(out + path.sep) || !fs.existsSync(f)) return r.fulfill({ status: 404 });
  r.fulfill({ contentType: f.endsWith('.html') ? 'text/html' : 'application/octet-stream', body: fs.readFileSync(f) });
};

(async () => {
  fs.mkdirSync(share, { recursive: true });
  const b = await chromium.launch({ channel: 'chrome', args: ['--disable-partial-raster', '--disable-gpu-rasterization'] });
  const c = await b.newContext({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 }); await c.route(HOST + '**', serve);
  const p = await c.newPage(); p.on('pageerror', e => console.error('page error:', e.message));
  await p.goto(HOST + '?still=1'); const { names, finale } = await p.evaluate(() => ({ names: window.__wrapped.names, finale: window.__wrapped.finale }));
  for (const n of names) {
    await p.goto('about:blank'); await p.goto(HOST + '?still=1#' + n); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(900);
    await p.screenshot({ path: path.join(share, n + '.png') }); console.log(n);
  }
  collage(names);
  for (const [shape, w, h] of [['story', 540, 960], ['square', 540, 540], ['wide', 960, 540]]) {  // the whole-year card, ready for any feed
    await p.setViewportSize({ width: w, height: h });
    await p.goto('about:blank'); await p.goto(HOST + `?still=1&ratio=${shape}#${finale}`); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(900);
    await p.screenshot({ path: path.join(share, `wrapped-${shape}.png`) }); console.log(`wrapped-${shape}.png`);
  }
  await c.close();
  if (process.argv.includes('--video')) await video(b);
  await b.close();
})();

function collage(names) {
  // Two rows of up to nine, so the sheet reads like a strip; the tile filter keeps story order
  const rows = Math.ceil(names.length / 9), cols = Math.ceil(names.length / rows), list = path.join(os.tmpdir(), `wrapped-collage-${process.pid}.txt`);
  fs.writeFileSync(list, names.map(n => `file '${path.join(share, n + '.png').replace(/'/g, "'\\''")}'`).join('\n'));
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-vf',
    `scale=360:640,tile=${cols}x${rows}:padding=16:margin=32:color=0x1F1E1D`, '-frames:v', '1', path.join(share, 'collage.png')]);
  fs.rmSync(list); console.log(`collage.png (${cols}×${rows})`);
}

async function video(b) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'wrapped-'));
  // The recorder can lose a strip at the bottom, so the page is taller than the story; a white bar under it marks the start
  const v = await b.newContext({ viewport: { width: 1080, height: 2000 }, recordVideo: { dir: tmp, size: { width: 1080, height: 2000 } } }); await v.route(HOST + '**', serve);
  const q = await v.newPage(); await q.goto(HOST + '?still=rec'); await q.evaluate(() => document.fonts.ready); await q.waitForTimeout(1200);
  const total = (await q.evaluate(() => window.__wrapped.durs)).reduce((a, x) => a + x, 0), wav = path.join(tmp, 'music.wav');  // the reel, as the recording page plays it
  fs.writeFileSync(wav, Buffer.from(await q.evaluate(t => window.__wrapped.audio(t), total), 'base64'));
  await q.evaluate(() => { document.body.style.background = '#000'; const m = document.createElement('div'); m.style.cssText = 'position:fixed;left:0;top:1940px;width:100%;height:30px;background:#fff'; document.body.appendChild(m); window.__wrapped.record(); });
  await q.waitForTimeout(total * 1000 + 1500); await v.close();
  const f = path.join(tmp, fs.readdirSync(tmp).find(x => x.endsWith('.webm')));
  const seen = execFileSync('ffmpeg', ['-loglevel', 'error', '-t', '12', '-i', f, '-vf', 'crop=1000:12:40:1948,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-f', 'null', '-']).toString();
  let at = 0, start = null;
  for (const l of seen.split('\n')) { const t = l.match(/pts_time:([\d.]+)/), y = l.match(/YAVG=([\d.]+)/); if (t) at = +t[1]; if (y && +y[1] > 150) { start = at; break; } }
  if (start === null) throw new Error('start marker not found in the recording');
  // the page renders its own music offline; social loudness is -14 LUFS
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-ss', String(start), '-i', f, '-i', wav, '-t', String(total),
    '-filter_complex', '[0:v]crop=1080:1920:0:0,fps=30[v];[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]', '-map', '[v]', '-map', '[a]',
    '-c:v', 'libx264', '-crf', '20', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', path.join(share, 'claude-wrapped.mp4')]);
  fs.rmSync(tmp, { recursive: true }); console.log('claude-wrapped.mp4');
}
