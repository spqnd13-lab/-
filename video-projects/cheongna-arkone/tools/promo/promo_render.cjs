// 모션그래픽 안내 영상 렌더: promo.html 을 Playwright 로 한 장씩 찍어 ffmpeg 로 묶고, audio.py 로 음악·나레이션을 섞음.
// usage: node tools/promo/promo_render.cjs <ad|dm> [--still 1.5,8,20]
// 연락처는 비공개 저장소 파일(CONTACT)에서만 읽음. 결과·타임라인은 OUT(공개 저장소 밖)에만 씀.
const { chromium } = require('playwright');
const { execFileSync, spawn } = require('child_process');
const fs = require('fs'), path = require('path');

const variant = process.argv[2] || 'ad';
const stillArg = process.argv.indexOf('--still');
const ASSETS = process.env.ARKONE_ASSETS || '/home/user/arkone-assets';
const VO = process.env.VO_DIR || ASSETS + '/out/vo_promo';
const OUT = process.env.OUT || ASSETS + '/out/promo';
const CONTACT = process.env.CONTACT || '/home/user/homebiz-ops/studio/arkone/contact.json';
const HERE = __dirname, PROJ = path.resolve(HERE, '../..');
fs.mkdirSync(OUT, { recursive: true });

const contact = JSON.parse(fs.readFileSync(CONTACT, 'utf8'));
const dur = id => +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', `${VO}/${id}.wav`]).toString();
// 화면 자막(말한 내용을 읽기 쉽게 단위 표기)
const CAP = {
  m1: '청라 아크원 푸르지오 오피스텔,\n핵심만 쏙쏙 정리해 드릴게요!',
  m2: '오피스텔 987실, 전용 105~136㎡\n넓은 중대형이에요',
  m3: '마곡 · 강남구청 · 여의도까지\n한 번에 이어질 예정이에요',
  m4: '스타필드 · 돔구장 · 대형 병원까지\n생활 인프라도 들어설 예정이고요',
  m5: '아이 키우는 집이라면,\n단지 앞 초등학교 신설 예정도 반가운 소식',
  m6: '바다 · 도시 · 골프장 조망,\n집 안엔 멀티 발코니까지!',
  m7a: '모델하우스 방문 예약은\n아래 [문의하기]로 편하게 남겨 주세요!',
  m7d: "타입별 평면이 궁금하시면\n댓글에 '아크원' 남겨 주세요!",
};
const ids = ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', variant === 'ad' ? 'm7a' : 'm7d'];
const LEAD = .35, TAIL = .55;
let t = 0; const scenes = [], captions = [], vo = [];
ids.forEach((id, i) => {
  const d = dur(id), a = t, b = t + LEAD + d + TAIL + (i === 6 ? 1.8 : 0);  // 마지막 CTA 는 조금 더 머묾
  scenes.push([+a.toFixed(3), +b.toFixed(3)]);
  captions.push([+(a + LEAD).toFixed(3), +(a + LEAD + d + .15).toFixed(3), CAP[id]]);
  vo.push({ id, at: +(a + LEAD).toFixed(3) });
  t = b;
});
const T = +t.toFixed(3), FPS = 30, N = Math.round(T * FPS);
const tag = `promo_${variant}`;
fs.writeFileSync(`${OUT}/${tag}.json`, JSON.stringify({
  name: tag, duration: T,
  audio: { vo, duck: .42, music: { style: 'pulse', bpm: 108, bed_gain: .9, hits: [0], ticks: scenes.slice(1).map(s => s[0]), whoosh: [], riser: [] } },
}, null, 1));
const ts = x => new Date(x * 1000).toISOString().slice(11, 23).replace('.', ',');
fs.writeFileSync(`${OUT}/${tag}.srt`, captions.map((c, k) => `${k + 1}\n${ts(c[0])} --> ${ts(c[1])}\n${c[2].replace(/[\[\]]/g, '')}\n`).join('\n'));

(async () => {
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + HERE + '/promo.html?root=' + encodeURIComponent(ASSETS));
  await page.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => { throw new Error('이미지 못 읽음 ' + i.src); }))); });
  await page.evaluate(cfg => window.setup(cfg), { variant, contact, scenes, captions: captions.map(c => [c[0], c[1], c[2].replace(/[\[\]]/g, '')]) });
  // 자막 줄바꿈은 CSS 로: \n → white-space
  await page.addStyleTag({ content: '#sub span{white-space:pre-line}' });
  if (stillArg > 0) {
    for (const s of process.argv[stillArg + 1].split(',').map(Number)) {
      await page.evaluate(x => window.render(x), s);
      await page.screenshot({ path: `${OUT}/${tag}_still_${s}.jpg`, type: 'jpeg', quality: 85 });
    }
    await browser.close(); console.log('stills', OUT, 'T', T, 'scenes', scenes); return;
  }
  const silent = `${OUT}/${tag}_v.mp4`;
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < N; f++) {
    await page.evaluate(x => window.render(x), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log(`${tag} ${f}/${N}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await browser.close();
  const wav = `${OUT}/${tag}.wav`, name = variant === 'ad' ? '청라아크원_모션그래픽_광고판.mp4' : '청라아크원_모션그래픽_DM판.mp4';
  execFileSync('python3', [`${PROJ}/tools/audio.py`, `${OUT}/${tag}.json`, VO, wav], { stdio: 'inherit' });
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', `${OUT}/${name}`]);
  console.log('done', `${OUT}/${name}`, 'T', T);
})().catch(e => { console.error(e); process.exit(1); });
