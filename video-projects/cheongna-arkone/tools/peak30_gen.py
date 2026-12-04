"""'청라의 정점' 30초 숏폼 타임라인 → project/peak30.json, peak30.srt
훅(청라의 정점·완성된 라이프) → 공식 프리미엄 6가지(한 화면 하나씩) → 6가지 한눈에 → 댓글 CTA.
원칙(현아 2026-12-04 품질 개선안): 세로 원본만 · 원본 1배 넘게 확대 안 함(훅 영상만 1.13배) · 컷 2.5~4초 · 하드컷 ·
글자 88/44/30 · 안전영역 위 220·아래 520 · 가벼운 색보정 · 분양가상한제(아파트 전용) 문구 없음.
나레이션 길이에 맞춰 컷 시간을 정함: python3 tools/vo.py project/vo_peak30.json $OUT/vo_peak30 를 먼저 돌릴 것."""
import json, subprocess, os
VO = os.environ.get('VO_DIR', '/home/user/arkone-assets/out/vo_peak30')
dur = lambda i: float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{VO}/{i}.wav']))
P = 'raw/img/pages/'

def C(t0, t1, text, y, kind, **st):
    return {"t0": round(t0, 2), "t1": round(t1, 2), "text": text, "y": y, "style": {"kind": kind, **st}}

# (vo id, 배경 shot, kicker, 제목, 설명, 고지)
POINTS = [
  ('k01', dict(type='image', src=P + 'location/location_map_img.v100.jpg', cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .5, "zoom": 1.05}]]),
   '01   교통', '서울과 하나되는\n교통 네트워크', '국제업무단지역 (예정)\n청라국제도시역\n경인고속국도 지하화 (예정)', '(예정) 사업은 변경될 수 있습니다'),
  ('k02', dict(type='image', src=P + 'main/hero_bg.v100.jpg', cam=[[0, {"cx": .5, "cy": .86, "zoom": 1.62}], [1, {"cx": .5, "cy": .85, "zoom": 1.55}]]),
   '02   브랜드타운', '청라국제업무단지\n대표 브랜드타운', '지하 5층 ~ 지상 49층\n총 6개동 · 1,855가구', 'CG 연출 · 실제와 다를 수 있습니다'),
  ('k03', dict(type='pano', src='work/eq/s007.jpg', cam=[[0, {"yaw": 26, "pitch": -12, "fov": 84}], [1, {"yaw": 30, "pitch": -12, "fov": 80}]]),
   '03   조망', '오션 · 시티 · 골프장\n조망 특화', 'LDK 3면 개방 또는\n거실 2면 개방 (일부 호실)', '예상 조망 · 호실별로 다릅니다'),
  ('k04', dict(type='image', src=P + 'main/premium_img_left_01.v100.jpg', cam=[[0, {"cx": .3, "cy": .5, "zoom": 1.0}], [1, {"cx": .36, "cy": .5, "zoom": 1.0}]]),
   '04   교육', '단지 앞\n안전한 통학길', '초교 신설 (예정) · 중교 신설 (계획)'.replace(' · ', '\n') + '\n경연초·중 · 청라달튼외국인학교', '(예정)·(계획)은 변경될 수 있습니다'),
  ('k05', dict(type='image', src=P + 'main/premium_img_left_02.v100.jpg', cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .48, "zoom": 1.05}]]),
   '05   생활', '완벽해지는\n생활특권', '스타필드 · 돔구장 (28년 예정)\n서울아산청라병원 (29년 예정)\n코스트코 · 하나드림타운', '(예정) 시설은 변경될 수 있습니다'),
  ('k06', dict(type='image', src=P + 'main/premium_visual_img_03.v100.jpg', cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .53, "cy": .5, "zoom": 1.05}]]),
   '06   오피스텔', '희소한 중대형\n멀티 발코니 오피스텔', '전용 105 · 121 · 136㎡', '공식 인테리어 이미지 · 연출 사진'),
]
LIST = ['서울과 하나되는 교통망', '업무단지 대표 브랜드타운', '오션·시티·골프장 조망', '단지 앞 안전한 통학길', '스타필드·병원 생활권', '중대형 멀티 발코니']

shots, caps, vo, ticks, srt = [], [], [], [], []
HOOK = 3.0
shots.append(dict(id='hook', type='video', src='raw/vid/hero_video_m_2.mp4', ss=0, speed=1.0, start=0, end=HOOK,
                  cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .49, "zoom": 1.03}]]))
caps += [C(.1, HOOK, '청라의 정점', 300, 'big', size=110), C(.9, HOOK, '[완성된 라이프]', 450, 'big', size=96),
         C(.1, HOOK, 'CG 연출 · 실제와 다를 수 있습니다', 1340, 'note', size=30)]
vo.append({"id": "k00", "at": .5}); srt.append((.5, .5 + dur('k00'), '청라의 정점, 완성된 라이프'))
t = HOOK
for i, (vid, sh, kick, title, sub, note) in enumerate(POINTS):
    d = max(2.5, dur(vid) + .6); a, b = t, t + d
    shots.append(dict(id=f'p{i + 1}', start=round(a, 2), end=round(b, 2), **sh)); ticks.append(round(a, 2))
    nsub = sub.count('\n') + 1
    caps += [C(a + .05, b, kick, 700, 'kicker', size=34), C(a + .1, b, title, 760, 'title', size=88, rule=True),
             C(a + .3, b, sub, 1010, 'sub', size=44), C(a + .05, b, note, 1340, 'note', size=30)]
    vo.append({"id": vid, "at": round(a + .15, 2)}); srt.append((a + .15, a + .15 + dur(vid), title.replace('\n', ' ')))
    t = b
# 한눈에: 여섯 줄이 0.22초 간격으로 쌓임
S0, S1 = t, t + 4.0
shots.append(dict(id='sum', type='image', src=P + 'main/hero_bg.v100.jpg', start=round(S0, 2), end=round(S1, 2),
                  cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .52, "zoom": 1.06}]])); ticks.append(round(S0, 2))
caps += [C(S0 + .05, S1, 'CHEONGNA  ARKONE  PRUGIO', 250, 'kicker', size=30), C(S0 + .1, S1, '이 모든 걸, [한 번에]', 300, 'title', size=88, rule=True)]
for j, line in enumerate(LIST):
    caps.append(C(S0 + .35 + j * .22, S1, f'[0{j + 1}]   {line}', 470 + j * 76, 'sub', size=48, align='left', x=190))
caps.append(C(S0 + .05, S1, '예정·계획 사항은 변경될 수 있습니다', 1340, 'note', size=30))
vo.append({"id": "k07", "at": round(S0 + .2, 2)}); srt.append((S0 + .2, S0 + .2 + dur('k07'), '이 모든 걸, 한 번에'))
# CTA
E0 = S1; E1 = E0 + .3 + dur('k08') + .9
shots.append(dict(id='end', type='video', src='raw/vid/hero_video_m_2.mp4', ss=4, speed=.8, start=round(E0, 2), end=round(E1, 2),
                  cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.03}], [1, {"cx": .5, "cy": .5, "zoom": 1.0}]],
                  exposure=[[0, 1], [1, .85]])); ticks.append(round(E0, 2))
caps += [C(E0 + .05, E1, 'CHEONGNA  ARKONE  PRUGIO', 880, 'kicker', size=30), C(E0 + .1, E1, '청라 아크원 푸르지오', 930, 'title', size=88),
         C(E0 + .3, E1, '오피스텔 · 전용 105 / 121 / 136㎡', 1060, 'sub', size=40),
         C(E0 + .6, E1, "댓글에 '아크원'", 1150, 'cta', size=56),
         C(E0 + .9, E1, '타입별 평면 자료를 DM으로 보내드려요', 1262, 'sub', size=36),
         C(E0 + .05, E1, '자료: 청라 아크원 푸르지오 공식 홈페이지 · CG 연출', 1340, 'note', size=30)]
vo.append({"id": "k08", "at": round(E0 + .3, 2)}); srt.append((E0 + .3, E0 + .3 + dur('k08'), "타입별 평면 자료는, 댓글에 '아크원' 남겨 주시면 DM으로 보내드립니다"))
T = round(E1, 2)
scrims = [{"t0": 0, "t1": T, "y0": 0, "y1": 620, "a": .45, "edge": "top"},
          {"t0": 0, "t1": HOOK, "y0": 0, "y1": 760, "a": .4, "edge": "top"},
          {"t0": HOOK, "t1": S0, "y0": 560, "y1": 1920, "a": .72, "edge": "bottom"},
          {"t0": HOOK, "t1": S0, "y0": 560, "y1": 1400, "a": .55},
          {"t0": S0, "t1": S1, "y0": 0, "y1": 1400, "a": .5},
          {"t0": E0, "t1": T, "y0": 760, "y1": 1920, "a": .7, "edge": "bottom"}]
tl = dict(name='peak30', fps=30, W=1080, H=1920, root='$ARKONE_ASSETS', duration=T, float=0, leaks=0, cap_in=.2, sub_y=1180,
          grade={"contrast": 1.05, "warm": .03, "teal": .3, "bloom": .12, "vignette": .2, "grain": .008, "halation": .1},
          shots=shots, captions=caps, scrims=scrims,
          audio={"vo": vo, "duck": .44, "music": {"style": "pulse", "bpm": 96, "hits": [0.0, round(S0, 2)], "ticks": ticks[:-2] + [ticks[-1]],
                                                    "whoosh": [], "riser": [[round(S0 - 1.2, 2), round(S0, 2)]]}})
json.dump(tl, open('project/peak30.json', 'w'), ensure_ascii=False, indent=1)
ts = lambda x: f'{int(x // 3600):02}:{int(x % 3600 // 60):02}:{int(x % 60):02},{int(round(x % 1 * 1000)) % 1000:03}'
open('project/peak30.srt', 'w').write(''.join(f'{k + 1}\n{ts(a)} --> {ts(b)}\n{x}\n\n' for k, (a, b, x) in enumerate(srt)))
print('duration', T, 'cuts', [(s['id'], s['start'], round(s['end'] - s['start'], 2)) for s in shots])
