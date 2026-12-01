# 2026-12-01 — Консенсус-решатель v2 (Vosk + Whisper + spectral/DTW) — финальный прогон

## Контекст
- Продолжение `2026-11-30-audio-v18-v26.md`: после автономного решения v26 (9253 → status ok) собран финальный консенсус-движок и прогнан по всем 26 сохранённым трекам.
- Цель: reproduce оба серверно подтверждённых эталона и получить статистику по источникам решений.

## Архитектура `scripts/solve_voice_final.py`
Консенсус по позициям (slots: 4.85–5.8 / 5.4–7.0 / 7.2–8.7 / 8.6–10.1):
1. **Vosk anchor** (conf ≥ 0.9, слово целиком внутри окна) → безусловно выигрывает.
2. **Whisper full-segment** (4.5–11.8с, +8dB, prompt цифр, temp 0.2) → доверять только если распарсено 4–6 цифр (≥7 = петля-галлюцинация, <4 = недобор).
3. **Ensemble** (mean-spectrum cosine + MFCC(13)+DTW по банкам шаблонов) → fallback.

## Банки шаблонов
- `data/spectral-templates.json` — 513-бин mean-FFT спектры, собраны из conf=1.0 слов всех треков (`scripts/build_spectral_templates.py`). Полнота: нет только «ноль» (не встретился ни разу).
- `data/digit-templates-mfcc13.json` — MFCC-матрицы той же геометрии, что считает решатель (13 коэфф.). Старый `digit-templates.json` (40 коэфф.) несовместим, оставлен как артефакт.

## Валидация на эталонах
| Трек | Эталон (сервер ok) | Консенсус | Вердикт |
|---|---|---|---|
| s2-voice15/12/s2-audio-solved (один md5) | **5745** | **5745** | ✓ точное воспроизведение |
| s2-voice26 | **9253** | **9253** | ✓ точное воспроизведение |

Раскладка источников для 5745: whisper→whisper→vosk→vosk; для 9253: ensemble→vosk→vosk→vosk. Движки дополняют друг друга: у v26 whisper fell into per-window «и», но гейт (1 цифра < 4) корректно отправил на ensemble/vosk.

## Полный прогон (26 треков, `data/solver-sweep-final.json`)
| Трек | Консенсус | Whisper-trusted | Источники |
|---|---|---|---|
| voice-challenge (v1) | **3812** | ✓ | whisper/vosk/w/w |
| voice2 | 3567 | ✓ | w×4 |
| voice3 | **2219** | ✗ | vosk/vosk/ens/vosk |
| voice4 | 7681 (юзер: 7686) | ✗ | vosk×3/ens |
| voice5 | **1198** | ✗ | vosk/vosk/ens/vosk |
| voice6 | 1588 (юзер: 1518) | ✓ | w/w/w/vosk |
| voice7 | 8288 | ✗ | ens×4 |
| voice8 | 5678 | ✓ | w×4 |
| voice9 | 2487 | ✗ | ens×3/vosk |
| voice10 | 8897 | ✗ | ens/ens/vosk/ens |
| voice11 | 8898 | ✗ | ens×4 |
| voice12=15 | **5745** | ✓ | w/w/vosk/vosk |
| voice16 | 5887 (v16-loop) | ✗ | ens/ens/vosk/ens |
| voice17 | 6062 | ✓ | w/vosk/w/vosk |
| voice18 | 8558 | ✗ | ens/ens/vosk/ens |
| voice19 | 4569 | ✓ | w×4 |
| voice20 | 7412 | ✗ | ens/ens/vosk/ens |
| voice21 | 8976 | ✓ | w/w/vosk/vosk |
| voice22 | 9759 | ✗ | ens×4 |
| voice23 | 6689 (solve был 6657→failed) | ✗ | vosk/vosk/ens/ens |
| voice24 | 2215 | ✗ | vosk/vosk/ens/vosk |
| voice25 | 8438 | ✗ | ens/ens/vosk/ens |
| voice26 | **9253** | ✗ | ens/vosk/vosk/vosk |
| audio-v16 | 5887 | ✗ | ens/ens/vosk/ens |
| audio-solved-5745 | **5745** | ✓ | w/w/vosk/vosk |

## Открытия прогонa
1. **v1 разгадан**: первый трек юзера был «три восемь один два» → **3812**. Юзер ответил 812 (пропустил «три» с первого раза) → failed. Теперь трек расшифрован постфактум.
2. **Гейт на петли whisper**: паттерн «один девять восемь девять восемь девять…» (v16) режется правилом ≤6 цифр — без него консенсус заимел бы фейковую позицию 2=9.
3. **Дубликат треков**: voice12 = voice15 = audio-solved-5745 (md5 14e590e9…) — челленджи переигрываются тем же ключом до ротации.
4. **Ноль не встретился ни в одном из 26 треков** — либо редкий, либо распределение скошено. Для банка шаблонов ноль придётся добывать из будущих сессий.
5. Детерминизм: whisper temp=0.2 детерминирован (3 прогона v16 → одинаковый вывод).

## Оценка точности (по сравнимым эталонам)
- Серверно-подтверждённые: 2/2 (100%).
- Ответы юзера (unconfirmed server-side): 2219 ✓, 1198 ✓, 7681≈7686 (1 позиция), 1588≈1518 (1 позиция).
- Общая консервативная оценка: ~80–90% позиций верно, ошибки концентрируются в паре «семь/девять» и «пять/восемь» (формантно близки в искажённом 8kHz).

## Скрипты
- `scripts/build_spectral_templates.py` — сборка spectral + mfcc13 банков (режимы: default / `mfcc`).
- `scripts/solve_voice.py` — старый чистый ensemble (без whisper/vosk-гейтов).
- `scripts/whisper_probe.py` — whisper full/per-window probe.
- `scripts/solve_voice_final.py` — финальный консенсус (главный вход: `python3 scripts/solve_voice_final.py track.mp3`).
