// 임대문의 포스터 HTML을 인쇄용 PDF와 미리보기 PNG로 굽는다.
//   node tools/rent_poster_shot.cjs <rent_posters.html> <저장 폴더>
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const html = path.resolve(process.argv[2]);
  const out = path.resolve(process.argv[3] || path.dirname(html));
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const p = await b.newPage();
  await p.goto('file://' + html, { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);

  // 인쇄용: A4 가로 한 장에 포스터 한 장
  const pdf = path.join(out, 'rent_posters.pdf');
  await p.pdf({ path: pdf, format: 'A4', landscape: true, printBackground: true,
                margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  console.log(pdf);

  // 미리보기 PNG (매물번호별)
  const n = await p.locator('.poster').count();
  for (let i = 0; i < n; i++) {
    const el = p.locator('.poster').nth(i);
    const id = await el.getAttribute('data-id');
    const png = path.join(out, `poster_${id}.png`);
    await el.screenshot({ path: png, scale: 'css' });
    console.log(png);
  }
  await b.close();
})();
