# Stickman — бекер иллюстрациялуу 30 күндүк аман калуу видеолору

Негизги YouTube Auto Pipeline'га КАРМАЛБАЙТ (өзүнчө папка жана өзүнчө workflow).
Gemini (сүрөт + сценарий) + edge-tts (бекер үн) + FFmpeg → `final.mp4`.

Иштетүү: Actions → «🧍 Stickman видео (бекер)» → Run workflow (тема бош болсо `topics.txt`тин биринчи сабы).
Ачкыч: `STICKMAN_GEMINI_API_KEY` (болбосо `GOOGLE_API_KEY` колдонулат — квота негизги пайплайн менен БИРГЕ).
Gemini акысыз сүрөт лимити бүтсө, прогресс кэште сакталат; workflow'ду кайра иштетсеңиз улантат.
Жыйынтык: run → Artifacts (14 күн).
