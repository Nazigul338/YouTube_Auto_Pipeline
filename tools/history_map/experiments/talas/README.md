# Talas 751 — 60 s map + 2D/3D test
1. Narration: history_map_tts.yml (voice Rasalgethi) with script.txt → tts/Rasalgethi.mp3
2. npm i three world-atlas@2 topojson-client@3; bundle topojson-client/src/index.js to topo.js (esbuild, esm)
3. person.js = character functions from ../stickman/v2.html (INK..person) + `export {INK,path,line,limb,person};`
4. node render.js && python3 snd.py, then mix with ffmpeg (voice ducks music, loudnorm -14 LUFS)
