# A Man Trapped in a Snowstorm for 5 Days (2D)

~78 s, 1920x1080, English narration (Deepgram Aura `aura-2-arcas-en`), character Kade (`../ref_character/hero.js`,
drawn after the creator's reference sheet). Fictional story, labelled on screen. Standalone: not part of the main pipeline.

    export OUT=/some/folder
    python3 tts.py $OUT/voice      # needs DEEPGRAM_API_KEY
    node render.js video           # needs playwright + ffmpeg

The delivered file got a final +3.3 dB with a limiter (about -15 LUFS).
