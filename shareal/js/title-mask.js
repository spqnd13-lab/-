/**
 * 손님에게 보여 줄 매물 이름 만들기 — 호수와 동 번호를 가리고 층까지만 남깁니다.
 *
 * 메인(index.html), 주택(housing.html), 상가(commercial.html), 인천비즈(biz.html)가 함께 씁니다.
 * 원래 네 쪽에 똑같은 사본이 있었는데, 사본이 갈라지면 어느 한 쪽에서 동·호수가 그대로 공개될 수
 * 있어 한 파일로 모았습니다. 규칙을 바꿀 일이 있으면 이 파일만 고치세요.
 */
(function (global) {
  function extractPropertyFloor(p) {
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

  function getPropertyDisplayTitle(p) {
    if (!p) return '';
    let title = (p.title || '').trim();
    const floorStr = extractPropertyFloor(p);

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
  global.extractPropertyFloor = extractPropertyFloor;
  global.getPropertyDisplayTitle = getPropertyDisplayTitle;
})(window);
