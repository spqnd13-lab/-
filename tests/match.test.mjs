import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// match.js를 불러온다 (전역 스크립트)
const window = {};
new Function('window', readFileSync(new URL('../shareal/js/match.js', import.meta.url), 'utf8'))(window);
const {ShareMatch} = window;
const props = JSON.parse(readFileSync(new URL('../shareal/data/properties.json', import.meta.url), 'utf8'));

// ── 아래는 housing.html / commercial.html 에 있던 "원래" 판별식을 그대로 옮긴 것.
// match.js가 이것과 한 건도 다르지 않아야 한다.
function origHousingType(p, t) {
  if (t === 'ALL') return true;
  if (t === '오피스텔' && p.type !== '오피스텔' && !p.title.includes('오피스텔')) return false;
  if (t === '빌라/다세대' && !p.type.includes('빌라') && !p.type.includes('다세대')) return false;
  if (t === '아파트' && !p.type.includes('아파트')) return false;
  if (t === '단독/다가구' && !p.type.includes('단독') && !p.type.includes('다가구')) return false;
  return true;
}
function origHousingRegion(p, region) {
  if (region === 'ALL') return true;
  if (region === '송도동') return p.regionDong === '송도동' || (p.address && p.address.includes('송도')) || (p.title && p.title.includes('송도'));
  if (region === '연수구') {
    const isSongdo = p.regionDong === '송도동' || (p.address && p.address.includes('송도')) || (p.title && p.title.includes('송도'));
    return (p.regionGu === '연수구' || (p.address && p.address.includes('연수구'))) && !isSongdo;
  }
  if (region === '부평구') return p.regionGu === '부평구' || (p.address && p.address.includes('부평'));
  if (region === '미추홀구') return p.regionGu === '미추홀구' || (p.address && (p.address.includes('미추홀') || p.address.includes('주안') || p.address.includes('도화') || p.address.includes('숭의') || p.address.includes('용현') || p.address.includes('학익')));
  if (region === '서구') return p.regionGu === '서구' || (p.address && (p.address.includes('서구') || p.address.includes('청라') || p.address.includes('검단')));
  if (region === '남동구') return p.regionGu === '남동구' || (p.address && (p.address.includes('남동구') || p.address.includes('구월') || p.address.includes('간석') || p.address.includes('만수') || p.address.includes('논현')));
  if (region === '계양구') return p.regionGu === '계양구' || (p.address && (p.address.includes('계양') || p.address.includes('계산') || p.address.includes('작전')));
  if (region === '부천/기타') return p.regionCity === '부천시' || p.regionCity === '그외' || p.regionCity === '서울시' || (p.address && (p.address.includes('부천') || p.address.includes('서울') || p.address.includes('김포') || p.address.includes('시흥')));
  return true;
}
function origCommercialType(p, t) {
  if (t === 'ALL') return true;
  if (t === '상가' && !p.type.includes('상가') && !p.title.includes('상가')) return false;
  if (t === '사무실' && !p.type.includes('사무실') && !p.title.includes('사무실')) return false;
  if (t === '공장/창고' && !p.type.includes('공장') && !p.type.includes('창고') && !p.type.includes('지식산업센터')) return false;
  if (t === '통건물' && p.id !== 'P-ES-39' && !p.title.includes('통건물') && p.type !== '사옥·통건물') return false;
  return true;
}
function origCommercialRegion(p, region) {
  if (region === 'ALL') return true;
  if (region === '송도동' && p.regionDong !== '송도동' && !(p.title && p.title.includes('송도')) && !(p.address && p.address.includes('송도'))) return false;
  if (region === '남동구' && p.regionGu !== '남동구' && !(p.address && (p.address.includes('남동구') || p.address.includes('서창') || p.address.includes('구월')))) return false;
  if (region === '연수구' && ((p.regionGu !== '연수구' && !(p.address && p.address.includes('연수구'))) || p.regionDong === '송도동' || (p.title && p.title.includes('송도')))) return false;
  if (region === '부평구' && p.regionGu !== '부평구' && !(p.address && p.address.includes('부평'))) return false;
  if (region === '미추홀구' && p.regionGu !== '미추홀구' && !(p.address && p.address.includes('미추홀'))) return false;
  if (region === '서구' && p.regionGu !== '서구' && !(p.address && (p.address.includes('서구') || p.address.includes('청라')))) return false;
  if (region === '그외' && (p.regionCity === '인천시' || p.regionCity === '인천')) return false;
  return true;
}

const HOUSING_TYPES = ['ALL', '오피스텔', '빌라/다세대', '아파트', '단독/다가구'];
const COMMERCIAL_TYPES = ['ALL', '상가', '사무실', '공장/창고', '통건물'];
const HOUSING_REGIONS = ['ALL', '송도동', '연수구', '부평구', '미추홀구', '서구', '남동구', '계양구', '부천/기타'];
const COMMERCIAL_REGIONS = ['ALL', '송도동', '남동구', '연수구', '부평구', '미추홀구', '서구', '그외'];

function compare(name, mine, orig, values) {
  test(`${name}: 매물 ${props.length}건 × 값 ${values.length}개가 원래 규칙과 같다`, () => {
    let checked = 0;
    for (const v of values) for (const p of props) {
      assert.equal(!!mine(p, v), !!orig(p, v), `${name} "${v}" 에서 ${p.id} (${p.type} / ${p.address}) 결과가 다름`);
      checked++;
    }
    assert.ok(checked > 1000, '검사량이 너무 적음');
  });
}
compare('주택 종류', ShareMatch.housing.type, origHousingType, HOUSING_TYPES);
compare('주택 지역', ShareMatch.housing.region, origHousingRegion, HOUSING_REGIONS);
compare('상가 종류', ShareMatch.commercial.type, origCommercialType, COMMERCIAL_TYPES);
compare('상가 지역', ShareMatch.commercial.region, origCommercialRegion, COMMERCIAL_REGIONS);

// 주택관/상가관 판별도 원래 정의와 같아야 한다.
function origIsHousing(p) {
  const type = p.type || '', title = p.title || '';
  if (type === '오피스텔') return true;
  if (type.includes('아파트') || type.includes('빌라') || type.includes('다세대') || type.includes('단독') || type.includes('다가구') || type.includes('주택')) {
    if (p.id === 'P-ES-39') return false;
    return true;
  }
  if (type === '분양권' && (title.includes('아파트') || title.includes('오피스텔') || title.includes('풍무동') || title.includes('1504동'))) return true;
  return false;
}
function origIsCommercial(p) {
  const type = p.type || '', title = p.title || '';
  if (type === '오피스텔') return false;
  if (title.includes('오피스텔')) return false;
  if (type === '상가' || type === '사무실' || type === '공장' || type === '창고' || type === '지식산업센터' || type === '근생' || type === '상가/사무실' || type === '토지/건물' || type === '사옥·통건물' || type.includes('통건물')) return true;
  if (p.id === 'P-ES-39' || (p.id && p.id.startsWith('P-YSJ-') && type !== '오피스텔' && type !== '빌라/다세대')) return true;
  if (title.includes('상가') || title.includes('사무실') || title.includes('근생') || title.includes('타워') || title.includes('센터')) return true;
  return false;
}
test('주택관·상가관 판별이 원래 정의와 같다', () => {
  for (const p of props) {
    assert.equal(ShareMatch.isHousing(p), origIsHousing(p), `isHousing ${p.id}`);
    assert.equal(ShareMatch.isCommercial(p), origIsCommercial(p), `isCommercial ${p.id}`);
  }
});
test('주택도 상가도 아닌 매물이 실제로 있다 (뒤집어 쓰면 안 되는 이유)', () => {
  const neither = props.filter(p => !ShareMatch.isHousing(p) && !ShareMatch.isCommercial(p));
  assert.ok(neither.length > 0, '없으면 이 주의사항은 불필요');
  console.log('      어느 쪽도 아닌 매물:', neither.length, '건 —', neither.slice(0,3).map(p => `${p.id}(${p.type})`).join(', '));
});
