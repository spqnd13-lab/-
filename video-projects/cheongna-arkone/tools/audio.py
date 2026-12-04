"""timeline.json 의 audio 항목 → 음악(직접 합성, 저작권 문제 없음) + 효과음 + 나레이션 믹스 wav.
usage: python3 audio.py <timeline.json> <vo_dir> <out.wav>
music: {"hits":[초], "whoosh":[초], "riser":[[시작,끝]], "chords": 선택, "bed": false 면 배경음악 없이 효과음만}
"""
import json, sys, subprocess, os
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(3)
lp = lambda x, f, o=2: sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
hp = lambda x, f, o=2: sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

# D단조 → B♭ → F → C (웅장한 i–VI–III–VII), 한 코드 4초
CHORDS = [[50, 57, 62, 65, 69], [46, 53, 58, 62, 65], [41, 53, 57, 60, 65], [48, 55, 60, 64, 67]]


def strings(T, chords, sec=4.0):
    n = int(T * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for ci in range(int(np.ceil(T / sec)) + 1):
        ch = chords[ci % len(chords)]; s0 = ci * sec - 1.0
        env = np.clip((t - s0) / 1.8, 0, 1) * np.clip((s0 + sec + 2.2 - t) / 1.6, 0, 1)
        if env.max() == 0: continue
        for m in ch:
            for det in (-0.07, 0, 0.06):
                ph = 2 * np.pi * hz(m + det) * t + rng.random() * 6
                saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
                out += saw * env * (0.9 if m < 52 else 0.55)
    vib = 1 + 0.03 * np.sin(2 * np.pi * 5.2 * t)
    return lp(out * vib, 1800, 4) * 0.05


def sub_drone(T, chords, sec=4.0):
    n = int(T * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for ci in range(int(np.ceil(T / sec)) + 1):
        m = chords[ci % len(chords)][0] - 12; s0 = ci * sec
        env = np.clip((t - s0 + .3) / .6, 0, 1) * np.clip((s0 + sec + .4 - t) / .6, 0, 1)
        out += np.sin(2 * np.pi * hz(m) * t) * env
    return out * 0.18


def hit(n, at):
    out = np.zeros(n); L = int(3.5 * SR); t = np.arange(L) / SR
    f = 55 * np.exp(-t * 1.4) + 32
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.3)
    crack = lp(rng.normal(0, 1, L), 2500) * np.exp(-t * 18) * .5
    cym = hp(rng.normal(0, 1, L), 6000) * np.exp(-t * 1.1) * .08
    s = int(at * SR); e = min(n, s + L); out[s:e] += (boom * .9 + crack + cym)[:e - s]
    return out


def whoosh(n, at, d=1.6):
    out = np.zeros(n); L = int(d * SR); t = np.arange(L) / SR
    x = rng.normal(0, 1, L); env = np.sin(np.pi * t / d) ** 2
    # 대역이 위로 쓸려 올라갔다 내려오는 바람 소리
    y = np.zeros(L); seg = 1200
    for i in range(0, L, seg):
        fc = 300 + 2500 * np.sin(np.pi * i / L)
        y[i:i + seg] = lp(hp(x[i:i + seg], fc * .4), fc * 1.5)
    s = max(0, int((at - d / 2) * SR)); e = min(n, s + L); out[s:e] += (y * env * .35)[:e - s]
    return out


def riser(n, a, b):
    out = np.zeros(n); L = int((b - a) * SR); t = np.arange(L) / SR; u = t / (b - a)
    tone = np.sin(2 * np.pi * np.cumsum(200 + 900 * u ** 2) / SR) * .15
    noise = hp(rng.normal(0, 1, L), 2000) * .12
    s = int(a * SR); e = min(n, s + L); out[s:e] += ((tone + noise) * u ** 2.2)[:e - s]
    return out


def bells(T, chords, sec=4.0):
    n = int(T * SR); out = np.zeros(n); L = int(2.5 * SR); tt = np.arange(L) / SR
    for i, t0 in enumerate(np.arange(0.5, T, sec / 4)):
        ch = chords[int(t0 // sec) % len(chords)]; m = ch[(i * 2) % len(ch)] + 24
        b = (np.sin(2 * np.pi * hz(m) * tt) + .3 * np.sin(2 * np.pi * hz(m) * 2.76 * tt)) * np.exp(-tt * 2.2) * .025
        s = int(t0 * SR); e = min(n, s + L); out[s:e] += b[:e - s]
    return out


def main(tl_path, vo_dir, out):
    tl = json.load(open(tl_path)); T = tl['duration']; a = tl['audio']; m = a.get('music', {}); n = int(T * SR)
    ch = m.get('chords', CHORDS)
    mus = strings(T, ch) + sub_drone(T, ch) + bells(T, ch) if m.get('bed', True) else np.zeros(n)  # bed: false → 배경음악 없이 효과음만
    fx = np.zeros(n)
    for h in m.get('hits', []): fx += hit(n, h)
    for w in m.get('whoosh', []): fx += whoosh(n, w)
    for r0, r1 in m.get('riser', []): fx += riser(n, r0, r1)
    fade = np.clip(np.arange(n) / SR / 1.0, 0, 1) * np.clip((T - np.arange(n) / SR) / 1.5, 0, 1)
    mus = mus * fade
    # 리버브 대용: 짧은 지연 몇 개
    for d, g in [(0.083, .3), (0.157, .22), (0.231, .15)]:
        k = int(d * SR); mus[k:] += mus[:-k] * g
    vo = np.zeros(n)
    if a.get('track'):  # 아바타 영상의 목소리를 그대로 씀
        root = os.environ.get('ARKONE_ASSETS', '/home/user/arkone-assets')
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', os.path.join(root, a['track']), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'])
        x = np.frombuffer(raw, np.float32).astype(np.float64)[:n]; vo[:len(x)] += x / (np.abs(x).max() + 1e-9) * .9
    for v in a.get('vo', []):
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', os.path.join(vo_dir, v['id'] + '.wav'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'])
        x = np.frombuffer(raw, np.float32).astype(np.float64); s = int(v['at'] * SR); e = min(n, s + len(x)); vo[s:e] += x[:e - s] * v.get('gain', 1.0)
    # 나레이션 나올 때 음악을 낮춤(사이드체인)
    env = np.convolve(np.abs(vo), np.ones(int(.25 * SR)) / int(.25 * SR), 'same')
    duck = 1 - a.get('duck', 0.55) * np.clip(env / (env.max() + 1e-9) * 4, 0, 1)
    mix = (mus * duck + fx * .8) * 1.0 + vo * 0.95
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    st = np.stack([mix, mix], 1); peak = np.abs(st).max(); st = st / peak * 0.89
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', str(SR), out],
                   input=st.astype(np.float32).tobytes(), check=True)
    # 음악만 따로 (편집용)
    mst = np.stack([mus * duck + fx * .8] * 2, 1); mst = mst / (np.abs(mst).max() + 1e-9) * .89
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', out.replace('.wav', '_music.wav')], input=mst.astype(np.float32).tobytes(), check=True)


if __name__ == '__main__':
    main(*sys.argv[1:4])
