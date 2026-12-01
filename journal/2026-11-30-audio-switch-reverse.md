# 2026-11-30 (вечер) — Переключатель image↔voice: reverse события, новая сессия, споры движков

## Прорыв: как работает кнопка «Изменить тип задания» (data-testid=challenge-type)
- Кнопка — react-aria `usePress`: реагирует на **pointerdown+pointerup на одной кнопке**, `click`/`mousedown` не работают.
- Синтетический PointerEvent сработал только когда `pointerdown` И `pointerup` ушли в кнопку с валидным `pointerType: 'mouse'`, `button: 0`, `isPrimary: true`. Раньше `pointerup` уходил в `body` — react-aria это игнорирует.
- Результат: `AdvancedCaptcha_image` → `AdvancedCaptcha_audio`, лейбл «Прослушайте и введите четыре цифры».
- Внутри React-состояния объект `resources` содержит СРАЗУ ОБА варианта: `voiceSrc`, `introSrc`, `imageSrc`, `captchaKey`, `pow`. Переключение — чистый client-side flip `type: 'image'↔'voice'`, без сетевых запросов. Аудио-трек уже подписан вместе с картинкой!
- `voiceSrc` = `https://smartcaptcha.yandexcloud.net/load-captcha-voice?<b64>_<sig>`, внутри base64 — `https://img.smartcaptcha.yandexcloud.net/voice?key=<32hex>`. Трек качается `curl`-ом, TTL тот же (~минуты).

## Грабли React controlled input (углубление)
- Старый рецепт (setter + `Event('input')`) перестал работать в свежем билде: значение очищается сразу после события.
- Победивший рецепт: **InputEvent** (`beforeinput` + `input` с `data`, `inputType: 'insertText'`) + сброс `_valueTracker.setValue('')` перед каждым сеттером + все 4 символа ОДНИМ синхронным батчем. Асинхронная раскладка по буквам ломает состояние (React сбрасывает между буквами).
- Проверка, что React принял значение: `fiber.memoizedProps.name === 'rep'` → `props.value === '9488'`.
- Submit: полный pointer-секвенс на кнопке (pd → mousedown → pu → mouseup → click) или `btn.click()` — /check уходит с `rep=...` (подтверждено перехватом fetch в backend iframe).

## Сетевой след
- `/check` уходит из **backend.ff5afafffccba0db.html** iframe (не из advanced!). В advanced fetch-патч бесполезен.
- Тело: `rdata=..., key=..., pdata=..., picasso=..., sitekey, lang, test, webview, tdata=..., rep=<4 цифры>`.
- Ответ на неверный rep: `{"status":"failed","unique_key":...,"captcha":{"type":"image","key":...},"pow":{...}}` — челлендж РОТИРУЕТСЯ (новый captchaKey, type снова image).

## Новые треки и споры движков
- **voice27** (`00ZEtcqyk65BMnCTQz0ZOHd487e988c0`, s2-voice27.mp3): whisper-full «восемь девять восемь девять восемь девять» (петля 8989), ensemble+DTW+MFCC → 9488. Позиции 3-4 оба дали 8; pos1: спектр/DTW=9, whisper=8; pos2: DTW=четыре, whisper=9.
  - Cross-check: спектральный cosine pos1~pos2=0.971 (близки), но raw-waveform corr ~0 (слова разные).
  - Ответ 9488 → **failed**. Возможные истинные: 8989/9898/8488… Whisper-loop паттерн «8 9 8 9» выглядит как реальное ЧЕРЕДОВАНИЕ цифр в треке (как в v16: 1-9-8-9-8-9). Гипотеза: в треках реально бывают повторяющиеся цифры, и петля whisper — не всегда галлюцинация!
- **voice28** (`00ZadQ1MKnHBp0UqrwSP4Nas4c22583e`, s2-voice28.mp3): consensus **9168** (whisper = «Субтитры создавал DimaTorzok», ens: 9/1/vosk:6/8). Ответ 9168 → **failed**.
- Оба трека сохранены; после failed челлендж ротируется (type:image), voice-трек нового челленджа доступен через переключатель.

## Открытый вопрос
- Whisper-петли «X Y X Y X Y» на 8kHz-треках: галлюцинация ИЛИ реальные повторяющиеся цифры? Проверка: в v16 юзер слышал «один девять восемь девять восемь девять» = 1989(89) — 4-значный ответ мог быть 1989? или 1989 повторяется? В подтверждённых треках (5745, 9253) повторов цифр НЕ было. Возможно, анти-бот-механика специально вставляет повторы, а сервер ждёт первый burst каждой цифры? Требует экспериментов.

## Статус
- Автономный пайплайн работает end-to-end: переключение типа → извлечение voiceSrc → скачивание → консенсус → ввод → submit → парс ответа.
- 2 новых ответа failed (9488, 9168) — точность консенсуса на свежих треках ниже, чем на эталонах (нужно больше шаблонов, esp. для повторов).
