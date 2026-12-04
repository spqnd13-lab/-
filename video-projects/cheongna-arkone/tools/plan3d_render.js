// usage: node plan3d_render.js <plan_dir> <out_frames_dir> <seconds> [fps=30] [orbit=0] [still_t]
// three.module.js 는 ARKONE_ASSETS/work/node/node_modules/three/build 에서 복사해 plan3d.html 옆에 둔다(로컬 서버 없이 file:// 사용).
const path = require('path'), fs = require('fs');
const { chromium } = require(process.env.PW || '/opt/node-tools/node_modules/playwright');
(async () => {
  const [dir, out, secs, fps = 30, orbit = 0, still] = process.argv.slice(2);
  const root = process.env.ARKONE_ASSETS || '/home/user/arkone-assets';
  const work = path.join(root, 'work', 'plan3d_page'); fs.mkdirSync(work, { recursive: true });
  fs.copyFileSync(path.join(__dirname, 'plan3d.html'), path.join(work, 'index.html'));
  fs.copyFileSync(path.join(root, 'work/node/node_modules/three/build/three.module.js'), path.join(work, 'three.module.js'));
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--allow-file-access-from-files', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('console', m => console.log('page:', m.text())); p.on('pageerror', e => console.log('err:', e.message));
  // file:// 에서는 fetch 가 막혀서 가짜 주소로 파일을 내어 줌
  await p.route('http://plan.local/**', r => {
    const u = new URL(r.request().url()); const f = u.pathname.startsWith('/d/') ? path.join(path.resolve(dir), u.pathname.slice(3)) : path.join(work, u.pathname);
    const ct = f.endsWith('.js') ? 'text/javascript' : f.endsWith('.json') ? 'application/json' : f.endsWith('.png') ? 'image/png' : 'text/html';
    r.fulfill({ body: fs.readFileSync(f), contentType: ct });
  });
  await p.goto('http://plan.local/index.html?dir=/d&orbit=' + orbit);
  await p.waitForFunction(() => window.ready, null, { timeout: 60000 });
  const N = still ? 1 : Math.round(secs * fps);
  for (let i = 0; i < N; i++) {
    const t = still ? +still : i / fps;
    await p.evaluate(([t, T]) => window.setT(t, T), [t, +secs]);
    await p.screenshot({ path: path.join(out, String(i + 1).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 92 });
  }
  await b.close();
})();
