/**
 * 매물 종류·지역 판별 — 주택(housing) 페이지와 상가(commercial) 페이지, 첫 화면 '매물 찾기'가 함께 씁니다.
 *
 * 규칙은 각 목록 페이지에 있던 것을 그대로 옮긴 것입니다. 두 페이지의 지역 범위는 원래부터 서로 다르며
 * (예: 미추홀구에 주안·도화를 포함하는 쪽은 주택 페이지뿐), 여기서도 일부러 다르게 둡니다.
 * 첫 화면 건수와 목록 페이지 건수가 어긋나지 않게 하려면 이 파일만 고치세요.
 */
(function (global) {
  var housing = {
    type: function (p, type) {
      if (type === 'ALL') return true;
      var t = String(p.type || ''), title = String(p.title || '');
      if (type === '오피스텔') return t === '오피스텔' || title.includes('오피스텔');
      if (type === '빌라/다세대') return t.includes('빌라') || t.includes('다세대');
      if (type === '아파트') return t.includes('아파트');
      if (type === '단독/다가구') return t.includes('단독') || t.includes('다가구');
      return true;
    },
    region: function (p, region) {
      if (region === 'ALL') return true;
      var addr = p.address || '', title = p.title || '';
      var isSongdo = p.regionDong === '송도동' || addr.includes('송도') || title.includes('송도');
      if (region === '송도동') return isSongdo;
      if (region === '연수구') return (p.regionGu === '연수구' || addr.includes('연수구')) && !isSongdo;
      if (region === '부평구') return p.regionGu === '부평구' || addr.includes('부평');
      if (region === '미추홀구') return p.regionGu === '미추홀구' || addr.includes('미추홀') || addr.includes('주안') ||
        addr.includes('도화') || addr.includes('숭의') || addr.includes('용현') || addr.includes('학익');
      if (region === '서구') return p.regionGu === '서구' || addr.includes('서구') || addr.includes('청라') || addr.includes('검단');
      if (region === '남동구') return p.regionGu === '남동구' || addr.includes('남동구') || addr.includes('구월') ||
        addr.includes('간석') || addr.includes('만수') || addr.includes('논현');
      if (region === '계양구') return p.regionGu === '계양구' || addr.includes('계양') || addr.includes('계산') || addr.includes('작전');
      if (region === '부천/기타') return p.regionCity === '부천시' || p.regionCity === '그외' || p.regionCity === '서울시' ||
        addr.includes('부천') || addr.includes('서울') || addr.includes('김포') || addr.includes('시흥');
      return true;
    }
  };

  var commercial = {
    type: function (p, type) {
      if (type === 'ALL') return true;
      var t = String(p.type || ''), title = String(p.title || '');
      if (type === '상가') return t.includes('상가') || title.includes('상가');
      if (type === '사무실') return t.includes('사무실') || title.includes('사무실');
      if (type === '공장/창고') return t.includes('공장') || t.includes('창고') || t.includes('지식산업센터');
      if (type === '통건물') return p.id === 'P-ES-39' || title.includes('통건물') || t === '사옥·통건물';
      return true;
    },
    region: function (p, region) {
      if (region === 'ALL') return true;
      var addr = p.address || '', title = p.title || '';
      if (region === '송도동') return p.regionDong === '송도동' || title.includes('송도') || addr.includes('송도');
      if (region === '남동구') return p.regionGu === '남동구' || addr.includes('남동구') || addr.includes('서창') || addr.includes('구월');
      if (region === '연수구') return (p.regionGu === '연수구' || addr.includes('연수구')) && p.regionDong !== '송도동' && !title.includes('송도');
      if (region === '부평구') return p.regionGu === '부평구' || addr.includes('부평');
      if (region === '미추홀구') return p.regionGu === '미추홀구' || addr.includes('미추홀');
      if (region === '서구') return p.regionGu === '서구' || addr.includes('서구') || addr.includes('청라');
      if (region === '그외') return !(p.regionCity === '인천시' || p.regionCity === '인천');
      return true;
    }
  };

  // 주택관 / 상가관 소속 판별. housing.html · commercial.html 의 정의를 그대로 옮겼습니다.
  // 둘 다 아닌 매물이 있으므로 "주택이 아니면 상가"로 뒤집어 쓰면 안 됩니다.
  function isHousing(p) {
    var type = p.type || '', title = p.title || '';
    if (type === '오피스텔') return true;
    if (type.includes('아파트') || type.includes('빌라') || type.includes('다세대') ||
        type.includes('단독') || type.includes('다가구') || type.includes('주택')) {
      if (p.id === 'P-ES-39') return false; // 상업용 대형 단독 통건물 제외
      return true;
    }
    if (type === '분양권' && (title.includes('아파트') || title.includes('오피스텔') ||
        title.includes('풍무동') || title.includes('1504동'))) return true;
    return false;
  }
  function isCommercial(p) {
    var type = p.type || '', title = p.title || '';
    if (type === '오피스텔') return false;
    if (title.includes('오피스텔')) return false;
    if (type === '상가' || type === '사무실' || type === '공장' || type === '창고' ||
        type === '지식산업센터' || type === '근생' || type === '상가/사무실' ||
        type === '토지/건물' || type === '사옥·통건물' || type.includes('통건물')) return true;
    if (p.id === 'P-ES-39' || (p.id && p.id.startsWith('P-YSJ-') && type !== '오피스텔' && type !== '빌라/다세대')) return true;
    if (title.includes('상가') || title.includes('사무실') || title.includes('근생') ||
        title.includes('타워') || title.includes('센터')) return true;
    return false;
  }

  global.ShareMatch = { housing: housing, commercial: commercial, isHousing: isHousing, isCommercial: isCommercial };
})(window);
