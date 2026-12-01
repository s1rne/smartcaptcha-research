#!/usr/bin/env python3
"""Генерация диаграмм для статьи: lifecycle, track timeline, consensus."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets')
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Helvetica Neue', 'Arial', 'SF Pro Text', 'DejaVu Sans'],
    'text.color': '#dbe7f4',
    'axes.edgecolor': '#23374f',
})

BG = '#0d1522'
PANEL = '#131e30'
BORDER = '#2b405e'
ACCENT = '#2ee6a8'
YANDEX_RED = '#fc3f1d'
DIM = '#9db8d4'
ARROW = '#5b7ba0'

def rounded_box(ax, x, y, w, h, text, fc=PANEL, ec=BORDER, fs=11, tc=None, lw=1.4, bold=False):
    box = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.012,rounding_size=0.018',
                         fc=fc, ec=ec, lw=lw, zorder=2)
    ax.add_patch(box)
    ax.text(x + w/2, y + h/2, text, ha='center', va='center', fontsize=fs,
            color=tc or '#dbe7f4', zorder=3,
            fontweight='bold' if bold else 'normal', linespacing=1.45)

def arrow(ax, x1, y1, x2, y2, color=ARROW, lw=1.6, style='-|>', ms=16, conn=None):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=ms,
                        color=color, lw=lw, zorder=1, connectionstyle=conn or 'arc3,rad=0')
    ax.add_patch(a)

# ============ 1. LIFECYCLE ============
fig, ax = plt.subplots(figsize=(13.4, 7.2), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis('off')

ax.text(5, 9.55, 'Жизненный цикл сессии Yandex SmartCaptcha', ha='center',
        fontsize=16, fontweight='bold', color='#eef5fd')

# колонки
ax.text(1.55, 8.9, 'браузер', ha='center', fontsize=11, color=DIM, style='italic')
ax.text(5.0, 8.9, 'backend-iframe', ha='center', fontsize=11, color=DIM, style='italic')
ax.text(8.45, 8.9, 'сервер Яндекса', ha='center', fontsize=11, color=DIM, style='italic')

# строка 1: загрузка + первый check + pow
rounded_box(ax, 0.3, 7.5, 2.5, 0.95, 'загрузка страницы\n(captcha.js)', fs=10.5)
rounded_box(ax, 3.75, 7.5, 2.5, 0.95, 'POST /check\n(sitekey)', fs=10.5, ec=ACCENT)
rounded_box(ax, 7.2, 7.5, 2.5, 0.95, 'конфиг + PoW-задание\nprefix, complexity=10', fs=10.5)
arrow(ax, 2.85, 7.97, 3.7, 7.97)
arrow(ax, 6.3, 7.97, 7.15, 7.97)

# строка 2: worker
rounded_box(ax, 3.75, 5.95, 2.5, 0.95, 'Web Worker ищет nonce\nsha256, ~1/1024', fs=10.5, fc='#16233a')
arrow(ax, 5.0, 7.45, 5.0, 6.95, style='-|>')

# строка 3: клик
rounded_box(ax, 0.3, 4.4, 2.5, 0.95, 'клик «Я не робот»', fs=10.5, bold=True)
rounded_box(ax, 3.75, 4.4, 2.5, 0.95, 'POST /check\npow+picasso+rdata+tdata', fs=10.5, ec=ACCENT)
arrow(ax, 2.85, 4.87, 3.7, 4.87)
arrow(ax, 5.0, 5.9, 5.0, 5.4, conn='arc3,rad=0.0')

# строка 4: решение сервера
rounded_box(ax, 7.2, 4.4, 2.5, 0.95, 'ok? → токен spravka\nнет → задание', fs=10.5,
            tc=None)
arrow(ax, 6.3, 4.87, 7.15, 4.87)

# ветка аудио
rounded_box(ax, 0.3, 2.85, 2.5, 0.95, 'переключение\nна звук', fs=10.5)
arrow(ax, 1.55, 4.35, 1.55, 3.85)
rounded_box(ax, 3.75, 2.85, 2.5, 0.95, 'React fiber:\nresources.voiceSrc', fs=10.5, ec=YANDEX_RED, tc='#ffb4a4')
arrow(ax, 2.85, 3.32, 3.7, 3.32)
rounded_box(ax, 7.2, 2.85, 2.5, 0.95, '302 → voice?key=...\nTTL 1–2 минуты', fs=10.5)
arrow(ax, 6.3, 3.32, 7.15, 3.32)

# решение капчи
rounded_box(ax, 0.3, 1.3, 2.5, 0.95, 'Vosk + Whisper\n+ ensemble', fs=10.5, ec=ACCENT, tc=ACCENT, bold=True)
rounded_box(ax, 3.75, 1.3, 2.5, 0.95, 'POST /check\nrep=4 цифры', fs=10.5, ec=ACCENT)
arrow(ax, 2.85, 1.77, 3.7, 1.77)
arrow(ax, 1.55, 2.8, 1.55, 2.3)
rounded_box(ax, 7.2, 1.3, 2.5, 0.95, 'ok → spravka\nнет → новый ключ', fs=10.5)
arrow(ax, 6.3, 1.77, 7.15, 1.77)

# финал
rounded_box(ax, 3.4, 0.15, 3.2, 0.7, 'токен в hidden-поле → /validate (5 мин, одноразовый)', fs=10, fc='#16233a')
arrow(ax, 8.45, 1.25, 6.65, 0.62, conn='arc3,rad=-0.25')

fig.savefig(os.path.join(OUT, 'diagram-lifecycle.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.25)
plt.close(fig)

# ============ 2. TRACK TIMELINE ============
fig, ax = plt.subplots(figsize=(13.4, 4.4), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.set_xlim(0, 11.5); ax.set_ylim(0, 5); ax.axis('off')

ax.text(5.75, 4.55, 'Структура аудиотрека (11 секунд, 8 kHz mono MP3)', ha='center',
        fontsize=15, fontweight='bold', color='#eef5fd')

# полоса трека
y, h = 2.3, 0.85
segments = [
    (0.4, 4.1, '#1b2c46', 'интро\n(статично у всех)'),
    (4.5, 5.7, '#23374f', 'четыре цифры\n(вариативная часть, вся защита здесь)'),
    (10.2, 0.8, '#1b2c46', 'бип'),
]
for x, w, c, t in segments:
    box = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.01,rounding_size=0.02',
                         fc=c, ec=BORDER, lw=1.4, zorder=2)
    ax.add_patch(box)
    ax.text(x + w/2, y + h/2, t, ha='center', va='center', fontsize=10.5, color='#dbe7f4', zorder=3)

# бипы на интро
for bx in (1.64, 2.64, 3.64):
    ax.plot([bx, bx], [y, y+h], color=ACCENT, lw=2.2, zorder=4)
    ax.text(bx, y+h+0.14, f'{bx:.2f}s', ha='center', fontsize=9.5, color=ACCENT)
ax.text(10.6, y+h+0.14, '1000Hz', ha='center', fontsize=9.5, color=ACCENT)
ax.text(2.64, y-0.28, 'бипы 995/995/1005 Гц', ha='center', fontsize=10, color=DIM)

# цифры
for i, cx in enumerate((5.15, 6.5, 7.85, 9.2), 1):
    ax.text(cx, y+h/2, f'цифра{i}', ha='center', va='center', fontsize=11,
            color='#ffb4a4', fontweight='bold', zorder=5)

# шкала времени
ax.annotate('', xy=(11.1, 1.55), xytext=(0.4, 1.55), arrowprops=dict(arrowstyle='-|>', color=ARROW, lw=1.4))
for t in (0, 4.5, 11):
    ax.plot([0.4+t*(10.7/11)]*2, [1.48, 1.62], color=ARROW, lw=1.4)
    ax.text(0.4+t*(10.7/11), 1.18, f'{t}s', ha='center', fontsize=10, color=DIM)

fig.savefig(os.path.join(OUT, 'diagram-track.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.25)
plt.close(fig)

# ============ 3. CONSENSUS ============
fig, ax = plt.subplots(figsize=(13.4, 6.4), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.set_xlim(0, 12); ax.set_ylim(0, 10); ax.axis('off')

ax.text(6, 9.4, 'Консенсус по слоту: три движка, один приоритет', ha='center',
        fontsize=16, fontweight='bold', color='#eef5fd')

rounded_box(ax, 4.6, 7.6, 2.8, 1.0, 'слот трека\n(четыре временных окна)', fs=11.5, bold=True)

engines = [
    (0.5, 'Vosk small-ru', 'грамматика 10 цифр\nconf ≥ 0.9, якорь слота', ACCENT),
    (4.6, 'Whisper large-v3-turbo', 'всё речевое окно, +8 дБ\nгейт: ровно 4–6 цифр', '#ffd166'),
    (8.7, 'Ensemble', 'спектр (513 FFT) +\nMFCC(13) + DTW шаблоны', '#8ab8ff'),
]
for x, title, body, c in engines:
    box = FancyBboxPatch((x, 5.0), 2.8, 1.7, boxstyle='round,pad=0.014,rounding_size=0.02',
                         fc='#131e30', ec=c, lw=1.8, zorder=2)
    ax.add_patch(box)
    ax.text(x+1.4, 6.28, title, ha='center', fontsize=11.5, color=c, fontweight='bold', zorder=3)
    ax.text(x+1.4, 5.6, body, ha='center', va='center', fontsize=9.8, color='#c6d6e8', zorder=3)
    arrow(ax, 6.0, 7.55, x+1.4, 6.75, conn='arc3,rad=0.12' if x != 4.6 else 'arc3,rad=0')

verdicts = [
    (0.5, 'попал в окно\n→ слот решён', ACCENT),
    (4.6, '4–6 цифр\n→ слот решён', '#ffd166'),
    (8.7, 'если оба молчат\n→ слот решён', '#8ab8ff'),
]
for x, t, c in verdicts:
    rounded_box(ax, x, 3.4, 2.8, 0.9, t, fs=10, ec=c, tc=c)
    arrow(ax, x+1.4, 4.95, x+1.4, 4.35)

rounded_box(ax, 2.6, 1.5, 6.8, 1.0, 'приоритет:  Vosk-якорь  >  Whisper  >  Ensemble',
            fs=13, fc='#16233a', ec=ACCENT, tc=ACCENT, bold=True)
for x in (1.9, 6.0, 10.1):
    arrow(ax, x, 3.35, 6.0, 2.55, conn='arc3,rad=0.15', color=ARROW)

fig.savefig(os.path.join(OUT, 'diagram-consensus.png'), facecolor=BG, bbox_inches='tight', pad_inches=0.25)
plt.close(fig)

print('done:', os.listdir(OUT))
