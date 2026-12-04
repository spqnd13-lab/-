"""vo.json → 문장별 wav (edge-tts). usage: python3 vo.py <vo.json> <out_dir>"""
import json, subprocess, sys, os
cfg = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
for l in cfg['lines']:
    mp3, wav = f"{out}/{l['id']}.mp3", f"{out}/{l['id']}.wav"
    cmd = ['edge-tts', '--voice', cfg['voice'], f"--rate={cfg['rate']}", f"--pitch={cfg['pitch']}", '--text', l['text'], '--write-media', mp3]
    if proxy: cmd += ['--proxy', proxy]
    subprocess.run(cmd, check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp3, '-af', 'silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse', '-ar', '48000', '-ac', '1', wav], check=True)
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav]))
    print(l['id'], round(d, 2), l['text'])
