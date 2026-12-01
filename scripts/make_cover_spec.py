#!/usr/bin/env python3
"""Спектрограмма полного трека для обложки: без осей и подписей, только картинка."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
OUT = os.path.join(HERE, '..', 'assets')
SR, NFFT, HOP = 16000, 1024, 256

src = os.path.join(DATA, 's2-voice15.mp3')
p = subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-ar',str(SR),'-ac','1',
                    '-f','f32le','pipe:1'], capture_output=True, check=True)
x = np.frombuffer(p.stdout, dtype=np.float32)
w = np.hanning(NFFT)
idx = range(0, max(1, len(x)-NFFT), HOP)
fr = np.array([x[i:i+NFFT]*w for i in idx])
S = 20*np.log10(np.abs(np.fft.rfft(fr, axis=1)) + 1e-6)
dur = len(x)/SR

fig, ax = plt.subplots(figsize=(12.4, 3.4), dpi=200)
fig.patch.set_facecolor('#101a2c'); ax.set_facecolor('#101a2c')
ax.imshow(S, origin='lower', aspect='auto', cmap='magma',
          extent=[0, dur, 0, SR/2/1000], vmin=-95, vmax=-15)
ax.set_xticks([]); ax.set_yticks([])
for sp in ax.spines.values(): sp.set_visible(False)
fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
fig.savefig(os.path.join(OUT, 'cover-spec.png'), facecolor='#101a2c')
plt.close(fig)
print('ok', round(dur, 2), 's')
