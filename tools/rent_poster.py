#!/usr/bin/env python3
"""현장에 붙이는 A4 임대·매매 문의 포스터 만들기 (QR 포함).

매물장(shareal/data/properties.json)에서 공개 정보만 읽어 A4 가로 포스터를 만든다.
QR을 찍으면 홈페이지의 그 매물 상세 창이 열린다.
호수·동 번호는 넣지 않고 **층까지만** 쓴다 (AGENTS.md 7.).

사용:
  python3 tools/rent_poster.py P-YSJ-60 P-YSJ-61            포스터 HTML·PDF·PNG 만들기
  python3 tools/rent_poster.py P-YSJ-60 --out /경로/폴더      그 폴더에 저장
  python3 tools/rent_poster.py P-YSJ-60 --html-only          HTML만 (브라우저 미리보기용)

필요한 것: pip install segno   (QR 만들기)
"""
import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_card as CC   # noqa: E402

import segno                # noqa: E402

ROOT = CC.ROOT
FONTS = 'file://' + os.path.join(ROOT, 'shareal', 'vendor', 'fonts') + '/'
SHOT = os.path.join(ROOT, 'tools', 'rent_poster_shot.cjs')
SITE = 'https://spqnd13-lab.github.io/-/shareal/'
PHONE = '010-9125-2285'

BIZ_TYPES = ('상가', '사무실', '상가/사무실', '지식산업센터', '근생', '근린생활시설', '사옥·통건물', '공장', '창고')


def listing_url(p):
    """QR이 가리킬 주소 — 그 매물의 상세 창이 열린다 (js/detail-enhance.js 의 ?open=)."""
    page = 'commercial.html' if str(p.get('type') or '') in BIZ_TYPES else 'housing.html'
    return f"{SITE}{page}?open={p['id']}"


def headline(p):
    return '매매문의' if str(p.get('tradeType') or '') == '매매' else '임대문의'


def subtitle(p):
    """'2층 상가 · 전용 20.7평' — 호수는 쓰지 않는다."""
    floor = str(p.get('floor') or '').split('/')[0].strip()
    use = re.sub(r'\s*\(.*?\)', '', str(p.get('type') or '')).strip()
    area = CC.area_pyeong(p)
    bits = [b for b in (floor, use) if b]
    head = ' '.join(bits)
    return f'{head} · 전용 {area}' if area and area != '-' else head


def qr_svg(url):
    """QR을 인라인 SVG로. 외부 파일을 만들지 않아 HTML 한 장만 옮기면 된다."""
    import io
    buf = io.BytesIO()
    segno.make(url, error='m').save(buf, kind='svg', xmldecl=False, svgns=True,
                                    scale=1, border=0, dark='#111827')
    svg = buf.getvalue().decode('utf-8')
    # segno는 width/height만 넣고 viewBox를 안 넣어 CSS로 키워지지 않는다. 상자에 꽉 차게 바꾼다.
    m = re.search(r'width="(\d+)"\s+height="(\d+)"', svg)
    return svg.replace(m.group(0), f'viewBox="0 0 {m.group(1)} {m.group(2)}"') if m else svg


CSS = """
@font-face{font-family:'Spoqa';font-weight:400;src:url('FONTS/SpoqaHanSansNeo-Regular.woff2') format('woff2')}
@font-face{font-family:'Spoqa';font-weight:500;src:url('FONTS/SpoqaHanSansNeo-Medium.woff2') format('woff2')}
@font-face{font-family:'Spoqa';font-weight:700;src:url('FONTS/SpoqaHanSansNeo-Bold.woff2') format('woff2')}
@page{size:A4 landscape;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#d9d9d9}
body{font-family:'Spoqa',-apple-system,'Noto Sans KR',sans-serif;letter-spacing:-.035em;
  color:#111827;-webkit-font-smoothing:antialiased}

.poster{width:297mm;height:210mm;background:#fff;position:relative;overflow:hidden;
  display:flex;flex-direction:column;page-break-after:always}
.poster:last-child{page-break-after:auto}
.bar{height:9mm;background:#1d4ed8;flex:none}
.body{flex:1;display:flex;flex-direction:column;padding:13mm 20mm 9mm}

/* 윗단: 임대문의 + QR */
.top{display:flex;align-items:flex-start;justify-content:space-between;gap:12mm}
.lead{padding-left:7mm;border-left:3.4mm solid #1d4ed8}
.lead h1{font-size:33mm;line-height:1;font-weight:700;letter-spacing:-.05em;color:#111827}
.lead p{margin-top:5.5mm;font-size:8.6mm;font-weight:700;color:#1d4ed8;letter-spacing:-.04em}

.qr{flex:none;text-align:center}
.qr .box{width:46mm;height:46mm;border:0.7mm solid #111827;border-radius:4mm;
  padding:3.4mm;display:flex;align-items:center;justify-content:center}
.qr .box svg{width:100%;height:100%;display:block;shape-rendering:crispEdges}
.qr figcaption{margin-top:3mm;font-size:4.2mm;font-weight:700;color:#374151}

/* 전화번호 */
.tel{flex:1;display:flex;align-items:center}
.tel b{font-size:30mm;line-height:1;font-weight:700;color:#1d4ed8;
  letter-spacing:-.045em;font-variant-numeric:tabular-nums}

/* 바닥 */
.foot{flex:none;text-align:center;line-height:1.45}
.foot .a{font-size:5.4mm;font-weight:700;color:#1d4ed8}
.foot .b{font-size:5.4mm;font-weight:700;color:#1d4ed8}
.foot .c{margin-top:2.2mm;font-size:3.5mm;font-weight:400;color:#6b7280;letter-spacing:-.02em}
"""


def poster_html(items):
    body = []
    for p in items:
        body.append(f"""
<section class="poster" data-id="{p['id']}">
  <div class="bar"></div>
  <div class="body">
    <div class="top">
      <div class="lead">
        <h1>{headline(p)}</h1>
        <p>{subtitle(p)}</p>
      </div>
      <figure class="qr">
        <div class="box">{qr_svg(listing_url(p))}</div>
        <figcaption>QR로 {'매매' if headline(p).startswith('매매') else '임대'} 조건 보기</figcaption>
      </figure>
    </div>
    <div class="tel"><b>{PHONE}</b></div>
    <div class="foot">
      <p class="a">송현아부동산공인중개사사무소 · 대표 유수정</p>
      <p class="b">&lt;인천 전지역 상가건물 전문 부동산&gt; 인천홈앤비즈 · 송도평당</p>
      <p class="c">인천광역시 연수구 송도과학로 80 송도AIT센터 상가 141호 · 등록번호 제28185-2024-00070호</p>
    </div>
  </div>
</section>""")
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            '<title>임대문의 포스터</title><style>'
            + CSS.replace('FONTS/', FONTS) + '</style></head><body>'
            + ''.join(body) + '</body></html>')


def main():
    ap = argparse.ArgumentParser(description='A4 임대문의 포스터 만들기')
    ap.add_argument('ids', nargs='+', help='매물번호 (예: P-YSJ-60)')
    ap.add_argument('--out', default=None, help='저장 폴더 (없으면 현재 폴더)')
    ap.add_argument('--html-only', action='store_true', help='PDF·PNG 없이 HTML만')
    a = ap.parse_args()

    rows = CC.load()
    items, missing = [], []
    for pid in a.ids:
        p = CC.find(rows, pid)
        (items.append(p) if p else missing.append(pid))
    if missing:
        print('없는 매물번호:', ', '.join(missing), file=sys.stderr)
    if not items:
        sys.exit('만들 매물이 없습니다.')

    out = os.path.abspath(a.out or '.')
    os.makedirs(out, exist_ok=True)
    html_path = os.path.join(out, 'rent_posters.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(poster_html(items))
    print(html_path)
    for p in items:
        print(f"  {p['id']:<10} {headline(p)}  {subtitle(p)}   → {listing_url(p)}")

    if a.html_only:
        return
    subprocess.run(['node', SHOT, html_path, out], check=True)


if __name__ == '__main__':
    main()
