import json, copy
m = json.load(open('project/master_v2.json')); S = {s['id']: s for s in m['shots']}
def shot(sid, a, b, **kw):
    s = copy.deepcopy(S[sid]); s.update(start=a, end=b, **kw); return s
plan_cam = lambda: [[0, {"cx": .5, "cy": .66, "zoom": .34, "clamp": 0, "pad": 1}], [1, {"cx": .5, "cy": .645, "zoom": .37, "clamp": 0, "pad": 1}]]
shots = [
  shot('dusk', 0, 3.6, id='hook', cam=[[0, {"cx": .55, "cy": .62, "zoom": 1.8}], [1, {"cx": .54, "cy": .5, "zoom": 1.45}]],
       tod=[[0, .6], [1, .75]], lights=[[0, 0], [1, .3]], rays=[[0, {"x": .8, "y": .32, "a": .5}], [1, {"x": .8, "y": .32, "a": .3}]]),
  shot('living', 3.4, 8.6, cam=[[0, {"cx": .5, "cy": .5, "zoom": 1.0}], [1, {"cx": .5, "cy": .48, "zoom": 1.3}]]),
  shot('p3_105ob', 8.4, 12.0, cam=plan_cam(), grade=False, exposure=[[0, 1.06], [1, 1.06]]),
  shot('p3_136ob', 11.8, 15.2, cam=plan_cam(), grade=False, exposure=[[0, 1.06], [1, 1.06]]),
  shot('cafe', 15.0, 17.6), shot('study', 17.4, 19.8),
  shot('view_sea', 19.6, 23.6, cam=[[0, {"yaw": 24, "pitch": -15, "fov": 96}], [1, {"yaw": 33, "pitch": -14, "fov": 74}]]),
  shot('end', 23.4, 30.0, exposure=[[0, 1], [.25, .6], [1, .55]]),
]
def C(t0, t1, text, y, kind, rule=False, **st):
    c = {"t0": t0, "t1": t1, "text": text, "y": y, "style": {"kind": kind, **st}}
    if rule: c["rule"] = True
    return c
caps = [
  C(.15, 3.4, "청라에\n최고 49층", 740, "big", size=124, rule=True),
  C(3.6, 6.6, "이 집,\n아파트 아닙니다", 740, "big", size=104, rule=True),
  C(6.8, 8.4, "오피스텔입니다", 760, "big", size=116, rule=True),
  C(8.6, 15.0, "FLOOR  PLAN", 170, "kicker", align="left"),
  C(8.6, 11.8, "전용 105㎡", 300, "title", rule=True, align="left"),
  C(8.8, 11.8, "약 32평 · 기본형", 400, "sub", align="left"),
  C(12.0, 15.0, "전용 136㎡", 300, "title", rule=True, align="left"),
  C(12.2, 15.0, "약 41평 · 기본형", 400, "sub", align="left"),
  C(15.2, 19.6, "MULTI  BALCONY", 170, "kicker", align="left"),
  C(15.2, 17.4, "홈카페", 300, "title", rule=True, align="left"),
  C(17.6, 19.6, "서재", 300, "title", rule=True, align="left"),
  C(15.4, 19.6, "활용 예시 · 공식 인테리어 사진", 400, "sub", align="left"),
  C(19.8, 23.4, "OCEAN  VIEW", 170, "kicker", align="left"),
  C(19.8, 23.4, "서해 방향", 300, "title", rule=True, align="left"),
  C(20.0, 23.4, "예상 조망 · 일부 호실", 400, "sub", align="left"),
  C(23.8, 30, "CHEONGNA  ARKONE  PRUGIO", 560, "kicker"),
  C(24.0, 30, "청라 아크원 푸르지오", 610, "big", size=80),
  C(24.4, 30, "오피스텔 · 전용 105 / 121 / 136㎡", 740, "sub"),
  C(25.2, 30, "댓글에 '아크원'", 860, "cta"),
  C(25.8, 30, "타입별 평면 자료를 DM으로 보내드려요", 970, "sub", size=36),
  C(26.4, 30, "분양 상담 · 방문 예약", 1050, "sub", size=32),
  C(0, 8.4, "CG 및 연출 영상으로 실제와 다를 수 있습니다 · 자료: 청라 아크원 푸르지오 공식 홈페이지", 1468, "note", align="left"),
  C(8.4, 15.2, "공식 평면도 기본형 기준 · 치수 미검증 · 평은 전용면적 환산값", 1468, "note", align="left"),
  C(19.6, 23.4, "예상 조망 시뮬레이션 · 공식 항공VR 기준 · 호실별 조망은 다름", 1468, "note", align="left"),
]
subs = [
  {"t0": 8.8, "t1": 12.4, "text": "전용 [105㎡]부터 [136㎡]까지"},
  {"t0": 15.4, "t1": 18.4, "text": "[멀티 발코니]는\n홈카페로, 서재로"},
  {"t0": 20.2, "t1": 22.7, "text": "일부 호실은 [서해 방향] 조망까지"},
  {"t0": 23.9, "t1": 29.1, "text": "타입별 평면 자료는 댓글에 [아크원]\n남겨 주시면 DM으로 보내드립니다"},
]
json.dump(subs, open('project/hook30_subs.json', 'w'), ensure_ascii=False, indent=0)
t = {k: m[k] for k in ('fps', 'W', 'H', 'root', 'grade', 'float', 'leaks', 'sub_y')}
t.update(name='hook30', duration=30, letterbox=[[0, 0], [30, 0]], shots=shots, captions=caps, caption_files=['hook30_subs.json'],
  scrims=[{"t0": 0, "t1": 30, "y0": 0, "y1": 720, "a": .55, "edge": "top"}, {"t0": 0, "t1": 30, "y0": 1080, "y1": 1920, "a": .55, "edge": "bottom"},
          {"t0": 0, "t1": 8.4, "y0": 0, "y1": 1920, "a": .4}, {"t0": 23.4, "t1": 30, "y0": 0, "y1": 1920, "a": .35}],
  audio={"vo": [{"id": "h01", "at": .3}, {"id": "h02", "at": 3.6}, {"id": "h03", "at": 7.0}, {"id": "h04", "at": 8.8}, {"id": "h05", "at": 15.4}, {"id": "h06", "at": 20.2}, {"id": "h07", "at": 23.9}],
         "music": {"hits": [.15, 6.8, 23.4], "whoosh": [3.4, 8.4, 15.0, 19.6], "riser": [[5.2, 6.8]], "bed": False}})
json.dump(t, open('project/hook30.json', 'w'), ensure_ascii=False, indent=1)
