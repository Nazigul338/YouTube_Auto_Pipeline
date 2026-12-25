# Toon стили: калың контурлуу 2D каармандар + жумшак 3D шаарча (сыноо, 2026-12-25)

Абалы: 34 секунддук сыноо гана. Толук видеого өтүү колдонуучунун чечимин күтөт.

1. Папкага `stickman-films` скиллинин `assets/engine/three.min.js` файлын көчүр.
2. `node bgs.js` → фондор `bg_*.png` (A көчө, B дүкөн, D жер, F жол, G кең көчө, P/Pc аянт).
3. Үндөр: `stickman_tts/toon_test/` (Gemini TTS) → `voice/<id>.mp3`, `script.json`; `python timing.py`.
4. `node render.js sheet` → алдын ала көрүү `p/`; `node render.js full` → кадрлар `f/`; `python sound.py` → `mix.wav`, `.srt`.
5. ffmpeg менен бириктирүү (30 fps, loudnorm −15).

`rig.js`: `char(каарман, {lid, px, py, brow, ba, mouth, yaw, tilt, armL:[x,y,'open|point|fist'], armR, legs, medal, sweat, back})`.
`film.js`: `SHOTS`: ар кадр `{a: башталышы, bg, z: камера, draw(t)}`; убакыт үндөн алынат.
Музыка менен эффекттер `sound.py`де синтезделет (бөтөн материал жок).
