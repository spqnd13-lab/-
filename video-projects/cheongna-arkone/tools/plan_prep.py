"""공식 평면도 페이지(unit_plan_<타입>.jpg) 맨 위 '기본형' 도면 → 3D용 자료.
  plan.png  : 바닥 텍스처(옵션 번호 표시·청록 테두리 지움)
  walls.json: 검은 벽체 외곽선(픽셀 좌표, 구멍 포함) + 도면 크기
usage: python3 plan_prep.py <unit_plan.jpg> <out_dir>
벽 = 아주 어두운 픽셀(공식 도면의 검정 벽체). 글자는 얇아서 열림 연산으로 빠짐. 치수는 검증하지 않음(공간 이해용).
"""
import sys, os, json
import numpy as np, cv2

src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
page = cv2.imread(src)
top = page[100:1450, :1900]  # 기본형 도면 칸(오른쪽 KEY MAP 제외)
g = cv2.cvtColor(top, cv2.COLOR_BGR2GRAY)
black = (g < 45).astype(np.uint8)
black = cv2.morphologyEx(black, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
ys, xs = np.nonzero(black); pad = 30
x0, x1, y0, y1 = xs.min() - pad, xs.max() + pad, ys.min() - pad, ys.max() + pad
crop = top[y0:y1, x0:x1].copy(); wall = black[y0:y1, x0:x1]

# 옵션 번호(청록 원)·구역 테두리 지우기
hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
teal = ((hsv[..., 0] > 70) & (hsv[..., 0] < 105) & (hsv[..., 1] > 70) & (hsv[..., 2] > 40)).astype(np.uint8)
num = cv2.dilate(teal, np.ones((7, 7), np.uint8))
cl = cv2.inpaint(crop, num * (1 - wall), 5, cv2.INPAINT_TELEA)
cv2.imwrite(os.path.join(out, 'plan.png'), cl)

cs, hier = cv2.findContours(wall, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
shapes = []
for i, c in enumerate(cs):
    if hier[0][i][3] != -1 or cv2.contourArea(c) < 150: continue
    outer = cv2.approxPolyDP(c, 1.5, True)[:, 0].tolist(); holes = []
    j = hier[0][i][2]
    while j != -1:
        if cv2.contourArea(cs[j]) > 60: holes.append(cv2.approxPolyDP(cs[j], 1.5, True)[:, 0].tolist())
        j = hier[0][j][0]
    shapes.append({'outer': outer, 'holes': holes})
H, W = wall.shape
json.dump({'w': W, 'h': H, 'shapes': shapes}, open(os.path.join(out, 'walls.json'), 'w'))
assert shapes and W > 800, '벽체를 못 찾음'
print(os.path.basename(src), 'crop', (x0, y0 + 100, x1, y1 + 100), 'size', W, H, 'wall shapes', len(shapes))
