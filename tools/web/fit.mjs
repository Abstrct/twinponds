// Does the player fit? Opens web/play/ in Chrome at phone and tablet sizes, both ways up, notch and all, on every
// kind of screen and pad size, and fails if a button touches the picture, another button or the edge.
//   node tools/web/fit.mjs [folder for pictures]
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, extname } from 'node:path';
const WEB = new URL('../../web', import.meta.url).pathname.replaceAll('%20', ' '), OUT = process.argv[2];
const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
// width and height of the page with the browser's bars showing; top, side and bottom insets
const SIZES = [
  ['old small phone', 320, 454], ['iPhone SE', 375, 548], ['small Android', 360, 560], ['iPhone 14', 390, 664], ['iPhone 16 Pro', 402, 678],
  ['iPhone 16 Pro, app', 402, 874, 62, 0, 34], ['iPhone Pro Max', 440, 764], ['foldable', 673, 721], ['iPad mini', 744, 1026], ['iPad', 820, 1073], ['iPad 13', 1032, 1278],
  ['small Android, side', 640, 280], ['iPhone SE, side', 667, 331], ['Android, side', 800, 312, 0, 28, 0], ['iPhone 14, side', 844, 340, 0, 47, 21], ['iPhone 16 Pro, side', 874, 352, 0, 62, 21],
  ['iPhone 16 Pro, app, side', 874, 402, 0, 62, 21], ['iPhone Pro Max, side', 956, 390, 0, 62, 21], ['iPad mini, side', 1133, 650], ['iPad, side', 1180, 713], ['iPad 13, side', 1376, 937]];
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.png': 'image/png' };
const srv = createServer((q, r) => { try { let p = q.url.split('?')[0]; if (p.endsWith('/')) p += 'index.html';
  const b = readFileSync(join(WEB, p)); r.writeHead(200, { 'Content-Type': TYPES[extname(p)] || 'application/octet-stream' }); r.end(b); } catch { r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const dir = mkdtempSync(join(tmpdir(), 'tpfit')), nap = t => new Promise(r => setTimeout(r, t));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--no-first-run', '--disable-extensions', '--mute-audio', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const port = await new Promise(r => { let s = ''; chrome.stderr.on('data', d => { const m = (s += d).match(/127\.0\.0\.1:(\d+)\//); if (m) r(m[1]); }); });
let bad = 0, n = 0;
try {
  let t; while (!(t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x => x.type === 'page'))) await nap(100);
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let id = 0; const wait = {}; ws.onmessage = m => { const d = JSON.parse(m.data); if (wait[d.id]) wait[d.id](d); };
  const call = (method, params = {}) => new Promise((r, x) => { wait[++id] = d => d.error ? x(new Error(method + ': ' + d.error.message)) : r(d.result); ws.send(JSON.stringify({ id, method, params })); });
  const ev = async e => { const r = await call('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
  const size = async ([, w, h, top = 0, side = 0, bottom = 0]) => {
    await call('Emulation.setSafeAreaInsetsOverride', { insets: { top, left: side, right: side, bottom } });
    await call('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: true });
  };
  await call('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await size(SIZES[4]);
  for (const pad of [1, 0, 2]) {
    await call('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/play/` });
    await ev(`(async()=>{while(!window.TP||!TP.frames)await new Promise(r=>setTimeout(r,50));localStorage.setItem('tp:settings','{"sound":false,"padSize":${pad}}')})()`);
    await call('Page.reload'); await nap(300);
    await ev(`(async()=>{while(!window.TP||!TP.frames)await new Promise(r=>setTimeout(r,50))})()`);
    for (const s of SIZES) {
      await size(s);
      for (const ctx of ['event', 'name', 'final']) {
        const r = await ev(`(async()=>{
          const $=q=>document.querySelector(q),app=$('#app'),ctx='${ctx}';
          app.dataset.ctx=ctx;$('.pad').classList.toggle('event',ctx==='event');
          $('.dword').textContent=ctx==='event'?'Steer':'';
          for(const [n,w] of [['A','Rabbits'],['B','Let out'],['X','Drink'],['Y','Squirt']])$('.fb-'+n+' .word').textContent=ctx==='event'?w:'';
          TP.layout();
          await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
          const box=(n,q)=>{const e=$(q);if(!e||!e.offsetWidth||getComputedStyle(e).display==='none')return[];const b=e.getBoundingClientRect();return[[n,b.left,b.top,b.right,b.bottom]]};
          const B=[...box('picture','#stage'),...box('d-pad','.dpad'),...['A','B','X','Y'].flatMap(n=>box(n,'.fb-'+n)),...box('Select','.sb[data-b=SELECT]'),...box('Start','.sb[data-b=START]'),
            ...(ctx==='event'?box('the d-pad word','.dword'):[]),...['a.tbtn','[data-act=sound]','#top [data-act=settings]'].flatMap(q=>box(q,q)),...box('Type your name','.typebtn'),...box('Save','.sharebtn')];
          const S=getComputedStyle($('.safe-probe')),L=parseFloat(S.paddingLeft),R=innerWidth-parseFloat(S.paddingRight),T=parseFloat(S.paddingTop),D=innerHeight-parseFloat(S.paddingBottom),o=[];
          if(app.clientWidth!==${s[1]}||app.clientHeight!==${s[2]})o.push('page is '+app.clientWidth+'x'+app.clientHeight);
          B.forEach((a,i)=>{if(a[1]<L-1||a[3]>R+1||a[2]<T-1||a[4]>D+1)o.push(a[0]+' is off the edge');
            for(const b of B.slice(i+1)){const w=Math.min(a[3],b[3])-Math.max(a[1],b[1]),h=Math.min(a[4],b[4])-Math.max(a[2],b[2]);
              // the four round buttons sit in a diamond, so their corners may pass
              if('ABXY'.includes(a[0])&&'ABXY'.includes(b[0]))continue;
              if(w>.5&&h>.5)o.push(a[0]+' touches '+b[0]+' by '+Math.round(Math.min(w,h)))}});
          const p=B[0],d=B[1];return{o,pic:Math.round(p[3]-p[1])+'x'+Math.round(p[4]-p[2]),pad:Math.round(d[3]-d[1])}})()`);
        n++;
        if (r.o.length) { bad++; console.log(`${s[0]} ${s[1]}x${s[2]}, ${ctx}, pad ${pad}: ${r.o.join('; ')}`); }
        if (ctx === 'event' && pad === 1) console.log(`  ${s[0].padEnd(26)} picture ${r.pic}, d-pad ${r.pad}`);
        if (OUT && pad === 1) writeFileSync(join(OUT, `${s[1]}x${s[2]}_${ctx}.png`), Buffer.from((await call('Page.captureScreenshot')).data, 'base64'));
      }
    }
  }
} finally { chrome.kill(); srv.close(); await nap(300); rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); }
console.log(bad ? `${bad} of ${n} don't fit` : `all ${n} fit`);
process.exit(bad ? 1 : 0);
