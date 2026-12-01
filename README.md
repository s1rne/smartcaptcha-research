# smartcaptcha-research

Полный реверс Yandex SmartCaptcha: протокол, фингерпринт, PoW, аудиокапча и
консенсусный решатель (Vosk + Whisper + spectral/DTW), который разгадывает
голосовой челлендж без человека. Три серверно-подтверждённых автономных
решения: 5745, 9253, 8264.

## Что здесь

```
article/    черновик статьи для Хабра
journal/    журнал экспериментов по дням (6 записей)
scripts/    решатели и сборщики шаблонов
data/       треки, ответы сервера /check, payload'ы, банки шаблонов
assets/     скриншоты и спектрограммы
```

## Быстрый старт (решить аудиокапчу)

```bash
# 1. Зависимости
pip install vosk numpy
brew install ffmpeg whisper-cli   # whisper.cpp с large-v3-turbo

# 2. Модели
# Vosk:  https://alphacephei.com/vosk/models -> vosk-model-small-ru-0.22 -> ~/.cache/
# Whisper: ggml-large-v3-turbo.bin -> ~/.whisper-models/

# 3. Решить трек
python3 scripts/solve_voice_final.py data/s2-voice15.mp3
# -> {"digits": "5745", ...}
```

## Ключевые находки

- Сеть капчи живёт в скрытом `backend.<hash>.html` iframe, перехватчики на
  видимом фрейме слепы.
- `POST /check` тащит: PoW (hashcash, complexity=10), canvas-фингерпринт
  `picasso`, поведение `tdata`, зашифрованный фингерпринт `rdata` (104 поля,
  сборщик `PGreed`).
- Аудио-трек: 8 kHz mono MP3, статичное интро (`static/intro-ru.mp3`, общий
  для всех), 4 искажённые цифры, финальный бип. Подписанный `voiceSrc`
  умирает за ~1–2 минуты.
- STT из коробки не работает (галлюцинации Whisper, петли декодера), поэтому
  консенсус: Vosk-якоря по временным слотам -> Whisper с гейтом 4-6 цифр ->
  spectral+MFCC/DTW ensemble.

Подробности: `article/habr-smartcaptcha.md` и `journal/`.
