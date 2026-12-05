"""'청라의 정점' 30초 필름형 — 유료광고(방문 예약)판 · DM판 타임라인 → $OUT/film30_ad.json, film30_dm.json (+ .srt)
대표 확정(2026-12-05, plan/2026-12-05-reference-reels-visual-style.md §11):
  B안 풀블리드 · 공식 이미지 + 느린 push-in/팬 · 레퍼런스 3번 톤(블루아워, 낮은 채도, 진한 검정) ·
  명조 헤드라인 + 금색 명조 숫자 + 자간 넓은 영문 라벨 · 2.5~3.6초 하드컷 · 자막 0.4초 페이드(이동 없음) ·
  글자가 건물 뒤로 지나가는 깊이 1컷 · 엔드카드 3.5초 이상.
연락처는 공개 저장소에 두지 않음: 비공개 homebiz-ops/studio/arkone/contact.json 을 읽어 결과 JSON(저장소 밖)에만 씀.
먼저: python3 tools/vo.py project/vo_film30.json $OUT/../vo_film30 (여자 목소리 SunHi, 서술형 — 화면 글자를 그대로 읽지 않음)"""
import json, subprocess, os
A = '/home/user/arkone-assets'
VO = os.environ.get('VO_DIR', f'{A}/out/vo_film30_misa'); OUT = os.environ.get('OUT', f'{A}/out/film30')
CT = json.load(open(os.environ.get('CONTACT', '/home/user/homebiz-ops/studio/arkone/contact.json')))
LINE = {l['id']: l['text'] for l in json.load(open(os.path.join(os.path.dirname(__file__), '../project/vo_film30.json')))['lines']}  # 자막 = 실제 나레이션
dur = lambda i: float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{VO}/{i}.wav']))
P = 'raw/img/pages/'; X = 96  # 왼쪽 여백(안전영역)
LH = {'label': 1.32, 'shead': 1.32, 'snum': 1.2, 'sub': 1.32, 'note': 1.32}

def C(t0, t1, text, y, kind, **st):
    return {"t0": round(t0, 2), "t1": round(t1, 2), "text": text, "y": round(y), "style": {"kind": kind, **st}}

def block(a, b, items, bottom=1330, x=X):
    """items: (kind, text, size, 뒤 간격) 를 아래쪽 bottom 에 맞춰 왼쪽 정렬로 쌓음. 등장은 0.12초씩 차례로."""
    hs = [(t.count('\n') + 1) * s * LH[k] + g for k, t, s, g in items]; y = bottom - sum(hs); out = []
    for i, ((k, t, s, g), h) in enumerate(zip(items, hs)):
        out.append(C(a + .05 + i * .12, b, t, y, k, size=s, align='left', x=x)); y += h
    return out

# (vo, 배경, 라벨, 헤드라인, 금색 숫자 또는 None, 설명, 고지)
POINTS = [
  ('k04', dict(type='image', src=P + 'main/premium_img_left_01.v100.jpg', cam=[[0, {"cx": .3, "cy": .5, "zoom": 1.0}], [1, {"cx": .36, "cy": .5, "zoom": 1.0}]]),
   '01  ·  EDUCATION', '단지 앞\n안전한 통학길', None, '초교 신설(예정) · 중교 신설(계획)\n경연초·중 · 청라달튼외국인학교', '예정·계획 사항은 변경될 수 있습니다'),
  ('k02', dict(type='image', src=P + 'main/hero_bg.v100.jpg', fg_mask=True, tod=[[0, .5], [1, .55]], lights=[[0, .2], [1, .3]],
               cam=[[0, {"cx": .5, "cy": .8, "zoom": 1.5}], [1, {"cx": .5, "cy": .8, "zoom": 1.44}]]),
   '02  ·  BRAND TOWN', '청라국제업무단지\n대표 브랜드타운', None, '총 6개동 · 1,855가구 · 오피스텔 987실', 'CG 연출 · 실제와 다를 수 있습니다'),
  ('k01', dict(type='image', src=P + 'location/location_map_img.v100.jpg', exposure=[[0, .8], [1, .8]],
               cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .5, "zoom": 1.05}]]),
   '03  ·  CONNECTED', '서울과 하나되는\n교통 네트워크', None, '국제업무단지역(예정) · 청라국제도시역\n경인고속국도 지하화(예정)', '예정 사업은 변경될 수 있습니다'),
  ('k05', dict(type='image', src=P + 'main/premium_img_left_02.v100.jpg', cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .48, "zoom": 1.05}]]),
   '04  ·  LIFESTYLE', '스타필드 청라 · 돔구장', '2028', '개장 예정 · 서울아산청라병원 2029 예정\n코스트코 · 하나드림타운', '예정 시설은 변경될 수 있습니다'),
  ('k03', dict(type='pano', src='work/eq/s007.jpg', cam=[[0, {"yaw": 26, "pitch": -12, "fov": 84}], [1, {"yaw": 30, "pitch": -12, "fov": 80}]]),
   '05  ·  VIEW', '오션 · 시티 · 골프장\n조망 특화', None, 'LDK 3면 개방 또는 거실 2면 개방(일부 호실)', '예상 조망 · 호실별로 다릅니다'),
  ('k06', dict(type='image', src=P + 'main/premium_visual_img_03.v100.jpg', cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .53, "cy": .5, "zoom": 1.05}]]),
   '06  ·  OFFICETEL', '희소한 중대형\n멀티 발코니', '105 · 121 · 136㎡', '오피스텔 전용면적', '공식 인테리어 이미지 · 연출 사진'),
]
LIST = ['단지 앞 초교 신설(예정)', '업무단지 대표 브랜드타운', '7호선 청라연장(예정)', '스타필드 · 병원 생활권(예정)', '오션 · 시티 · 골프장 조망', '중대형 멀티 발코니']  # 대본 순서(12-05 ElevenLabs판)

def build(variant):
    shots, caps, vo, ticks, srt = [], [], [], [], []
    HOOK = max(3.0, round(.4 + dur('k00') + .35, 2))
    shots.append(dict(id='hook', type='video', src='raw/vid/hero_video_m_2.mp4', ss=0, speed=1.0, start=0, end=HOOK,
                      cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .49, "zoom": 1.03}]]))
    caps += [C(.1, HOOK, 'THE  PEAK  OF  CHEONGNA', 300, 'label', size=30), C(.2, HOOK, '청라의 정점', 350, 'shead', size=124),
             C(1.0, HOOK, '완성된 라이프', 520, 'snum', size=84, color=[20, 37, 64]), C(.1, HOOK, 'CG 연출 · 실제와 다를 수 있습니다', 1372, 'note', size=28, align='left', x=X)]
    vo.append({"id": "k00", "at": .4}); srt.append((.4, .4 + dur('k00'), LINE['k00']))
    t = HOOK
    for i, (vid, sh, lab, head, num, sub, note) in enumerate(POINTS):
        d = max(2.5, dur(vid) + .6); a, b = t, t + d
        shots.append(dict(id=f'p{i + 1}', start=round(a, 2), end=round(b, 2), **sh)); ticks.append(round(a, 2))
        if vid == 'k02':  # 깊이 컷: 하늘 쪽에 글, 큰 영문이 타워 뒤로
            caps.insert(0, {**C(a + .1, b, 'ARK — ONE', 1090, 'shead', size=170), 'behind': True})
            caps += block(a, b, [('label', lab, 30, 18), ('shead', head, 96, 22), ('sub', sub, 38, 0)], bottom=700)
        else:
            items = [('label', lab, 30, 18), ('shead', head, 96 if '\n' in head else 88, 14)]
            if num: items.append(('snum', num, 120 if len(num) < 6 else 96, 10))
            caps += block(a, b, items + [('sub', sub, 38, 0)])
        caps.append(C(a + .05, b, note, 1372, 'note', size=28, align='left', x=X))
        vo.append({"id": vid, "at": round(a + .15, 2)}); srt.append((a + .15, a + .15 + dur(vid), LINE[vid]))
        t = b
    S0, S1 = t, t + 4.0  # 한눈에
    shots.append(dict(id='sum', type='image', src=P + 'main/hero_bg.v100.jpg', start=round(S0, 2), end=round(S1, 2), tod=[[0, .6], [1, .65]], lights=[[0, .4], [1, .5]],
                      cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .52, "zoom": 1.06}]])); ticks.append(round(S0, 2))
    caps += [C(S0 + .05, S1, 'ALL  IN  ONE', 260, 'label', size=30, align='left', x=X), C(S0 + .15, S1, '이 모든 걸, 한 번에', 300, 'shead', size=92, align='left', x=X)]
    for j, line in enumerate(LIST):
        caps += [C(S0 + .4 + j * .22, S1, f'0{j + 1}', 462 + j * 84, 'snum', size=52, align='left', x=X),
                 C(S0 + .4 + j * .22, S1, line, 470 + j * 84, 'sub', size=44, align='left', x=X + 96)]
    caps.append(C(S0 + .05, S1, '예정·계획 사항은 변경될 수 있습니다', 1372, 'note', size=28, align='left', x=X))
    vo.append({"id": "k07", "at": round(S0 + .2, 2)}); srt.append((S0 + .2, S0 + .2 + dur('k07'), LINE['k07']))
    # 엔드카드 (정지에 가깝게 3.5초 이상)
    cta = 'k09' if variant == 'ad' else 'k08'
    E0 = S1; E1 = E0 + max(4.0, .3 + dur(cta) + 1.0)
    shots.append(dict(id='end', type='video', src='raw/vid/hero_video_m_2.mp4', ss=4, speed=.6, start=round(E0, 2), end=round(E1, 2),
                      cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.02}], [1, {"cx": .5, "cy": .5, "zoom": 1.0}]], exposure=[[0, .8], [1, .7]])); ticks.append(round(E0, 2))
    ph = CT['phone']; who = f"{CT['brand']}  ·  {CT['office']}"
    caps += [C(E0 + .05, E1, 'A  CHEONGNA  ARK-ONE  PRUGIO', 640, 'label', size=28), C(E0 + .15, E1, '청라 아크원 푸르지오', 690, 'shead', size=92),
             C(E0 + .3, E1, '오피스텔 · 전용 105 / 121 / 136㎡', 830, 'sub', size=36)]
    if variant == 'ad':
        caps += [C(E0 + .5, E1, 'VISIT  RESERVATION  ·  방문 예약 상담', 960, 'label', size=28), C(E0 + .6, E1, ph, 1000, 'snum', size=104),
                 C(E0 + .8, E1, who, 1150, 'sub', size=36), C(E0 + 1.0, E1, '아래 [문의하기]로 방문 예약을 남겨 주세요', 1220, 'sub', size=34)]
    else:
        caps += [C(E0 + .5, E1, "댓글에 '아크원'", 950, 'cta', size=56), C(E0 + .7, E1, '타입별 평면 자료를 DM으로 보내드려요', 1060, 'sub', size=34),
                 C(E0 + .9, E1, f'상담전화  {ph}', 1135, 'snum', size=56), C(E0 + 1.0, E1, who, 1225, 'sub', size=34)]
    caps += [C(E0 + .05, E1, f"{CT['office_full']} · 등록번호 {CT['reg']}", 1330, 'note', size=26),
             C(E0 + .05, E1, 'CG 연출 · 예정 사항은 변경될 수 있습니다 · 자료: 청라 아크원 푸르지오 공식 홈페이지', 1370, 'note', size=24)]
    vo.append({"id": cta, "at": round(E0 + .3, 2)}); srt.append((E0 + .3, E0 + .3 + dur(cta), LINE[cta]))
    T = round(E1, 2)
    scrims = [{"t0": 0, "t1": HOOK, "y0": 0, "y1": 760, "a": .45, "edge": "top"},
              {"t0": HOOK, "t1": S0, "y0": 700, "y1": 1920, "a": .8, "edge": "bottom"},
              {"t0": S0, "t1": S1, "y0": 0, "y1": 1100, "a": .55, "edge": "top"},
              {"t0": E0, "t1": T, "y0": 0, "y1": 1920, "a": .5}]
    p2 = next(x for x in shots if x.get('fg_mask')); scrims.append({"t0": p2['start'], "t1": p2['end'], "y0": 0, "y1": 800, "a": .6, "edge": "top"})
    tl = dict(name=f'film30_{variant}', fps=30, W=1080, H=1920, root='$ARKONE_ASSETS', duration=T, float=0, leaks=0, cap_in=.4, cap_rise=0, sub_y=1180,
              grade={"contrast": 1.1, "warm": .02, "teal": .55, "sat": .82, "crush": .05, "bloom": .05, "vignette": .3, "grain": .006, "halation": 0},
              shots=shots, captions=caps, scrims=scrims,
              audio={"vo": vo, "duck": .44, "music": {"style": "pulse", "bpm": 90, "hits": [0.0, round(S0, 2)], "ticks": ticks[:-2] + [ticks[-1]],
                                                        "whoosh": [], "riser": [[round(S0 - 1.2, 2), round(S0, 2)]]}})
    os.makedirs(OUT, exist_ok=True); fn = f'{OUT}/film30_{variant}'
    json.dump(tl, open(fn + '.json', 'w'), ensure_ascii=False, indent=1)
    ts = lambda x: f'{int(x // 3600):02}:{int(x % 3600 // 60):02}:{int(x % 60):02},{int(round(x % 1 * 1000)) % 1000:03}'
    open(fn + '.srt', 'w').write(''.join(f'{k + 1}\n{ts(a)} --> {ts(b)}\n{x}\n\n' for k, (a, b, x) in enumerate(srt)))
    print(variant, 'duration', T, [(s['id'], s['start']) for s in shots])

for v in ('ad', 'dm'): build(v)
