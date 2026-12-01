#!/usr/bin/env python3
"""Vosk digit recognition with word-level timestamps on SmartCaptcha voice track."""
import json, sys, subprocess, os, wave

MODEL = os.path.expanduser('~/.cache/vosk-model-small-ru-0.22')
SRC = sys.argv[1] if len(sys.argv) > 1 else 'data/s2-audio-v16.mp3'

# convert to 16k mono wav
wav = '/tmp/vosk_in.wav'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', SRC, '-ar', '16000', '-ac', '1', wav], check=True)

# digit grammar
grammar = ['один','два','три','четыре','пять','шесть','семь','восемь','девять','ноль','[unk]']
g = json.dumps(grammar, ensure_ascii=False)

from vosk import Model, KaldiRecognizer
model = Model(MODEL)
wf = wave.open(wav, 'rb')
rec = KaldiRecognizer(model, 16000, g)
rec.SetWords(True)

results = []
while True:
    data = wf.readframes(4000)
    if len(data) == 0:
        break
    if rec.AcceptWaveform(data):
        results.append(json.loads(rec.Result()))
results.append(json.loads(rec.FinalResult()))

words = []
for r in results:
    for w in r.get('result', []):
        words.append((round(w['start'],2), round(w['end'],2), w['word'], round(w.get('conf',0),2)))

print(json.dumps({'words': words}, ensure_ascii=False, indent=1))
