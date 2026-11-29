# 🇪🇸 EN → ES видео дубляж (`dubbing_es/`)

Англисче видеону испанча дубляждалган видеого автоматтык айлантат. Мотивация, poultry жана
cartoon агенттеринен **толук өзүнчө** (өз модулу, өз workflow'у, өз Drive папкасы `Dubbing_ES/`).

```
INPUT VIDEO → TRANSCRIPTION → TRANSLATION → SPANISH TTS → AUDIO SYNC → VIDEO EXPORT
   FFmpeg      Demucs+Whisper     Claude       ElevenLabs    sync.py     FFmpeg (H.264+AAC)
```

| Кадам | Эмне жасалат | Файл |
|---|---|---|
| 1 | FFmpeg менен аудиону бөлүп алуу | `pipeline.py` |
| 2 | Demucs: англисче сүйлөө ↔ фон (музыка + эффекттер) бөлүнөт; сүйлөө толук алынат, фон сакталат | `separate.py` |
| 3 | Whisper (`medium.en`): сөз деңгээлиндеги убакыт → фразалар | `asr.py` |
| 4 | Claude (`claude-opus-5-5`): толук транскрипт контекст катары, ар фраза которулат (түшүрүү/кыскартуу жок) | `translate.py` |
| 5 | ElevenLabs (`eleven_multilingual_v2`, бир эле voice_id): ар фраза, коңшу фраза контексти менен | `tts.py` |
| 6 | Синхрон: ар фраза англисчесинин убактысында; кабатташуу жок; сыйбаса ×1.15'ке чейин темп, андан ашса Claude маанисин сактап кайра жазат | `sync.py` |
| 7 | Аралаштыруу (фон үн астында бир аз басылат, −14 LUFS) жана MP4 экспорт | `mix.py` |
| 8 | SRT субтитр, транскрипт, отчет | `subs.py`, `pipeline.py` |
| 9 | QA — бир эле FAIL болсо `final_spanish.mp4` **берилбейт** | `qa.py` |

**QA текшерүүлөрү:** бардык фразалар которулдубу; котормо кыскартылган жокпу (ES/EN символ катышы);
сүйлөө өткөрүлүп кетпедиби (vocals агымындагы сүйлөө ↔ транскрипт ≥80%); үндөр кабатташпайбы; синхрон (кечигүү ≤1 сек);
табигый ылдамдык (≤×1.22); испанча үн толук угулабы (Whisper кайра угат, ≥85%); англисче сүйлөө фондо калган жокпу;
H.264+AAC; видео/аудио узактыгы ±0.1 сек.

## Жыйынтык файлдар
`final_spanish.mp4`, `spanish_subtitles.srt`, `spanish_transcript.txt`, `dubbing_report.txt` (+ `english_transcript.txt`) —
Drive → `Dubbing_ES/<аты>/` жана GitHub Actions artifact `dubbing-es`.

## Ачкычтар (GitHub → Settings → Secrets and variables → Actions)
| Secret | Абалы |
|---|---|
| `ANTHROPIC_API_KEY` | **керек** (Claude котормо) — console.anthropic.com → API Keys |
| `DUBBING_ELEVENLABS_API_KEY` | **керек** (elevenlabs.io → Developers → API Keys). Жок болсо `POULTRY_ELEVENLABS_API_KEY` колдонулмак, бирок ал да коюлган эмес (run #46277358926) |
| `GDRIVE_*` | бар (Drive'га жүктөө) |

ElevenLabs акысыз планы: 10 000 символ/ай. 8 мүнөттүк видео ≈ 6 000–8 000 символ. Кредит жетпесе видео
**башталбайт** (TTS'тен мурун текшерилет). Ар фраза кэштелет (Drive `_work/`) — кайра иштетүүдө кайра төлөнбөйт.

## Иштетүү (телефондон)
1. Видеону Drive → `Dubbing_ES/Input/` папкасына жүктө.
2. GitHub → Actions → **«🇪🇸 EN → ES видео дубляж»** → Run workflow → `source: drive`, `input: файлдын_аты.mp4`.
3. Даяр болгондо Drive → `Dubbing_ES/<аты>/`.

Сынак: `source: test` — 35 сек англисче видео (espeak диктор + музыка + эффект) жасалат жана дубляждалат.

Болжолдуу убакыт (GitHub runner, CPU): 35 сек сынак ≈ 8–12 мүн (биринчи жолу моделдер жүктөлөт);
8 мүнөттүк видео ≈ 30–45 мүн. Colab же телефон ачык турушу керек эмес.

## Тест
`python -m unittest tests.test_dubbing_es` — жалган API + чыныгы FFmpeg (14 тест).
