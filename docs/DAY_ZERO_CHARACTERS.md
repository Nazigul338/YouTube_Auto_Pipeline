# Day Zero Stories: character and world rules

Owner's standing instruction (2026-12-24). Applies to every new survival story of the Day Zero Stories
3D stickman project. It does not change the main pipeline (`pipeline/`, motivation and tech_history channels).

## Rules
1. Every new story gets a completely new set of 3D characters designed from that story.
2. Never reuse a character from an earlier story unless the owner asks. Check the registry below first.
3. Style: the owner's 3D stickman reference: high-quality stylized 3D, expressive faces, recognizable
   stickman proportions, smooth geometry, cinematic lighting.
4. Cast what the story needs: men, women, children, families, rescuers and other relevant people.
5. Inside one video, identity, face, proportions, clothing and colours stay the same in every scene.
   Define each character once (one cast block / `world.js`) and reuse that object everywhere.
6. **Style change (owner, 2026-12-25/26, from DZ010 on): the outlined toon characters on soft 3D sets in `day_zero/toon_style/`.** The rest of this rule and rule 3 describe DZ001–DZ009. **Formerly: only the 3D Stickman skill (`stickman-films`) creates the characters and the animation.**
   Claude 3D Builds is not used or started (owner's rule, 2026-12-24; replaces the earlier 3D Builds rule).
   Do not mix in 2D stickman or "What If" styles.
7. Characters move as the story needs: walk, run, jump, fall, swim, crawl, fear reactions and others.
8. New environments and character designs for every story.
9. Every story is visually original: no repeated templates (shots, layout, inserts, thumbnail).

## Workflow for a new topic
1. Story and script (fictional, labelled as such; check safety facts against official sources).
2. Character sheet: name, role, age group, face, proportions, clothing, colours, signature prop.
   Compare with the registry and change anything that looks like an earlier character.
3. Cast: create the new original characters with the `stickman-films` skill (`Kit.actor` and its look
   options, defined once in `world.js`). Story-specific accessories are added on the same actor there.
4. Check the cast in preview frames against the character sheet before building the scenes.
5. Motions: the engine has walk, run, stand, chair, kneel, floor. Jump, fall, swim, crawl and special
   fear reactions are added as pose functions for the story that needs them, and checked in preview frames.
6. New sets, lighting and camera plan.
7. Existing production steps stay: Gemini TTS via `stickman_tts.yml`, timing, preview, render, QA,
   thumbnail, description. No automatic publishing.
8. Add the new cast to the registry.

## Registry of used characters (do not reuse)
| Story | Characters |
|---|---|
| Blackout, 30 days | narrator-viewer "you" (brown hair, teal top), neighbours Ana and Mr. Lee |
| Trash for a year | Mara |
| Lost in the Forest | Theo (orange jacket), Ranger Kim |
| Snowed In | Mia (red hat, teal top) |
| Lost at Sea | Noah (olive hat) |
| Flood | Rosa (yellow raincoat, hair bun), dog Biscuit |
| Snowstorm, 5 days (test) | Elias (red hat, orange parka, mustard scarf, green backpack) |
| Stranded in the Desert | Nadia (teal top, purple headscarf), Sami (boy, yellow top, red cap), Ranger Ortiz (khaki) |
| Under the Bakery | Marta (older baker, plum top, apron, grey bun), Leo (19, green hoodie), rescuer Dana (orange, yellow helmet) |
| Every Lie Makes You Float (toon) | Milo (17 and 9), Juno, Mum, Grandpa Abel, the mayor, the apple seller |
| Snowstorm, 5 days (2D) | Kade (spiky black hair, red headband and scarf, cheek scar, navy fur-collar jacket, olive pack) |

The Elias (standalone rig) and Kade (2D) entries are earlier tests made before rule 6; they are not templates.

## Каармандардын ар түрдүүлүгү (колдонуучунун эрежеси, 2026-12-24)

Ар видеодо, ар каармандын **өз жүзү** болот: бирдей ак баш ТЫЮУ. Терисинин түсү, көзү (агы менен),
чачынын түрү жана түсү, баш кийими/көз айнеги/сепкили ж.б., дене түзүлүшү айырмаланат.
Үлгү: `day_zero/dz008_bakery/world.js` → `faceOf()`. Рендерден мурун бардык каармандар бир катарда
турган кадр менен текшерилет.

## Үн — Gemini TTS гана (колдонуучунун эрежеси, 2026-12-25)

Day Zero видеолорунун үнү **Gemini TTS** менен жасалат (`stickman_tts/<name>/` + `.github/workflows/stickman_tts.yml`).
ElevenLabs колдонулбайт; Deepgram жана башка TTS да колдонулбайт (Deepgram — сүйлөмдөрдү убакыт боюнча бөлүүгө жана
текшерүүгө гана). Gemini квотасы жетпесе, колдонуучуга айтылат жана күтүлөт — үн алмаштырылбайт.

Обложка стили жана бардык туруктуу эрежелер: [DAY_ZERO_RULES.md](DAY_ZERO_RULES.md).

## Видео номерлери (колдонуучунун эрежеси, 2026-12-24)

Ар бир Day Zero видеосу номер алат (`DZ001`, `DZ002`, …). Номер файл атына (`DZ007_Desert.mp4`,
`DZ007_Desert_oblozhka.jpg`) жана колдонуучуга жиберилген ар бир билдирүүгө жазылат.
Жаңы видеого кийинки бош номер берилет; номер кайра колдонулбайт. Сыноо роликтерине номер берилбейт.

| № | Видео |
|---|---|
| DZ001 | Blackout, 30 days |
| DZ002 | Trash for a year |
| DZ003 | Lost in the Forest |
| DZ004 | Snowed In |
| DZ005 | Lost at Sea |
| DZ006 | Flood |
| DZ007 | Stranded in the Desert |
| DZ008 | Under the Bakery (earthquake) |
| DZ009 | The River Road (сценарий гана, видео жасала элек) |
| DZ010 | Every Lie Makes You Float (toon стили), даяр 2026-12-26 |
