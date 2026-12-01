#!/usr/bin/env python3
"""Build spectral template bank for SmartCaptcha digit recognition.

Scans all downloaded challenge tracks (data/*.mp3), runs Vosk with the 10-digit
grammar, keeps words with conf >= threshold, and stores the mean normalized FFT
spectrum of each word window. Later used by solve pipeline (1-cos classifier).
"""
import subprocess, json, wave, os, sys, glob
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
OUT = os.path.join(DATA_DIR, 'spectral-templates.json')
CONF_MIN = 0.9
MODEL = os.path.expanduser('~/.cache/vosk-model-small-ru-0.22')
SR = 16000
NFFT = 1024
HOP = 256

GRAMMAR = json.dumps(['один','два','три','четыре','пять','шесть','семь','восемь','девять','ноль','[unk]'], ensure_ascii=False)

def load_f32(src, ss=None, to=None):
    cmd = ['ffmpeg','-y','-loglevel','error','-i',src]
    if ss is not None: cmd += ['-ss',str(ss)]
    if to is not None: cmd += ['-to',str(to)]
    cmd += ['-ar',str(SR),'-ac','1','-f','f32le','pipe:1']
    p = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32)

def mean_spectrum(x):
    w = np.hanning(NFFT)
    fr = np.array([x[i:i+NFFT]*w for i in range(0, max(1, len(x)-NFFT), HOP)])
    if len(fr) == 0:
        return None
    m = np.abs(np.fft.rfft(fr, axis=1)).mean(axis=0)
    return m / (np.linalg.norm(m) + 1e-9)

def vosk_words(path):
    from vosk import Model, KaldiRecognizer
    model = Model(MODEL)
    wav = '/tmp/_bank_in.wav'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',path,'-ar',str(SR),'-ac','1',wav], check=True)
    wf = wave.open(wav,'rb'); rec = KaldiRecognizer(model, SR, GRAMMAR); rec.SetWords(True)
    words = []
    while True:
        d = wf.readframes(8000)
        if not d: break
        if rec.AcceptWaveform(d):
            words += json.loads(rec.Result()).get('result', [])
    words += json.loads(rec.FinalResult()).get('result', [])
    return words

def main():
    import numpy as np
    from vosk import Model, KaldiRecognizer  # noqa: F401
    bank = {}
    tracks = sorted(glob.glob(os.path.join(DATA_DIR, '*.mp3')))
    for p in tracks:
        if os.path.getsize(p) < 1000:
            continue
        for w in vosk_words(p):
            word = w['word']
            if word in ['один','два','три','четыре','пять','шесть','семь','восемь','девять','ноль'] and w.get('conf',0) >= CONF_MIN:
                x = load_f32(p, max(0, w['start']-0.03), w['end']+0.03)
                s = mean_spectrum(x)
                if s is not None:
                    bank.setdefault(word, []).append(s.tolist())
        print(f'{os.path.basename(p)}: bank={ {k:len(v) for k,v in bank.items()} }', file=sys.stderr)
    json.dump(bank, open(OUT,'w'), ensure_ascii=False)
    print('saved', OUT, {k:len(v) for k,v in bank.items()})

def mfcc(x, nfft=512, hop=160, nmfcc=13):
    w = np.hanning(nfft)
    fr = np.array([x[i:i+nfft]*w for i in range(0, max(1, len(x)-nfft), hop)])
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

def main_mfcc():
    import numpy as np
    mbank = {}
    tracks = sorted(glob.glob(os.path.join(DATA_DIR, '*.mp3')))
    for p in tracks:
        if os.path.getsize(p) < 1000:
            continue
        for w in vosk_words(p):
            word = w['word']
            if word in ['один','два','три','четыре','пять','шесть','семь','восемь','девять','ноль'] and w.get('conf',0) >= CONF_MIN:
                x = load_f32(p, max(0, w['start']-0.03), w['end']+0.03)
                f = mfcc(x)
                if f is not None:
                    mbank.setdefault(word, []).append(f.tolist())
    out = os.path.join(DATA_DIR, 'digit-templates-mfcc13.json')
    json.dump(mbank, open(out,'w'), ensure_ascii=False)
    print('saved', out, {k:len(v) for k,v in mbank.items()})

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'mfcc':
        main_mfcc()
    else:
        main()
