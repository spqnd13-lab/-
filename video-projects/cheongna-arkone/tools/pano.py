"""공식 항공 VR 큐브맵(f,b,l,r,u,d 2048px) → 원하는 방향의 카메라 화면.
usage:
  python3 pano.py equi <pano_dir> <out.jpg>                         큐브 → 등장방형(8192x4096)
  python3 pano.py view <equi.jpg> <out.jpg> yaw pitch fov [W H]     한 장
  python3 pano.py path <equi.jpg> <out_dir> <frames> "y0,p0,f0" "y1,p1,f1" [W H]   카메라 이동(ease) 프레임들
yaw: 항공 VR tour.json 과 같은 값(북 기준, northOffset 0), 시계방향 + · pitch: 위 +
"""
import sys, os, math
import numpy as np, cv2

def dirs(W, H, yaw, pitch, fov):
    f = 0.5 * W / math.tan(math.radians(fov) / 2)
    x, y = np.meshgrid(np.arange(W) - W / 2 + .5, np.arange(H) - H / 2 + .5)
    v = np.stack([x, -y, np.full_like(x, f)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    p, t = math.radians(pitch), math.radians(yaw)
    Rx = np.array([[1, 0, 0], [0, math.cos(p), math.sin(p)], [0, -math.sin(p), math.cos(p)]])
    Ry = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    return v @ Rx.T @ Ry.T  # x 동, y 위, z 북

def equi(pano, out, W=8192):
    H = W // 2
    lon, lat = np.meshgrid((np.arange(W) + .5) / W * 2 * math.pi - math.pi, math.pi / 2 - (np.arange(H) + .5) / H * math.pi)
    d = np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)], -1)
    ax = np.abs(d); m = ax.argmax(-1)
    out_img = np.zeros((H, W, 3), np.uint8)
    S = 2048
    # face: (선택조건, u 성분, v 성분, 큰 축 부호)  f=+z(북) b=-z r=+x l=-x u=+y d=-y
    faces = {'f': (2, 1, lambda d: (d[..., 0], -d[..., 1]), d[..., 2]),
             'b': (2, -1, lambda d: (-d[..., 0], -d[..., 1]), -d[..., 2]),
             'r': (0, 1, lambda d: (-d[..., 2], -d[..., 1]), d[..., 0]),
             'l': (0, -1, lambda d: (d[..., 2], -d[..., 1]), -d[..., 0]),
             'u': (1, 1, lambda d: (d[..., 0], d[..., 2]), d[..., 1]),
             'd': (1, -1, lambda d: (d[..., 0], -d[..., 2]), -d[..., 1])}
    for k, (axis, sign, uvf, big) in faces.items():
        sel = (m == axis) & (np.sign(d[..., axis]) == sign)
        u, v = uvf(d); u = u / np.maximum(big, 1e-9); v = v / np.maximum(big, 1e-9)
        mx = ((u + 1) / 2 * S - .5).astype(np.float32); my = ((v + 1) / 2 * S - .5).astype(np.float32)
        src = cv2.imread(os.path.join(pano, k + '.jpg'))
        r = cv2.remap(src, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        out_img[sel] = r[sel]
    cv2.imwrite(out, out_img, [cv2.IMWRITE_JPEG_QUALITY, 94])

def view(eq, yaw, pitch, fov, W=1080, H=1920):
    h, w = eq.shape[:2]
    d = dirs(W, H, yaw, pitch, fov)
    lon = np.arctan2(d[..., 0], d[..., 2]); lat = np.arcsin(np.clip(d[..., 1], -1, 1))
    mx = ((lon + math.pi) / (2 * math.pi) * w - .5).astype(np.float32) % w
    my = ((math.pi / 2 - lat) / math.pi * h - .5).astype(np.float32)
    return cv2.remap(eq, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)

ease = lambda x: x * x * (3 - 2 * x)

if __name__ == '__main__':
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == 'equi': equi(a[0], a[1])
    elif cmd == 'view':
        eq = cv2.imread(a[0]); W, H = (int(a[5]), int(a[6])) if len(a) > 6 else (1080, 1920)
        cv2.imwrite(a[1], view(eq, float(a[2]), float(a[3]), float(a[4]), W, H), [cv2.IMWRITE_JPEG_QUALITY, 93])
    elif cmd == 'path':
        eq = cv2.imread(a[0]); os.makedirs(a[1], exist_ok=True); n = int(a[2])
        p0 = [float(x) for x in a[3].split(',')]; p1 = [float(x) for x in a[4].split(',')]
        W, H = (int(a[5]), int(a[6])) if len(a) > 6 else (1080, 1920)
        for i in range(n):
            e = ease(i / max(n - 1, 1)); y, p, f = (p0[j] + (p1[j] - p0[j]) * e for j in range(3))
            cv2.imwrite(os.path.join(a[1], f'{i + 1:05d}.jpg'), view(eq, y, p, f, W, H), [cv2.IMWRITE_JPEG_QUALITY, 92])
