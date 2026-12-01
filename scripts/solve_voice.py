#!/usr/bin/env python3
"""Autonomous SmartCaptcha voice challenge solver (offline part).

Input: path to challenge mp3 (already downloaded via img.smartcaptcha.../voice?key=).
Pipeline:
  1. Vosk with 10-digit grammar → words with conf (seed decisions).
  2. Mean-spectrum classifier vs spectral-templates bank (1-cos).
  3. MFCC+DTW classifier vs digit-templates bank.
  4. Position priors: pos1~4.9-6.0s, pos2~5.5-7.0s, pos3~7.2-8.7s, pos4~8.6-10.1s.
  5. Consensus vote per position → 4 digits.
Output: JSON {digits: "XXXX", details: {...}}
"""
import subprocess, json, wave, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
SR = 16000
NFFT = 1024
HOP = 256
MODEL = os.path.expanduser('~/.cache/vosk-model-small-ru-0.22')
DIGITS = ['один','два','три','четыре','пять','шесть','семь','восемь','девять','ноль']
GRAMMAR = json.dumps(DIGITS + ['[unk]'], ensure_ascii=False)
MAP = {'один':'1','два':'2','три':'3','четыре':'4','пять':'5','шесть':'6','семь':'7','восемь':'8','девять':'9','ноль':'0'}

POSITIONS = [(4.85,5.8),(5.4,7.0),(7.2,8.7),(8.6,10.1)]

def load_f32(src, ss, to):
    p = subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-ss',str(ss),'-to',str(to),
                        '-ar',str(SR),'-ac','1','-f','f32le','pipe:1'], capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32)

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
    def h2m(f): return 2595*np.log10(1+f/700)
    def m2h(m): return 700*(10**(m/2595)-1)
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

def vosk_words(path):
    from vosk import Model, KaldiRecognizer
    model = Model(MODEL)
    wav = '/tmp/_solver_in.wav'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',path,'-ar',str(SR),'-ac','1',wav], check=True)
    wf = wave.open(wav,'rb'); rec = KaldiRecognizer(model, SR, GRAMMAR); rec.SetWords(True)
    words = []
    while True:
        d = wf.readframes(8000)
        if not d: break
        if rec.AcceptWaveform(d):
            words += json.loads(rec.Result()).get('result', [])
    words += json.loads(rec.FinalResult()).get('result', [])
    return [w for w in words if 4.5 < w['start'] < 10.5 and w['word'] in DIGITS]

def main():
    src = sys.argv[1]
    from vosk import Model, KaldiRecognizer  # noqa
    spec_bank = json.load(open(os.path.join(DATA, 'spectral-templates.json')))
    dtw_bank = json.load(open(os.path.join(DATA, 'digit-templates-mfcc13.json')))
    words = vosk_words(src)
    details = {'vosk': [(round(w['start'],2), round(w['end'],2), w['word'], round(w.get('conf',0),2)) for w in words], 'positions': []}
    result = []
    for idx, (a, b) in enumerate(POSITIONS):
        x = load_f32(src, a, b)
        q_spec = mean_spectrum(x)
        q_mfcc = mfcc(x)
        scores = {}
        for word in DIGITS:
            sc = 0.0; n = 0
            # spectral
            ts = spec_bank.get(word, [])
            if ts and q_spec is not None:
                dspec = min(1 - float(q_spec@np.array(t)/(np.linalg.norm(q_spec)*np.linalg.norm(t)+1e-9)) for t in ts)
                sc += dspec; n += 1
            # dtw
            tt = dtw_bank.get(word, [])
            if tt and q_mfcc is not None:
                ddtw = min(dtw(q_mfcc, np.array(t)) for t in tt)
                sc += ddtw; n += 1
            if n:
                scores[word] = sc / n
        # vosk override: word inside window with conf >= 0.9 wins
        vosk_hit = None
        for (ws, we, ww, wc) in details['vosk']:
            if wc >= 0.9 and a - 0.15 <= ws and we <= b + 0.15:
                vosk_hit = ww; break
        if vosk_hit:
            best, score = vosk_hit, 0.0
            source = 'vosk'
        else:
            best = min(scores, key=scores.get)
            score = scores[best]
            source = 'ensemble'
        result.append(MAP[best])
        details['positions'].append({'window': [a,b], 'best': best, 'digit': MAP[best], 'source': source,
                                     'scores': {k: round(v,3) for k,v in sorted(scores.items(), key=lambda kv: kv[1])[:4]}})
    answer = ''.join(result)
    print(json.dumps({'digits': answer, 'details': details}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
