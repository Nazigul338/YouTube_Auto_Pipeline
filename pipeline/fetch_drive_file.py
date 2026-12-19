"""Drive'дан БИР файлды ОКУУ (өзгөртүүсүз) — перемонтаж үчүн булак көчүрмөсү.
Drive'га эч нерсе жазбайт/өчүрбөйт. Env: REEDIT_FILE_IDS ("id1,id2"), REEDIT_OUT (папка)."""
from __future__ import annotations
import hashlib, json, os, sys
from pathlib import Path

from pipeline.drive import DriveClient


def _md5(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ids = [x.strip() for x in os.environ.get("REEDIT_FILE_IDS", "").replace("\n", ",").split(",") if x.strip()]
    out = Path(os.environ.get("REEDIT_OUT", "reedit_out"))
    out.mkdir(parents=True, exist_ok=True)
    if not ids:
        print("REEDIT_FILE_IDS бош", file=sys.stderr)
        return 2
    drive = DriveClient.from_env()
    if drive is None:
        print("Drive secrets жок", file=sys.stderr)
        return 2
    report = []
    for fid in ids:
        dest = out / f"{fid}.mp4"
        drive.download_file(fid, dest)
        report.append({"id": fid, "bytes": dest.stat().st_size, "md5": _md5(dest)})
        print("OK", fid, dest.stat().st_size)
    (out / "report.json").write_text(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
