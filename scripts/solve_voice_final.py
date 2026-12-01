#!/usr/bin/env python3
"""Final consensus solver for Yandex SmartCaptcha voice challenge.

Engines:
  A. Vosk small-ru + 10-digit grammar  -> high-conf (>=0.9) anchor words, mapped
     to temporal slots (pos1~4.85-6.0, pos2~5.4-7.0, pos3~7.2-8.7, pos4~8.6-10.1).
  B. Whisper large-v3-turbo, full segment 4.5-11.8s, +8dB, digit prompt ->
     trusted only when it parses >=4 digit words (guards against loops).
  C. Ensemble: mean-spectrum cosine + MFCC-DTW vs template banks.

Consensus per position:
  1. Vosk anchor (conf>=0.9)           -> wins
  2. Whisper full parse (>=4 digits)   -> wins on non-anchored positions
  3. Ensemble top-1                    -> fallback

Usage: python3 solve_voice_final.py track.mp3
Output: JSON {digits, per_position:[{pos, digit, source, ...}]}
"""
import subprocess, json, wave, os, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
SR = 16000
NFFT = 1024
HOP = 256
MODEL_VOSK = os.path.expanduser('~/.cache/vosk-model-small-ru-0.22')
MODEL_WHISPER = os.path.expanduser('~/.whisper-models/ggml-large-v3-turbo.bin')
WHISPER_BIN = '/opt/homebrew/bin/whisper-cli'
DIGITS = ['один','два','три','четыре','пять','шесть','семь','восемь','девять','ноль']
GRAMMAR = json.dumps(DIGITS + ['[unk]'], ensure_ascii=False)
MAP = {'один':'1','два':'2','три':'3','четыре':'4','пять':'5','шесть':'6','семь':'7','восемь':'8','девять':'9','ноль':'0',
       'одна':'1','две':'2','нуль':'0'}
POSITIONS = [(4.85,5.8),(5.4,7.0),(7.2,8.7),(8.6,10.1)]
WHISPER_PROMPT = 'Цифры: один два три четыре пять шесть семь восемь девять ноль'

# ---------- audio io ----------
def load_f32(src, ss, to):
    p = subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-ss',str(ss),'-to',str(to),
                        '-ar',str(SR),'-ac','1','-f','f32le','pipe:1'], capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32)

def write_wav(x, path):
    with wave.open(path,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())

# ---------- engine A: vosk ----------
def vosk_words(path):
    from vosk import Model, KaldiRecognizer
    model = Model(MODEL_VOSK)
    wav = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',path,'-ar',str(SR),'-ac','1',wav], check=True)
    wf = wave.open(wav,'rb'); rec = KaldiRecognizer(model, SR, GRAMMAR); rec.SetWords(True)
    words = []
    while True:
        d = wf.readframes(8000)
        if not d: break
        if rec.AcceptWaveform(d):
            words += json.loads(rec.Result()).get('result', [])
    words += json.loads(rec.FinalResult()).get('result', [])
    os.unlink(wav)
    return [w for w in words if 4.5 < w['start'] < 10.5 and w['word'] in DIGITS]

def vosk_anchors(words):
    out = {}
    for (a,b) in POSITIONS:
        for w in words:
            if w.get('conf',0) >= 0.9 and a - 0.15 <= w['start'] and w['end'] <= b + 0.15:
                out[POSITIONS.index((a,b))] = (w['word'], round(w['conf'],2))
                break
    return out

# ---------- engine B: whisper ----------
def whisper_full(path):
    x = load_f32(path, 4.5, 11.8) * 2.5  # +8dB boost
    wp = tempfile.mktemp(suffix='.wav')
    write_wav(x, wp)
    r = subprocess.run([WHISPER_BIN,'-m',MODEL_WHISPER,'-f',wp,'-l','ru','-t','8','-p','1',
                        '--prompt',WHISPER_PROMPT,'--temperature','0.2','--max-len','0','-nt'],
                       capture_output=True, text=True, timeout=300)
    os.unlink(wp)
    txt = r.stdout.strip()
    toks = [w.lower().strip('.,!?;:') for w in txt.split()]
    digits = [MAP[t] for t in toks if t in MAP]
    return txt, digits

# ---------- engine C: ensemble ----------
def mean_spectrum(x):
    w = np.hanning(NFFT)
    fr = np.array([x[i:i+NFFT]*w for i in range(0, max(1,len(x)-NFFT), HOP)])
    if len(fr) == 0: return None
    m = np.abs(np.fft.rfft(fr, axis=1)).mean(axis=0)
    return m/(np.linalg.norm(m)+1e-9)

def mfcc(x, nfft=512, hop=160, nmfcc=13):
    w = np.hanning(nfft)
    fr = np.array([x[i:i+nfft]*w for i in range(0, max(1,len(x)-nfft), hop)])
    if len(fr) == 0: return None
    S = np.abs(np.fft.rfft(fr, axis=1))**2
    freqs = np.fft.rfftfreq(nfft, 1/SR)
    h2m = lambda f: 2595*np.log10(1+f/700)
    m2h = lambda m: 700*(10**(m/2595)-1)
    nb = 26; edges = m2h(np.linspace(h2m(50), h2m(7800), nb+2))
    fb = np.zeros((nb, len(freqs)))
    for i in range(nb):
        l,c,r = edges[i], edges[i+1], edges[i+2]
        fb[i] = np.where((freqs>=l)&(freqs<=c),(freqs-l)/(c-l+1e-9),0) + \
                np.where((freqs>=c)&(freqs<=r),(r-freqs)/(r-c+1e-9),0)
    M = np.log(S@fb.T + 1e-10); N = M.shape[1]
    dct = np.cos(np.pi*np.arange(nmfcc)[None,:]*(2*np.arange(N)+1)[:,None]/(2*N))
    C = M@dct
    return (C-C.mean(axis=0))/(C.std(axis=0)+1e-9)

def dtw(a, b):
    n, m = len(a), len(b)
    D = np.full((n+1, m+1), np.inf); D[0,0] = 0
    for i in range(1, n+1):
        ai = a[i-1]
        for j in range(1, m+1):
            D[i,j] = np.linalg.norm(ai-b[j-1]) + min(D[i-1,j], D[i,j-1], D[i-1,j-1])
    return D[-1,-1]/(n+m)

def ensemble_position(src, pos_idx, spec_bank, dtw_bank):
    a, b = POSITIONS[pos_idx]
    x = load_f32(src, a, b)
    q_spec = mean_spectrum(x)
    q_mfcc = mfcc(x)
    scores = {}
    for word in DIGITS:
        sc = 0.0; n = 0
        ts = spec_bank.get(word, [])
        if ts and q_spec is not None:
            dspec = min(1 - float(q_spec@np.array(t)/(np.linalg.norm(q_spec)*np.linalg.norm(t)+1e-9)) for t in ts)
            sc += dspec; n += 1
        tt = dtw_bank.get(word, [])
        if tt and q_mfcc is not None:
            ddtw = min(dtw(q_mfcc, np.array(t)) for t in tt)
            sc += ddtw; n += 1
        if n:
            scores[word] = sc / n
    if not scores:
        return None, {}
    best = min(scores, key=scores.get)
    return best, {k: round(v,3) for k,v in sorted(scores.items(), key=lambda kv: kv[1])[:4]}

# ---------- main ----------
def main():
    src = sys.argv[1]
    spec_bank = json.load(open(os.path.join(DATA, 'spectral-templates.json')))
    dtw_bank = json.load(open(os.path.join(DATA, 'digit-templates-mfcc13.json')))

    words = vosk_words(src)
    anchors = vosk_anchors(words)
    wtxt, wdigits = whisper_full(src)
    # trust gate: >=4 digits parsed, but <=6 (loop signature: 7+ alternating digits)
    whisper_ok = 4 <= len(wdigits) <= 6

    per_pos = []
    for i in range(4):
        if i in anchors:
            word, conf = anchors[i]
            per_pos.append({'pos': i+1, 'digit': MAP[word], 'source': 'vosk', 'word': word, 'conf': conf})
        elif whisper_ok:
            per_pos.append({'pos': i+1, 'digit': wdigits[i], 'source': 'whisper', 'raw': wtxt})
        else:
            word, scores = ensemble_position(src, i, spec_bank, dtw_bank)
            per_pos.append({'pos': i+1, 'digit': MAP.get(word), 'source': 'ensemble', 'word': word, 'scores': scores})

    answer = ''.join(p['digit'] for p in per_pos)
    print(json.dumps({'track': os.path.basename(src), 'digits': answer,
                      'whisper_raw': wtxt, 'whisper_digits': wdigits, 'whisper_trusted': whisper_ok,
                      'vosk_words': [(round(w['start'],2), round(w['end'],2), w['word'], round(w.get('conf',0),2)) for w in words],
                      'per_position': per_pos}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
