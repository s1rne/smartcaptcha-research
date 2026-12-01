#!/usr/bin/env python3
"""Диаграммы v2 для статьи: чистые, без наложений, с подписями."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import os, subprocess, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets')
DATA = os.path.join(HERE, '..', 'data')
SR = 16000
NFFT = 1024
HOP = 256

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'DejaVu Sans'],
    'text.color': '#dbe7f4',
})

BG = '#0d1522'
PANEL = '#141f33'
BORDER = '#2b405e'
ACCENT = '#2ee6a8'
RED = '#ff8a70'
GOLD = '#ffd166'
BLUE = '#8ab8ff'
DIM = '#9db8d4'
ARROW = '#5b7ba0'

def rounded_box(ax, x, y, w, h, text, fc=PANEL, ec=BORDER, fs=11, tc=None, lw=1.4, bold=False):
    box = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.012,rounding_size=0.018',
                         fc=fc, ec=ec, lw=lw, zorder=2)
    ax.add_patch(box)
    ax.text(x + w/2, y + h/2, text, ha='center', va='center', fontsize=fs,
            color=tc or '#dbe7f4', zorder=3,
            fontweight='bold' if bold else 'normal', linespacing=1.5)

def arrow(ax, x1, y1, x2, y2, color=ARROW, lw=1.6, conn=None, ms=15):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=ms,
                        color=color, lw=lw, zorder=1, connectionstyle=conn or 'arc3,rad=0')
    ax.add_patch(a)

# ============ 1. LIFECYCLE ============
fig, ax = plt.subplots(figsize=(12.6, 5.6), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.set_xlim(0, 12); ax.set_ylim(0, 6.6); ax.axis('off')

ax.text(6, 6.25, 'Жизненный цикл сессии', ha='center', fontsize=15,
        fontweight='bold', color='#eef5fd')

# сетка: 3 колонки x 3 строки, никаких длинных стрелок
rows_y = [4.35, 2.55, 0.75]
ax.text(2.0, 5.75, 'БРАУЗЕР', ha='center', fontsize=10.5, color=DIM)
ax.text(6.0, 5.75, 'BACKEND-IFRAME', ha='center', fontsize=10.5, color=DIM)
ax.text(10.0, 5.75, 'СЕРВЕР', ha='center', fontsize=10.5, color=DIM)
# вертикальные разделители колонок (тонкие)
for x in (3.95, 7.95):
    ax.plot([x, x], [0.45, 5.55], color='#1c2c44', lw=1, zorder=0)

# row 1
rounded_box(ax, 0.6, rows_y[0], 2.8, 1.05, 'загрузка страницы\ncaptcha.js', fs=11)
rounded_box(ax, 4.6, rows_y[0], 2.8, 1.05, 'POST /check\n(sitekey)', fs=11, ec=ACCENT)
rounded_box(ax, 8.6, rows_y[0], 2.8, 1.05, 'конфиг + PoW-задание\nsha256, сложность 10', fs=11)
arrow(ax, 3.45, rows_y[0]+0.52, 4.55, rows_y[0]+0.52)
arrow(ax, 7.45, rows_y[0]+0.52, 8.55, rows_y[0]+0.52)

# row 2
rounded_box(ax, 0.6, rows_y[1], 2.8, 1.05, 'клик «Я не робот»\nи решение задания', fs=11, bold=True)
rounded_box(ax, 4.6, rows_y[1], 2.8, 1.05, 'POST /check\nPoW, фингерпринт,\nповедение', fs=10.5, ec=ACCENT)
rounded_box(ax, 8.6, rows_y[1], 2.8, 1.05, 'проверка →\nok, или задание', fs=11)
arrow(ax, 3.45, rows_y[1]+0.52, 4.55, rows_y[1]+0.52)
arrow(ax, 7.45, rows_y[1]+0.52, 8.55, rows_y[1]+0.52)

# row 3
rounded_box(ax, 0.6, rows_y[2], 2.8, 1.05, 'токен в форму\n(5 минут, одноразовый)', fs=10.5, tc=ACCENT, ec=ACCENT)
rounded_box(ax, 4.6, rows_y[2], 2.8, 1.05, 'ответ уходит как rep\n(например, 4 цифры)', fs=10.5, ec=ACCENT)
rounded_box(ax, 8.6, rows_y[2], 2.8, 1.05, 'ok → токен spravka\nнет → новый ключ', fs=10.5)
arrow(ax, 3.45, rows_y[2]+0.52, 4.55, rows_y[2]+0.52)
arrow(ax, 7.45, rows_y[2]+0.52, 8.55, rows_y[2]+0.52)

# вертикальные стрелки между строками (только в колонках браузера и сервера)
arrow(ax, 2.0, rows_y[0]-0.05, 2.0, rows_y[1]+1.1, ms=13)
arrow(ax, 10.0, rows_y[0]-0.05, 10.0, rows_y[1]+1.1, ms=13)
arrow(ax, 10.0, rows_y[1]-0.05, 10.0, rows_y[2]+1.1, ms=13)

fig.savefig(os.path.join(OUT, 'diagram-lifecycle.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.22)
plt.close(fig)

# ============ 2. TRACK TIMELIME ============
fig, ax = plt.subplots(figsize=(12.6, 3.6), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.set_xlim(0, 12.4); ax.set_ylim(0, 4.2); ax.axis('off')

y, h = 1.9, 1.0
# сегменты трека
seg1 = FancyBboxPatch((0.5, y), 3.6, h, boxstyle='round,pad=0.01,rounding_size=0.02',
                      fc='#1b2c46', ec=BORDER, lw=1.4, zorder=2)
seg2 = FancyBboxPatch((4.25, y), 6.4, h, boxstyle='round,pad=0.01,rounding_size=0.02',
                      fc='#22364e', ec=BORDER, lw=1.4, zorder=2)
seg3 = FancyBboxPatch((10.8, y), 1.1, h, boxstyle='round,pad=0.01,rounding_size=0.02',
                      fc='#1b2c46', ec=BORDER, lw=1.4, zorder=2)
for s in (seg1, seg2, seg3): ax.add_patch(s)

ax.text(2.3, y+h+0.62, 'интро — статично у всех', ha='center', fontsize=11.5, color=DIM)
ax.text(7.45, y+h+0.62, 'четыре цифры — здесь вся защита', ha='center', fontsize=11.5,
        color='#dbe7f4', fontweight='bold')
ax.text(11.35, y+h+0.62, 'бип', ha='center', fontsize=11.5, color=DIM)

# бипы-риски на интро
for bx, lbl in ((1.3, '995 Гц'), (2.3, '995 Гц'), (3.3, '1005 Гц')):
    ax.plot([bx, bx], [y+0.08, y+h-0.08], color=ACCENT, lw=2.4, zorder=4)
    ax.text(bx, y-0.26, lbl, ha='center', fontsize=9.5, color=ACCENT)

# цифры внутри второго сегмента
for i, cx in enumerate((5.0, 6.6, 8.2, 9.8), 1):
    ax.text(cx, y+h/2, f'{i}', ha='center', va='center', fontsize=15,
            color=RED, fontweight='bold', zorder=5)
ax.text(7.45, y-0.26, 'слоты 1–4, каждая искажена по-своему', ha='center', fontsize=9.5, color=DIM)

# шкала
ax.plot([0.5, 11.9], [y-0.75, y-0.75], color='#3a5273', lw=1.2)
for t, x in ((0, 0.5), (4.5, 4.25), (11, 11.9)):
    ax.plot([x, x], [y-0.83, y-0.67], color='#3a5273', lw=1.2)
    ax.text(x, y-1.12, f'{t} с', ha='center', fontsize=10, color=DIM)

fig.savefig(os.path.join(OUT, 'diagram-track.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.22)
plt.close(fig)

# ============ 3. CONSENSUS ============
fig, ax = plt.subplots(figsize=(12.6, 5.2), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.set_xlim(0, 12); ax.set_ylim(0, 6.6); ax.axis('off')

ax.text(6, 6.2, 'Кто решает слот: каскад с приоритетом', ha='center', fontsize=15,
        fontweight='bold', color='#eef5fd')

# вертикальный каскад: вопрос → да/нет
steps = [
    (4.85, 'Vosk: слово с conf ≥ 0.9 попало в своё окно?', ACCENT, 'да → этот слот решён Vosk'),
    (2.95, 'Whisper: на всём окне распарсилось 4–6 цифр?', GOLD, 'да → этот слот решён Whisper'),
    (1.05, 'Ensemble: спектр + MFCC/DTW выбирают ближайший шаблон', BLUE, 'слот решён Ensemble'),
]
for i, (yy, q, c, yes) in enumerate(steps):
    rounded_box(ax, 3.1, yy, 5.8, 0.95, q, fs=11.5, ec=c, tc=c, bold=(i == 0))
    # "да" вправо
    ax.text(9.15, yy+0.62, 'да', fontsize=10.5, color=c, fontweight='bold')
    ax.text(9.15, yy+0.28, yes.split('→ ')[1] if '→ ' in yes else yes, fontsize=10, color='#dbe7f4')
    if i < 2:
        ax.text(5.95, yy-0.32, 'нет', fontsize=10.5, color=DIM)
        arrow(ax, 6.0, yy-0.05, 6.0, steps[i+1][0]+1.0, ms=13)

fig.savefig(os.path.join(OUT, 'diagram-consensus.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.22)
plt.close(fig)

# ============ 4. Зум спектрограммы с разметкой ============
def load_spec(path, ss, to):
    p = subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',str(ss),'-i',path,'-t',str(to-ss),
                        '-ar',str(SR),'-ac','1','-f','f32le','pipe:1'], capture_output=True, check=True)
    x = np.frombuffer(p.stdout, dtype=np.float32)
    w = np.hanning(NFFT)
    idx = range(0, max(1, len(x)-NFFT), HOP)
    fr = np.array([x[i:i+NFFT]*w for i in idx])
    S = 20*np.log10(np.abs(np.fft.rfft(fr, axis=1)) + 1e-6)
    dur = len(x)/SR  # фактическая длительность декодированного куска
    return S.T, dur  # (freq, time)

def plot_spec(ax, S, vmin=-95, vmax=-15):
    im = ax.imshow(S, origin='lower', aspect='auto', cmap='magma',
                   extent=[0, S.shape[1]*HOP/SR, 0, SR/2/1000], vmin=vmin, vmax=vmax)
    ax.set_xlabel('время, с', fontsize=11, color=DIM)
    ax.set_ylabel('частота, кГц', fontsize=11, color=DIM)
    ax.tick_params(colors=DIM, labelsize=10)
    for sp in ax.spines.values(): sp.set_color(BORDER)
    return im

src15 = os.path.join(DATA, 's2-voice15.mp3')
# полный трек
S_full, dur_full = load_spec(src15, 0, 11.5)
fig, ax = plt.subplots(figsize=(12.6, 4.2), dpi=200)
fig.patch.set_facecolor(BG)
im = ax.imshow(S_full, origin='lower', aspect='auto', cmap='magma',
               extent=[0, dur_full, 0, SR/2/1000], vmin=-95, vmax=-15)
ax.set_xlabel('время, с', fontsize=11, color=DIM)
ax.set_ylabel('частота, кГц', fontsize=11, color=DIM)
ax.tick_params(colors=DIM, labelsize=10)
for sp in ax.spines.values(): sp.set_color(BORDER)
# разметка позиций
for t in (1.64, 2.64, 3.64):
    ax.axvline(t, color=ACCENT, lw=1.4, ls='--', alpha=0.85)
slots = [(4.85, 5.8), (5.4, 7.0), (7.2, 8.7), (8.6, 10.1)]
for i, (a, b) in enumerate(slots, 1):
    ax.axvspan(a, b, color=RED, alpha=0.10)
    ax.text((a+b)/2, 7.55, f'{i}', ha='center', fontsize=13, color=RED, fontweight='bold')
ax.text(2.64, 7.55, 'интро', ha='center', fontsize=11, color=ACCENT)
fig.tight_layout()
fig.savefig(os.path.join(OUT, 'spec-annotated.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.2)
plt.close(fig)

# зум на слоты 3-4 (7.0-10.4 c) — видно дробление
S_zoom, dur_zoom = load_spec(src15, 7.0, 10.4)
fig, ax = plt.subplots(figsize=(12.6, 4.6), dpi=200)
fig.patch.set_facecolor(BG)
im = ax.imshow(S_zoom, origin='lower', aspect='auto', cmap='magma',
               extent=[7.0, 7.0+dur_zoom, 0, SR/2/1000], vmin=-95, vmax=-15)
ax.set_xlabel('время, с', fontsize=11, color=DIM)
ax.set_ylabel('частота, кГц', fontsize=11, color=DIM)
ax.tick_params(colors=DIM, labelsize=10)
for sp in ax.spines.values(): sp.set_color(BORDER)
for a, lbl in ((7.2, 'слот 3'), (8.6, 'слот 4')):
    ax.axvline(a, color=ACCENT, lw=1.5, ls='--')
    ax.text(a+0.05, 7.4, lbl, fontsize=11, color=ACCENT, fontweight='bold')
fig.tight_layout()
fig.savefig(os.path.join(OUT, 'spec-zoom-slots.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.2)
plt.close(fig)

print('ok')
