import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// js/title-mask.js 를 불러온다 (전역 스크립트)
const window = {};
new Function('window', readFileSync(new URL('../shareal/js/title-mask.js', import.meta.url), 'utf8'))(window);
const {extractPropertyFloor, getPropertyDisplayTitle} = window;
const props = JSON.parse(readFileSync(new URL('../shareal/data/properties.json', import.meta.url), 'utf8'));

// ── 아래는 index.html / housing.html / commercial.html 에 똑같이 들어 있던 "원래" 코드를
// 그대로 옮긴 것. title-mask.js 가 이것과 한 건도 다르지 않아야 한다.
function origExtractPropertyFloor(p) {
  if (!p) return '';
  const floorRaw = (p.floor || '').trim();
  const mFloor = floorRaw.match(/([B지하\d]+층|반지하|옥탑)/);
  if (mFloor) {
    return mFloor[1] === '반지하' ? '반지하' : mFloor[1];
  }
  const title = p.title || '';
  const dongHo = p.dongHo || '';
  if (/(?:B\d+호|지0\d+호|반지하)/.test(title + ' ' + dongHo)) {
    return '반지하';
  }
  const mHoNum = (title + ' ' + dongHo).match(/(\d+)호/);
  if (mHoNum) {
    const num = parseInt(mHoNum[1], 10);
    if (num >= 100) {
      return Math.floor(num / 100) + '층';
    } else {
      return num + '층';
    }
  }
  return '';
}

function origGetPropertyDisplayTitle(p) {
  if (!p) return '';
  let title = (p.title || '').trim();
  const floorStr = origExtractPropertyFloor(p);

  // 송도동 지번 표기 매물은 주소에서 단지명 추출
  if (/^송도동\s*(일반상가|단지내상가|오피스텔|아파트)/.test(title)) {
    const match = (p.address || '').match(/\(([^)]+)\)/);
    if (match && match[1]) {
      const building = match[1].split(',')[0].trim();
      const mDong = (p.dongHo || '').match(/(\d+동|[A-Za-z]+동)/);
      const dong = mDong ? (mDong[1] + ' ') : '';
      return `${building} ${dong}${floorStr}`.trim();
    }
  }

  let t = title;
  // 1. 호실 범위: (2517~2519호) -> 25층
  t = t.replace(/\d+~\d+호/g, floorStr || '');
  // 2. 다중 호실: 201·202호, 201, 202호, 201+202호
  t = t.replace(/\d+[·,\+]\d+호\s*/g, '');
  // 3. 이미 층수와 호수가 함께 있는 경우: '1층 126호' -> '1층', '2층 204호' -> '2층'
  t = t.replace(/(\d+층)\s*[A-Za-z0-9\-]+호\s*/g, '$1 ');
  // 4. '지하층 A-B03호' -> '지하1층'
  t = t.replace(/지하층\s*[A-Za-z0-9\-]+호\s*/g, '지하1층 ');
  // 5. '301동 B-207호' -> '301동 B동 2층'
  t = t.replace(/B-(\d+)호/g, 'B동 $1호');
  // 6. 반지하 / B01호 / 지02호
  t = t.replace(/[B지]0?\d+호/g, floorStr || '반지하');
  // 7. 하이픈 호수: '오피스-2622호' -> '오피스 26층'
  t = t.replace(/-(\d+)호/g, ' $1층');

  // 8. 일반 \d+호 -> floorStr 치환
  if (floorStr) {
    if (t.includes(floorStr)) {
      t = t.replace(/\s*\d+호/g, '');
    } else {
      t = t.replace(/\d+호/g, floorStr);
    }
  } else {
    t = t.replace(/\s*\d+호/g, '');
  }

  // 9. '3개호실' -> '3개실' 등 호실 단어 정리
  t = t.replace(/(\d+)개호실/g, '$1개실');

  // 10. 빈 괄호 및 중복 공백 정리
  t = t.replace(/\(\s*\)/g, '');
  t = t.replace(/\s+/g, ' ').trim();
  // 11. 동 번호는 공개하지 않는다 (건물명 + 층까지만)
  t = t.replace(/(^|\s)(\d{1,3}|[A-Za-z]{1,2}|[가-힣])\s*동(?=\s|$)/g, ' ');
  t = t.replace(/\s+/g, ' ').trim();
  return t;
}

test('층 표기가 원래 코드와 모든 매물에서 같다', () => {
  for (const p of props) {
    assert.equal(extractPropertyFloor(p), origExtractPropertyFloor(p), p.id);
  }
});

test('손님용 매물 이름이 원래 코드와 모든 매물에서 같다', () => {
  for (const p of props) {
    assert.equal(getPropertyDisplayTitle(p), origGetPropertyDisplayTitle(p), p.id);
  }
});

test('빈 값·없는 값에도 터지지 않는다', () => {
  assert.equal(extractPropertyFloor(null), '');
  assert.equal(getPropertyDisplayTitle(null), '');
  assert.equal(getPropertyDisplayTitle({}), '');
});

// AGENTS.md: 공개 문구에는 호수뿐 아니라 동 번호도 넣지 않는다 (층까지만)
test('손님용 이름에 호수가 남지 않는다', () => {
  const leaked = props.map(p => getPropertyDisplayTitle(p)).filter(t => /\d+\s*호/.test(t));
  assert.deepEqual(leaked, [], '호수가 남은 매물명: ' + leaked.join(' | '));
});

test('손님용 이름에 동 번호가 남지 않는다', () => {
  const leaked = props.map(p => getPropertyDisplayTitle(p))
    .filter(t => /(^|\s)(\d{1,3}|[A-Za-z]{1,2})\s*동(?=\s|$)/.test(t));
  assert.deepEqual(leaked, [], '동 번호가 남은 매물명: ' + leaked.join(' | '));
});
