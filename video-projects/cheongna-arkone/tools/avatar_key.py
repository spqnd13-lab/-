"""수정이(HeyGen, 검은 배경) + 전체화면 영상 → 왼쪽 아래에 배경 없는 수정이를 얹은 9:16.
배경 = 화면 가장자리에서 이어진 완전 검정(0~10) 영역만. 검은 블라우스는 배경과 떨어져 있어 남음.
usage: python3 avatar_key.py <film.mp4 1080x1920> <avatar.mp4> <mix.wav> <out.mp4> [x y scale]
"""
import sys, subprocess, numpy as np, cv2
film, av, mix, out = sys.argv[1:5]
X, Y, SC = (int(sys.argv[5]), int(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (0, 1161, .55)  # 왼쪽 아래, 바닥에 붙임
CX0, CY0, CX1, CY1 = 0, 120, 1080, 1500  # 원본에서 쓸 범위: 머리~가슴선
W, H = 1080, 1920
rd = lambda p, w, h, extra=[]: subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, *extra, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
fa = rd(film, W, H); aa = rd(av, 1080, 1920, ['-vf', 'fps=30'])
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', mix,
                        '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                        '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
cw, ch = int((CX1 - CX0) * SC), int((CY1 - CY0) * SC)
# 화면 안쪽으로 잘린 변만 부드럽게(화면 끝에 붙은 변은 그대로 잘림)
fy = np.clip((ch - np.arange(ch)) / (ch * .14), 0, 1) if Y + ch < H else np.ones(ch)
fx = np.ones(cw)
if X > 0: fx = fx * np.clip(np.arange(cw) / (cw * .12), 0, 1)
if X + cw < W: fx = fx * np.clip((cw - np.arange(cw)) / (cw * .12), 0, 1)
fade = (fy[:, None] * fx[None, :]).astype(np.float32)
last = None; n = 0
while True:
    fb = fa.stdout.read(W * H * 3)
    if len(fb) < W * H * 3: break
    f = np.frombuffer(fb, np.uint8).reshape(H, W, 3).copy()
    ab = aa.stdout.read(1080 * 1920 * 3)
    if len(ab) == 1080 * 1920 * 3: last = np.frombuffer(ab, np.uint8).reshape(1920, 1080, 3)
    a = last[CY0:CY1, CX0:CX1]
    dark = (a.max(-1) <= 10).astype(np.uint8)
    small = cv2.resize(dark, None, fx=.25, fy=.25, interpolation=cv2.INTER_NEAREST)
    m = np.zeros((small.shape[0] + 2, small.shape[1] + 2), np.uint8); bg = small.copy()
    for sx, sy in [(0, 0), (small.shape[1] - 1, 0), (0, small.shape[0] // 3), (small.shape[1] - 1, small.shape[0] // 3)]:
        if bg[sy, sx] == 1: cv2.floodFill(bg, m, (sx, sy), 2)
    bgm = cv2.resize((bg == 2).astype(np.float32), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)
    bgm = np.maximum(bgm * dark, 0)  # 가장자리는 실제 검정 픽셀만
    alpha = cv2.GaussianBlur(cv2.erode(1 - bgm, np.ones((3, 3), np.uint8)), (0, 0), 1.4)  # 머리카락 가장자리 검은 테두리 줄임
    a2 = cv2.resize(a, (cw, ch), interpolation=cv2.INTER_AREA).astype(np.float32)
    al = cv2.resize(alpha, (cw, ch)) * fade
    reg = f[Y:Y + ch, X:X + cw].astype(np.float32)
    sh = cv2.GaussianBlur(al, (0, 0), 14)[..., None]; al = al[..., None]
    reg = reg * (1 - sh * .35)  # 은은한 그림자로 배경과 분리
    f[Y:Y + ch, X:X + cw] = np.clip(reg * (1 - al) + a2 * al, 0, 255).astype(np.uint8)
    enc.stdin.write(f.tobytes()); n += 1
enc.stdin.close(); enc.wait(); print('frames', n)
