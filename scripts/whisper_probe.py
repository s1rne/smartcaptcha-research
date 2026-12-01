#!/usr/bin/env python3
"""Whisper per-position probe: feeds each position window through whisper-cli
with digit prompt, returns best digit guess per position by digit frequency."""
import subprocess, tempfile, wave, json, sys, os, re
import numpy as np

SR = 16000
DIGITS_RU = {'один':'1','одна':'1','два':'2','две':'2','три':'3','четыре':'4','пять':'5','шесть':'6','семь':'7','восемь':'8','девять':'9','ноль':'0','нуль':'0'}
MODEL = os.path.expanduser('~/.whisper-models/ggml-large-v3-turbo.bin')
BIN = '/opt/homebrew/bin/whisper-cli'

def load_f32(src, ss, to):
    p = subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-ss',str(ss),'-to',str(to),
                        '-ar',str(SR),'-ac','1','-f','f32le','pipe:1'], capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32)

def write_wav(x, path):
    with wave.open(path,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())

def whisper_text(wav_path, prompt):
    r = subprocess.run([BIN,'-m',MODEL,'-f',wav_path,'-l','ru','-t','8','-p','1',
                        '--prompt',prompt,'--temperature','0.2','--max-len','0','-nt'],
                       capture_output=True, text=True, timeout=180)
    return r.stdout.strip()

def main():
    src = sys.argv[1]
    prompt = 'Цифры: один два три четыре пять шесть семь восемь девять ноль'
    # full-segment mode (winning v15 recipe): one pass over 4.5-11.8s
    x = load_f32(src, 4.5, 11.8) * 2.5
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tf:
        write_wav(x, tf.name); wp = tf.name
    txt = whisper_text(wp, prompt)
    os.unlink(wp)
    digits = [DIGITS_RU[w.lower().strip('.,!?;:')] for w in txt.split() if w.lower().strip('.,!?;:') in DIGITS_RU]
    print(f'FULL raw="{txt}" digits={digits}', file=sys.stderr)
    # pad/truncate to 4 positions: first 4 digits wins; else fall back per-window probes
    if len(digits) >= 4:
        print(json.dumps({'mode':'full','digits':digits[:4],'raw':txt}, ensure_ascii=False))
        return
    # per-position fallback
    POSITIONS = [(4.85,5.8),(5.4,7.0),(7.2,8.7),(8.6,10.1)]
    out = []
    for i,(a,b) in enumerate(POSITIONS):
        x = load_f32(src, a, b) * 2.5
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tf:
            write_wav(x, tf.name); wp = tf.name
        txt = whisper_text(wp, prompt)
        os.unlink(wp)
        dd = [DIGITS_RU[w.lower().strip('.,!?;:')] for w in txt.split() if w.lower().strip('.,!?;:') in DIGITS_RU]
        pick = None
        if dd:
            counts = {}
            for d in dd: counts[d] = counts.get(d,0)+1
            pick = max(counts, key=counts.get)
        out.append({'window':[a,b],'raw':txt,'digits_in':dd,'pick':pick})
        print(f'pos{i+1} [{a}-{b}] raw="{txt}" digits={dd} pick={pick}', file=sys.stderr)
    print(json.dumps({'mode':'perwindow','digits':[o['pick'] for o in out],'probes':out}, ensure_ascii=False))

if __name__ == '__main__':
    main()
