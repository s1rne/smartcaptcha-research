# 2026-11-30 — Автономное решение №3 (voice31 → 8264, status ok) + хвосты

## Событие
- Пользователь слал «3467» (оказалось — случайно, не ответ). Пока он был занят, цикл доведён до конца.
- Новый челлендж после switch-to-audio: ключ `00ZVwOLsF2SLQ4RdwgRWUe8P23aac801`.
- Трек скачан как `data/s2-voice31.mp3` (47 877 байт, 8 kHz mono MP3).
- Консенсус `solve_voice_final.py` → **8264**: whisper(8) / whisper(2) / vosk «шесть» conf≈1.0 / whisper(4). Whisper raw: «восемь два шесть четыре пять» (5 токенов, гейт 4–6 пропустил; лишняя «пять» в хвосте тихая).
- Ответ введён через React-рецепт (valueTracker + prototype setter + beforeinput/input + pointerdown/up на «Отправить») → `/check` → **status: ok + spravka** (`t=1796075803; i=<ip>; D=...`).
- Файл: `data/s2-check126-8264-resp.json`. **Счёт автономных серверно-подтверждённых решений: 3/3 (5745, 9253, 8264).**

## Наблюдения после успеха (не изученные ранее углы)
1. **`resources` живёт после ok**: fiber-ноде с `resources.voiceSrc` остаётся в дереве, `voiceSrc` не ротируется — ключ задачи тот же. Но URL уже протух (TTL ~1–2 мин): `GET voice?key=00ZVwOLs...` → 404 (в т.ч. через 3 повторных poll'а).
2. **Кнопка «Обновить» после успеха не работает**: pointerdown/up (корректная React-Aria последовательность) не порождает ни `/check`, ни нового `resources` — fiber-поиск находит единственный старый `resources`. Пока диалог не закрыт, refresh деградирует в no-op (в image-режиме до успеха он работал).
3. **`introSrc` — статика**: `load-captcha-voiceintro` → `https://img.smartcaptcha.yandexcloud.net/static/intro-ru.mp3` (44.1 kHz, 128 kbps, 4.85 с, mono). Скачан как `data/intro-ru.mp3`. Подтверждает: интро не генерируется под задачу, все вариативности — в голосовом сегменте 4.5–11.8 с.
4. **`pow.prefix` — hex-кодированная ASCII-строка**: `743D...` → `t=1796075730;p=7bd9e383-de9105e6-9f6cf6ce-371ad295;c=10;d=0453FE55C6F04184A71E8000AAC9D522;` (подтверждает схему из `2026-11-30-reverse.md`).
5. **`__respLog` видит только `/check`**: load-captcha-voice/voiceintro идёт мимо backend-iframe fetch-патча (media-элемент в advanced-iframe). Отсюда же раньше был вывод про CORS: у этих эндпоинтов нет CORS-заголовков, качается только как `<audio src>` или напрямую.
6. **Вторая вкладка demo (cb03a2)**: чистая, `/check` в логе нет, никто не слушал. Табы: `be4b75` (рабочая сессия), `cb03a2` (фоновая).

## Статус
- Все эксперименты закрыты. Переход к черновику статьи для Хабра (`article/habr-smartcaptcha.md`).
