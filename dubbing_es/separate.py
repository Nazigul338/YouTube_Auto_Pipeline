"""Үн / фон бөлүү (Demucs htdemucs, MIT лицензия).

Англисче сүйлөө (vocals) толук алынып салынат, музыка + эффекттер (калган 3 агым) сакталат.
torchaudio'нун файл окуу/жазуусу колдонулбайт — аудио ffmpeg аркылуу.
"""
from __future__ import annotations

from pathlib import Path

from . import media

SR = 44100


def separate(audio_path: Path, out_dir: Path, model: str = "htdemucs",
             log=print) -> tuple[Path, Path]:
    """-> (vocals.wav, background.wav)"""
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model

    out_dir.mkdir(parents=True, exist_ok=True)
    voc_p, bg_p = out_dir / "vocals_en.wav", out_dir / "background.wav"
    if voc_p.exists() and bg_p.exists():
        log("   (кэш) үн/фон мурун бөлүнгөн")
        return voc_p, bg_p
    torch.set_num_threads(max(1, torch.get_num_threads()))
    m = get_model(model)
    m.eval()
    sr = int(getattr(m, "samplerate", SR))
    audio = media.decode(audio_path, sr, 2)                       # (n, 2)
    wav = torch.from_numpy(audio.T.copy())                        # (2, n)
    ref = wav.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    with torch.no_grad():
        src = apply_model(m, ((wav - mean) / std)[None], device="cpu", split=True, overlap=0.25,
                          progress=False, shifts=1)[0]
    src = src * std + mean                                        # (S, 2, n)
    vi = list(m.sources).index("vocals")
    vocals = src[vi]
    background = src.sum(0) - vocals
    media.write_wav(voc_p, vocals.T.numpy(), sr)
    media.write_wav(bg_p, background.T.numpy(), sr)
    return voc_p, bg_p
