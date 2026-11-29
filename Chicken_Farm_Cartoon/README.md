# Chicken Farm Cartoon (3D күлкүлүү Reels) — ӨЗҮНЧӨ долбоор

Кыргызча сүйлөгөн 3D-стилдеги мультфильм Reels: фермер Асан-байке, көз айнекчен Башкы тоок, таң калчаак Ак тоок.
YouTube (Motivation / True Crime / Tech History) жана poultry_ig_agent'ке **тийбейт** — алардын коду импорт аркылуу
окуу үчүн гана колдонулат (Cloudflare клиенти, Gemini TTS классы).

## Папкалар
characters/ (characters.json — каармандардын «паспорту») · character_references/ (эталон сүрөттөр, cutout) ·
scripts/ (эпизоддор) · voice/ · scenes/ (фондор, кадр планы) · music/ · subtitles/ · renders/ (логдор) · final/ (MP4)
· tools/ (assets.py, animate.py) · requests/ (`<ep>_images.go`, `<ep>_voice.go` → workflow).

## Куралдар жана чектөөлөр (2026-11-29 текшерилди — чынчыл абал)
| Курал | Абалы |
|---|---|
| Cloudflare Workers AI FLUX-1-schnell | ✅ акысыз күнүмдүк лимит ичинде (≈173 neuron/сүрөт, лимит ~10 000/күн) — каармандар, фондор |
| Gemini TTS (POULTRY_GEMINI_API_KEY) | ✅ акысыз; мүнөттүк квота → фразалар ортосунда 25 сек |
| Veo / Google Flow | ❌ ачкычта жок (тизмеде жок/404), Flow — колдонмо, API эмес; billing керек — колдонуучу уруксат берген эмес |
| Gemini/Imagen сүрөт | ❌ акысыз ачкычта 429 |
| ElevenLabs (MCP) | акысыз план, 10 000 кредит/ай; видео/lip-sync моделдери кредит жейт — уруксатсыз колдонулбайт |
| Lip-sync | акысыз чечим: аудио катуулугуна жараша ооз/тумшук кыймылы (2.5D «кукла» анимация, tools/animate.py) |
| FFmpeg | ✅ монтаж, субтитр, музыка |

## Иштетүү
1. `requests/ep001_images.go` жана `ep001_voice.go` push → workflow «🐔🎬 Chicken Farm Cartoon — ресурстар».
2. Эталон тандалып, cutout + ооз чекиттери `characters/rig.json`'го жазылат.
3. `python Chicken_Farm_Cartoon/tools/animate.py ep001` → `final/ep001.mp4`.
