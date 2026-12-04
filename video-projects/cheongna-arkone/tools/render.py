"""청라 아크원 필름 렌더러 — timeline.json 한 장으로 영상(무음 mp4)을 만든다.
usage: python3 render.py <timeline.json> <out.mp4> [--from S --to S] [--still t1,t2,... out_dir] [--scale 0.5]
자료 경로는 timeline.json 의 "root"(기본 $ARKONE_ASSETS 또는 /home/user/arkone-assets) 기준. 원본 이미지·영상은 저장소에 넣지 않는다.

shot type
  image : src 이미지, cam 키 [u, {cx, cy, zoom}]  (u = 장면 안 0~1, cx/cy = 원본 기준 0~1, zoom 1 = 원본에 들어가는 가장 큰 9:16 창)
  video : src 영상 + ss(시작 초)·speed, cam 은 image 와 같음
  pano  : src 등장방형 파노라마, cam 키 [u, {yaw, pitch, fov}]
  frames: src 폴더의 00001.jpg… (도면 3D 등 미리 렌더한 프레임), 9:16 그대로
장면이 겹치는 구간은 디졸브(transition "white" 면 구름 속 흰빛).
"""
import json, math, os, subprocess, sys, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from pano import view as pano_view  # noqa: E402

ss = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)
lerp = lambda a, b, e: a + (b - a) * e


def keyed(keys, u):
    """[[u, {..}], ...] → u 시점 값(smoothstep). 빠진 항목은 앞 키 값을 이어 씀."""
    full, cur = [], {}
    for k, v in keys:
        cur = {**cur, **v}; full.append((k, dict(cur)))
    if u <= full[0][0]: return full[0][1]
    for (k0, a), (k1, b) in zip(full, full[1:]):
        if u <= k1:
            e = ss((u - k0) / max(k1 - k0, 1e-6))
            return {n: lerp(a[n], b.get(n, a[n]), e) for n in a}
    return full[-1][1]


def scalar(keys, u):
    if not keys: return 0.0
    return keyed([[k, {'v': v}] for k, v in keys], u)['v']


class Src:
    def __init__(s, path, kind):
        s.kind, s.path = kind, path
        if kind == 'video':
            s.cap = cv2.VideoCapture(path); s.fps = s.cap.get(cv2.CAP_PROP_FPS); s.i = -1; s.f = None
            s.n = int(s.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        elif kind == 'frames':
            s.files = sorted(f for f in os.listdir(path) if f.endswith('.jpg'))
        else:
            s.img = cv2.imread(path)
            if s.img is None: raise FileNotFoundError(path)

    def frame(s, t):
        if s.kind == 'video':
            want = min(int(t * s.fps), s.n - 1)
            if want < s.i: s.cap.set(cv2.CAP_PROP_POS_FRAMES, want); s.i = want - 1
            while s.i < want:
                ok, f = s.cap.read()
                if not ok: break
                s.f = f; s.i += 1
            return s.f
        if s.kind == 'frames':
            return cv2.imread(os.path.join(s.path, s.files[min(int(t), len(s.files) - 1)]))
        return s.img


def cam_crop(img, c, W, H):
    h, w = img.shape[:2]
    bw = min(w, h * W / H); bh = bw * H / W
    z = max(c.get('zoom', 1), 1e-3); cw, ch = bw / z, bh / z
    x = c.get('cx', .5) * w - cw / 2; y = c.get('cy', .5) * h - ch / 2
    if c.get('clamp', 1) >= .5:
        x = min(max(x, 0), w - cw); y = min(max(y, 0), h - ch)
    s = W / cw
    M = np.float32([[s, 0, -x * s], [0, s, -y * s]])
    if abs(c.get('rot', 0)) > 1e-4:  # 드론 기울기: 화면 가운데 기준 회전 + 살짝 확대로 가장자리 숨김
        R = cv2.getRotationMatrix2D((W / 2, H / 2), c['rot'], 1.03)
        M = (np.vstack([R, [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2].astype(np.float32)
    bm = dict(borderMode=cv2.BORDER_CONSTANT, borderValue=(36, 26, 12)) if c.get('pad', 0) >= .5 else dict(borderMode=cv2.BORDER_REFLECT)  # pad: 남는 곳을 남색으로
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA, **bm), M


COL = {'gold': (120, 196, 232), 'ivory': (227, 239, 245), 'green': (120, 230, 120), 'red': (90, 90, 235)}


def marks(f, ms, u, M, txt, scale):
    """원본 좌표에 찍은 표시(경로 빛줄기·사각형·원)를 카메라와 함께 그림. u0~u1 동안 그려지며 나타남."""
    k = M[0, 0]; P = lambda x, y: (x * k + M[0, 2], y * k + M[1, 2])
    glow = np.zeros_like(f, np.float32); core = f.copy()
    for m in ms:
        e = ss((u - m.get('u0', 0)) / max(m.get('u1', 1) - m.get('u0', 0), 1e-6))
        if e <= 0: continue
        col = COL.get(m.get('color', 'gold')); th = max(2, int(m.get('w', 6) * scale))
        if m['kind'] == 'path':
            pts = np.array([P(*p) for p in m['pts']], np.float32)
            seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum() * e; out = [pts[0]]
            for a, b, d in zip(pts, pts[1:], seg):
                if L <= 0: break
                r = min(1, L / max(d, 1e-6)); out.append(a + (b - a) * r); L -= d
            q = np.array(out, np.int32).reshape(-1, 1, 2)
            cv2.polylines(glow, [q], False, col, th * 4, cv2.LINE_AA); cv2.polylines(core, [q], False, col, th, cv2.LINE_AA)
            hx, hy = out[-1]
            if e < 1: cv2.circle(glow, (int(hx), int(hy)), th * 5, (255, 255, 255), -1, cv2.LINE_AA)
        elif m['kind'] == 'rect':
            x0, y0 = P(m['x'], m['y']); x1, y1 = P(m['x'] + m['w_'], m['y'] + m['h'])
            ov = core.copy(); cv2.rectangle(ov, (int(x0), int(y0)), (int(x1), int(y1)), col, -1)
            core = cv2.addWeighted(core, 1 - .28 * e, ov, .28 * e, 0)
            cv2.rectangle(glow, (int(x0), int(y0)), (int(x1), int(y1)), col, th * 3)
            cv2.rectangle(core, (int(x0), int(y0)), (int(x1), int(y1)), col, th, cv2.LINE_AA)
        elif m['kind'] == 'ring':
            cx, cy = P(m['x'], m['y']); r = m.get('r', 40) * k * (0.6 + 0.4 * e)
            if m.get('style') == 'dash':
                for a in range(0, 360, 30): cv2.ellipse(core, (int(cx), int(cy)), (int(r), int(r)), 0, a, a + 18, col, th, cv2.LINE_AA)
            else:
                cv2.circle(core, (int(cx), int(cy)), int(r), col, th, cv2.LINE_AA); cv2.circle(glow, (int(cx), int(cy)), int(r), col, th * 4)
        if m.get('label'):
            lx, ly = P(m.get('lx', m.get('x', m['pts'][0][0] if 'pts' in m else 0)), m.get('ly', m.get('y', 0)))
            core = txt.draw(core, m['label'], {'kind': 'tag', 'scale': scale}, e, ly, cx=lx)
    g = cv2.GaussianBlur(glow, (0, 0), 9 * scale + 1)
    return np.clip(core.astype(np.float32) + g * .9, 0, 255).astype(np.uint8)


def time_of_day(f, v, W, H, light):
    """0 주경 → 0.5 노을 → 1 야경. 밝은 점(가로등·창·유리)은 아래에서 위로 차례로 켜짐(light 0~1)."""
    if v <= 0.01: return f
    x = f.astype(np.float32) / 255; lum = x.mean(-1, keepdims=True)
    sunset = np.array([.72, .88, 1.18]); night = np.array([1.05, .62, .42]) * .42
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    sky = np.clip(1 - yy * 1.6, 0, 1) * np.array([.10, .22, .45]) * min(v * 2, 1) * (1 - max(v - .5, 0) * 2)
    mul = sunset * min(v * 2, 1) + np.ones(3) * (1 - min(v * 2, 1))
    if v > .5: mul = mul * (1 - (v - .5) * 2) + night * (v - .5) * 2
    y = x * mul + sky
    if v > .5:
        on = (np.linspace(0, 1, H, dtype=np.float32)[:, None, None] > 1 - light * 1.1).astype(np.float32)
        lit = np.clip((lum - .62) / .3, 0, 1) * on * (v - .5) * 2
        y = y + lit * np.array([.35, .62, .95])
    return np.clip(y * 255, 0, 255).astype(np.uint8)


@functools.lru_cache(None)
def cloud_tex(seed=7, S=1024):
    rng = np.random.default_rng(seed); n = np.zeros((S, S), np.float32)
    for o in range(1, 8):
        g = 2 ** o; r = rng.random((g, g)).astype(np.float32)
        n += cv2.resize(r, (S, S), interpolation=cv2.INTER_CUBIC) / (1.7 ** o)
    n = (n - n.min()) / (n.max() - n.min())
    return np.clip((n - .5) / .3, 0, 1) ** 1.8 * .85


def clouds(frame, t, amt, W, H, speed=.35):
    """구름 사이를 날아 지나가는 층 4장 — 크기가 커지며 지나감."""
    if amt <= 0.01: return frame
    tex = cloud_tex(); out = frame.astype(np.float32)
    for i in range(4):
        u = (t * speed + i / 4) % 1.0
        sc = 1.2 * math.exp(2.6 * u); a = math.sin(math.pi * u) ** 1.5 * amt
        ang = i * 1.7; ox, oy = 512 + 180 * math.cos(ang), 512 + 260 * math.sin(ang)
        k = sc * W / 1024
        M = np.float32([[k, 0, W / 2 - ox * k], [0, k, H / 2 - oy * k]])
        m = cv2.warpAffine(tex, M, (W, H), borderMode=cv2.BORDER_WRAP)[..., None] * a
        col = np.array([248, 240, 238], np.float32) * (0.92 + 0.08 * m)  # BGR 흰빛에 살짝 라벤더
        out = out * (1 - m) + col * m
    return np.clip(out, 0, 255).astype(np.uint8)


@functools.lru_cache(4)
def vignette(W, H, amt):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return (1 - amt * (((xx / W - .5) ** 2 + (yy / H - .5) ** 2 * .7) * 2.2))[..., None]


@functools.lru_cache(4)
def sky_fg(path):
    """파란 하늘 위로 솟은 건물 = 1 (글자를 건물 뒤로 보낼 때). 위에서부터 하늘이 끝나는 곳 아래를 모두 앞층으로."""
    im = cv2.GaussianBlur(cv2.imread(path), (0, 0), 2).astype(np.int16); b, g, r = im[..., 0], im[..., 1], im[..., 2]
    sky = (b > r + 35) & (b > 140) & (np.abs(cv2.Laplacian(im.mean(-1).astype(np.float32), cv2.CV_32F)) < 6)
    sky = cv2.morphologyEx(sky.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    h = sky.shape[0]; first = np.where((sky == 0).any(0), (sky == 0).argmax(0), h)
    fg = (np.arange(h)[:, None] >= first[None, :]).astype(np.float32)
    return cv2.GaussianBlur(fg, (0, 0), 1.2)


@functools.lru_cache(8)
def parallax_plates(path):
    """조감도를 하늘(먼 층)과 건물·땅(가까운 층)으로 나눔. 하늘 = 위쪽에서 이어진 파란 영역, 건물 속 빈틈은 세로로 메움."""
    im = cv2.imread(path); h, w = im.shape[:2]
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    tex = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.CV_32F)), (0, 0), 4)
    skyish = ((hsv[..., 0] > 85) & (hsv[..., 0] < 130) & (hsv[..., 1] > 25) & (hsv[..., 2] > 120) & (tex < 4)).astype(np.uint8)  # 매끈한 파랑만 하늘(유리창 격자 제외)
    n, lab = cv2.connectedComponents(skyish); top = list(set(np.unique(lab[:5])) - {0})
    fg = 1 - np.isin(lab, top).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] > h * w * .002; fg = keep[lab].astype(np.uint8)
    first = np.where(fg.any(0), fg.argmax(0), h)  # 각 세로줄에서 처음 건물이 나온 곳부터 아래는 모두 앞층
    fg = (np.arange(h)[:, None] >= first[None, :]).astype(np.uint8)
    m = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 1.5)
    small = cv2.resize(im, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    hole = cv2.dilate(cv2.resize(fg, (w // 4, h // 4), interpolation=cv2.INTER_NEAREST), np.ones((9, 9), np.uint8))
    sky = cv2.resize(cv2.inpaint(small, hole * 255, 9, cv2.INPAINT_TELEA), (w, h), interpolation=cv2.INTER_CUBIC)
    sky = np.where(fg[..., None] > 0, sky, im)
    return m, sky


def rays(frame, x, y, amt, W, H):
    """해 쪽으로 퍼지는 빛줄기(볼류메트릭). 작은 해상도에서 방사형 흐림."""
    if amt <= .01: return frame
    sw, sh = W // 4, H // 4; sm = cv2.resize(frame, (sw, sh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    b = np.clip(sm.mean(-1) - .62, 0, 1) * 2.6; acc = np.zeros_like(b); cx, cy = x * sw, y * sh
    for i in range(14):
        k = 1 + i * .045; M = np.float32([[k, 0, cx * (1 - k)], [0, k, cy * (1 - k)]])
        acc += cv2.warpAffine(b, M, (sw, sh)) * (1 - i / 14)
    acc = cv2.resize(acc / 7, (W, H))[..., None] * np.array([150, 205, 255], np.float32) * amt
    return np.clip(frame + acc, 0, 255).astype(np.uint8)


def leak(frame, e, W, H, seed=0):
    """장면 바뀔 때 화면을 가로지르는 따뜻한 빛샘."""
    a = math.sin(math.pi * e) * .55
    if a <= .01: return frame
    sw, sh = W // 8, H // 8; yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    cx = (-.3 + 1.6 * e) * sw; cy = (.3 + .25 * math.sin(seed)) * sh
    g = np.exp(-(((xx - cx) / (sw * .45)) ** 2 + ((yy - cy) / (sh * .5)) ** 2))
    g = cv2.resize(g, (W, H))[..., None] * np.array([70, 150, 255], np.float32) * a
    return np.clip(frame + g, 0, 255).astype(np.uint8)


def grade(f, g, W, H, t):
    x = f.astype(np.float32) / 255
    x = np.clip((x - .5) * g.get('contrast', 1.06) + .5 + g.get('lift', 0), 0, 1)
    warm = g.get('warm', .04)
    x[..., 2] *= 1 + warm; x[..., 0] *= 1 - warm * .6  # 하이라이트 샴페인, 그림자 딥블루
    lum = x.mean(-1, keepdims=True); x = x + (np.array([.05, .02, -.03]) * (1 - lum) * g.get('teal', .5))
    small = cv2.resize(x, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    bloom = cv2.GaussianBlur(np.clip(small - .85, 0, 1), (0, 0), 4)
    x = x + cv2.resize(bloom, (W, H)) * g.get('bloom', .8)
    if g.get('halation', 0):  # 밝은 곳 둘레 붉은 번짐(필름 느낌)
        hal = cv2.GaussianBlur(np.clip(small.mean(-1) - .7, 0, 1), (0, 0), 3)
        x = x + cv2.resize(hal, (W, H))[..., None] * np.array([.05, .18, .55], np.float32) * g['halation']
    if 'sat' in g: lum = x.mean(-1, keepdims=True); x = lum + (x - lum) * g['sat']  # 채도 낮춤(필름 톤)
    if g.get('crush'): x = np.clip((x - g['crush']) / (1 - g['crush']), 0, None)  # 검정을 0으로 눌러 진하게
    x = x * vignette(W, H, g.get('vignette', .32))
    rng = np.random.default_rng(int(t * 1000))
    x = x + rng.normal(0, g.get('grain', .012), (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
    return np.clip(x * 255, 0, 255).astype(np.uint8)


def flare(frame, fx, fy, amt, W, H):
    if amt <= .01: return frame
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = fx * W, fy * H
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    k = W / 1080; glow = np.exp(-d / (160 * k))[..., None] * np.array([150, 205, 255]) * .55
    streak = (np.exp(-np.abs(yy - cy) / (4 * k)) * np.exp(-np.abs(xx - cx) / (600 * k)))[..., None] * np.array([140, 190, 255]) * .6
    gh = sum(np.exp(-np.sqrt((xx - (W - cx) * k - cx * (1 - k)) ** 2 + (yy - (H - cy) * k - cy * (1 - k)) ** 2) / (r * k))[..., None] * c
             for k, r, c in [(.6, 40, np.array([90, 140, 120])), (.9, 70, np.array([120, 110, 70])), (1.3, 25, np.array([60, 120, 160]))])
    return np.clip(frame + (glow + streak + gh * .5) * amt, 0, 255).astype(np.uint8)


class Text:
    """글자 레이어. style: kind, size, align('center'|'left'), x(왼쪽 정렬 시작점), scale.
    글 안의 [낱말] 은 샴페인골드로 강조. kind 'subt' 는 남색 둥근 띠 위에 얹음."""
    GOLD = (232, 197, 120)
    KINDS = {  # 굵기, 크기, 자간, 색, 띠(색, 불투명도) 또는 None
        'title': ('Bold', 66, 0, (247, 242, 232), None), 'kicker': ('SemiBold', 26, 9, (232, 197, 120), None),
        'sub': ('Medium', 36, 1, (236, 228, 212), None), 'note': ('Regular', 22, 0, (225, 228, 232), None),
        'big': ('Bold', 84, 2, (247, 242, 232), None), 'tag': ('SemiBold', 34, 1, (255, 255, 255), ((18, 37, 64), .78)),
        'subt': ('SemiBold', 46, 0, (255, 255, 255), ((14, 30, 52), .74)), 'cta': ('SemiBold', 42, 3, (14, 30, 52), ((232, 197, 120), .96)),
        'chip': ('SemiBold', 30, 1, (232, 197, 120), ((14, 30, 52), .70)),
        # 필름형(명조): 헤드라인 · 금색 숫자 · 자간 넓은 영문 라벨 (fonts/NotoSerifKR-*.otf)
        'shead': ('Serif-SemiBold', 96, 0, (250, 247, 240), None), 'snum': ('Serif-SemiBold', 120, 0, (201, 169, 106), None),
        'label': ('Medium', 30, 10, (205, 205, 205), None),
    }

    def __init__(s, root, W):
        s.root, s.W, s.cache = root, W, {}

    def font(s, w, size):
        fam = f'NotoSerifKR-{w[6:]}' if w.startswith('Serif-') else f'Pretendard-{w}'
        return ImageFont.truetype(os.path.join(s.root, 'fonts', fam + '.otf'), size)

    def layer(s, text, style):
        key = (text, json.dumps(style, sort_keys=True))
        if key in s.cache: return s.cache[key]
        k = s.KINDS[style.get('kind', 'title')]; sc = style.get('scale', 1)
        f = s.font(k[0], style.get('size', int(k[1] * sc))); track = k[2] * sc; col = tuple(style.get('color', k[3])); band = k[4]
        lines = text.split('\n'); lh = int(f.size * (1.62 if band else 1.32)); padx, pady = int(f.size * .55), int(f.size * .26)
        img = Image.new('RGBA', (s.W, lh * len(lines) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        for li, line in enumerate(lines):
            segs, gold = [], False  # [강조] 구간 나누기
            for ch in line:
                if ch == '[': gold = True; continue
                if ch == ']': gold = False; continue
                segs.append((ch, gold))
            ws = [f.getlength(ch) + track for ch, _ in segs]; tw = sum(ws) - track
            x = style.get('x', 72) * sc if style.get('align') == 'left' else (s.W - tw) / 2
            y = 20 + li * lh + (lh - f.size * 1.32) / 2
            if band:
                bc, ba = band
                d.rounded_rectangle([x - padx, y - pady + f.size * .08, x + tw + padx, y + f.size * 1.18 + pady], radius=int(f.size * .42), fill=tuple(bc) + (int(255 * ba),))
            for (ch, g), w in zip(segs, ws):
                d.text((x, y), ch, font=f, fill=(s.GOLD if g else col) + (255,)); x += w
        a = np.array(img).astype(np.float32) / 255
        sh = cv2.GaussianBlur(a[..., 3], (0, 0), 5) * (.25 if band else .6)
        s.cache[key] = (a, sh); return a, sh

    def draw(s, frame, text, style, alpha, y, cx=None):
        a, sh = s.layer(text, style); h = a.shape[0]; y = int(y)
        if cx is not None:  # 가로 위치 지정: 글자 묶음을 cx 중심으로 옮김
            a = np.roll(a, int(cx - s.W / 2), axis=1); sh = np.roll(sh, int(cx - s.W / 2), axis=1)
        if y < 0 or y + h > frame.shape[0] or alpha <= 0: return frame
        reg = frame[y:y + h].astype(np.float32)
        reg = reg * (1 - sh[..., None] * alpha * .8)
        rgb = a[..., [2, 1, 0]] * 255; al = a[..., 3:4] * alpha
        frame[y:y + h] = np.clip(reg * (1 - al) + rgb * al, 0, 255).astype(np.uint8); return frame


def gold_line(frame, y, w, alpha, W, x0=None):
    if w < 2: return frame
    x0 = int(W / 2 - w / 2) if x0 is None else int(x0); y = int(y)
    frame[y:y + 2, x0:x0 + int(w)] = (frame[y:y + 2, x0:x0 + int(w)] * (1 - alpha) + np.array([120, 190, 222]) * alpha).astype(np.uint8)
    return frame


def render(tl_path, out, t_from=None, t_to=None, stills=None, still_dir=None, scale=1.0):
    tl = json.load(open(tl_path)); root = os.path.expandvars(tl.get('root', os.environ.get('ARKONE_ASSETS', '/home/user/arkone-assets')))
    if root.startswith('$'): root = '/home/user/arkone-assets'
    for cf in tl.get('caption_files', []):
        tl.setdefault('captions', []).extend({**c, 'y': tl.get('sub_y', 860), 'style': {'kind': 'subt'}}
                                             for c in json.load(open(os.path.join(os.path.dirname(tl_path), cf))))
    fps = tl['fps']; W, H = int(tl['W'] * scale) // 2 * 2, int(tl['H'] * scale) // 2 * 2
    srcs, txt = {}, Text(root, W)

    def src(sh):
        k = sh['id']
        if k not in srcs:
            p = os.path.join(root, sh['src']); srcs[k] = Src(p, {'image': 'image', 'pano': 'image'}.get(sh['type'], sh['type']))
        return srcs[k]

    fl = tl.get('float', 0); fgm = {}

    def drift(c, sh, t):  # 드론이 떠 있는 듯한 미세한 흔들림·기울기
        a = fl * sh.get('float', 1)
        if a <= 0: return c
        ph = hash(sh['id']) % 100 / 16
        return {**c, 'cx': c.get('cx', .5) + a * .006 * math.sin(t * .9 + ph) / c.get('zoom', 1),
                'cy': c.get('cy', .5) + a * .004 * math.sin(t * .7 + ph * 1.7) / c.get('zoom', 1),
                'rot': c.get('rot', 0) + a * .35 * math.sin(t * .45 + ph)}

    def shot_frame(sh, t):
        d = sh['end'] - sh['start']; u = (t - sh['start']) / d; s = src(sh)
        if sh['type'] == 'pano':
            c = keyed(sh['cam'], u); f = pano_view(s.img, c['yaw'], c['pitch'], c['fov'], W, H)
        elif sh['type'] == 'frames':  # 미리 렌더한 9:16 프레임 — 화면 비율에 맞춰 가운데 잘라 씀
            f, M = cam_crop(s.frame((t - sh['start']) * fps * sh.get('speed', 1)), keyed(sh.get('cam', [[0, {}]]), u), W, H)
        else:
            img = s.frame(sh.get('ss', 0) + (t - sh['start']) * sh.get('speed', 1)) if sh['type'] == 'video' else s.img
            c = drift(keyed(sh['cam'], u), sh, t)
            f, M = cam_crop(img, c, W, H)
            if sh.get('parallax') and sh['type'] == 'image':
                m, sky = parallax_plates(os.path.join(root, sh['src'])); p = sh['parallax']; c0 = keyed(sh['cam'], 0)
                cb = {**c, 'cx': c0['cx'] + (c['cx'] - c0['cx']) * (1 - p), 'cy': c0['cy'] + (c['cy'] - c0['cy']) * (1 - p),
                      'zoom': c0['zoom'] * (c['zoom'] / c0['zoom']) ** (1 - p)}
                bg, _ = cam_crop(sky, cb, W, H); mm, _ = cam_crop(m, c, W, H)
                f = (bg * (1 - mm[..., None]) + f * mm[..., None]).astype(np.uint8)
            if sh.get('fg_mask') and sh['type'] == 'image':  # 글자를 건물 뒤로 보내기 위한 앞층 마스크
                fgm[sh['id']] = cam_crop(sky_fg(os.path.join(root, sh['src'])), c, W, H)[0]
            if 'marks' in sh: f = marks(f, sh['marks'], u, M, txt, W / 1080)
            if 'tod' in sh: f = time_of_day(f, scalar(sh['tod'], u), W, H, scalar(sh.get('lights', [[0, 0], [1, 1]]), u))
        if 'clouds' in sh: f = clouds(f, t, scalar(sh['clouds'], u), W, H, sh.get('cloud_speed', .35))
        if 'rays' in sh: r = keyed(sh['rays'], u); f = rays(f, r['x'], r['y'], r['a'], W, H)
        if 'flare' in sh: fl = keyed(sh['flare'], u); f = flare(f, fl['x'], fl['y'], fl['a'], W, H)
        if 'exposure' in sh: f = np.clip(f.astype(np.float32) * scalar(sh['exposure'], u), 0, 255).astype(np.uint8)
        return f

    def frame_at(t):
        act = [s for s in tl['shots'] if s['start'] <= t < s['end']]
        if not act: return np.zeros((H, W, 3), np.uint8)
        f = shot_frame(act[0], t)
        raw = 1.0 if act[0].get('grade') is False else 0.0  # grade: false → 색보정 안 함(평면도 원색 유지)
        for nxt in act[1:]:
            prev_end = max(s['end'] for s in act if s is not nxt and s['start'] < nxt['start'])
            e = ss((t - nxt['start']) / max(prev_end - nxt['start'], 1e-6))
            g = shot_frame(nxt, t)
            f = cv2.addWeighted(f, 1 - e, g, e, 0)
            raw = raw * (1 - e) + (e if nxt.get('grade') is False else 0)
            if nxt.get('transition', 'leak') == 'leak' and tl.get('leaks', 0): f = leak(f, e, W, H, hash(nxt['id']) % 7)
            if nxt.get('transition') == 'white':
                w = math.sin(math.pi * e) * .55; f = cv2.addWeighted(f, 1 - w, np.full_like(f, 245), w, 0)
        gf = grade(f, tl.get('grade', {}), W, H, t)
        f = gf if raw < .001 else cv2.addWeighted(gf, 1 - raw, f, raw, 0)
        lb =scalar(tl.get('letterbox', []), t) if tl.get('letterbox') else 0  # 영화 화면 검은 띠
        if lb > .002: bh = int(H * lb); f[:bh] = 0; f[H - bh:] = 0
        for sc in tl.get('scrims', []):  # 글자 뒤 어둡게(가독성)
            if sc['t0'] <= t <= sc['t1']:
                a = ss((t - sc['t0']) / .6) * ss((sc['t1'] - t) / .6) * sc.get('a', .45)
                y0, y1 = int(sc['y0'] * scale), int(sc['y1'] * scale)
                ramp = np.linspace(0, 1, y1 - y0) ** 1.6  # edge: 화면 끝에서 서서히(띠처럼 보이지 않게)
                prof = {'top': ramp[::-1], 'bottom': ramp}.get(sc.get('edge'), np.sin(np.linspace(0, np.pi, y1 - y0)))[:, None, None]
                f[y0:y1] = (f[y0:y1] * (1 - prof * a)).astype(np.uint8)
        base, shot_id = f.copy(), act[-1]['id']
        for c in tl.get('captions', []):
            if c['t0'] - .01 <= t <= c['t1']:
                st = {'kind': 'title', **c.get('style', {})}; kind = st['kind']
                fi = .12 if kind == 'subt' else tl.get('cap_in', .6)  # cap_in: 자막 등장 시간(짧을수록 빠르게 튀어나옴)
                a = ss((t - c['t0']) / fi) * ss((c['t1'] - t) / min(fi, .45))
                rise = 0 if kind in ('subt', 'note') else (1 - ss((t - c['t0']) / (fi * 1.5))) * tl.get('cap_rise', 26) * scale
                if 'size' in st: st['size'] = int(st['size'] * scale)
                st['scale'] = scale
                y = c.get('y', 1040) * scale + rise
                if c.get('rule'):  # 금색 짧은 선(제목 위)
                    left = st.get('align') == 'left'
                    f = gold_line(f, y - 4 * scale, 64 * scale * ss((t - c['t0']) / 1.0), a, W, st.get('x', 72) * scale if left else None)
                    y += 14 * scale
                f = txt.draw(f, c['text'], st, a, y)
                if c.get('behind') and shot_id in fgm:  # behind: 글자가 건물 뒤로 지나감
                    mm = fgm[shot_id][..., None]; f = (f * (1 - mm) + base * mm).astype(np.uint8)
        return f

    T = tl['duration']; t0 = t_from or 0; t1 = t_to or T
    if stills:
        os.makedirs(still_dir, exist_ok=True)
        for t in stills: cv2.imwrite(os.path.join(still_dir, f'still_{t:06.2f}.jpg'), frame_at(t))
        return
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    n0, n1 = int(round(t0 * fps)), int(round(t1 * fps))
    for i in range(n0, n1):
        p.stdin.write(frame_at(i / fps).tobytes())
        if i % (fps * 2) == 0: print(f'  {i / fps:6.1f}s', flush=True)
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg failed')


if __name__ == '__main__':
    a = sys.argv[1:]; kw = {}
    def opt(name):
        if name in a: i = a.index(name); v = a[i + 1]; del a[i:i + 2]; return v
    fr, to, sc, st = opt('--from'), opt('--to'), opt('--scale'), None
    if '--still' in a:
        i = a.index('--still'); st = [float(x) for x in a[i + 1].split(',')]; sd = a[i + 2]; del a[i:i + 3]
        render(a[0], None, stills=st, still_dir=sd, scale=float(sc or 1)); sys.exit()
    render(a[0], a[1], float(fr) if fr else None, float(to) if to else None, scale=float(sc or 1))
