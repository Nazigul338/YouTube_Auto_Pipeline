"""Монтаж даяр болгондон кийин түп видеону корзинага жылдырат (кайра калыбына келтирүүгө болот, 30 күн).
Коопсуздук: даяр монтаж папкада бар жана >100 МБ болгондо гана; аты так дал келгенде гана."""
import os
import sys

from .drive import DriveClient

FOLDER = "1R4Vh21EB-rzBSSKBpvKE5dqASMHSMruL"
ORIG = ("1esRBzcTAYiWMRK7WuHqY3ZhGM_DSR3U6", "2026_12_17_documentary_How_Genghis_Khan_Built_the_Greatest_Land_Empire.mp4")
KEEP = "14UxjpUobmoKKtgWqkR8uTuJMTMjjH0T2"          # соңку (v3) монтаж


def main() -> int:
    d = DriveClient.from_env()
    kids = d.list_children(FOLDER)
    for k in kids:
        print(k.get("id"), k.get("name"), k.get("size"))
    keep = next((k for k in kids if k["id"] == KEEP), None)
    if not keep or int(keep.get("size") or 0) < 100e6:
        print("❌ даяр монтаж табылган жок/кичине — эч нерсе өчүрүлгөн жок")
        return 1
    olds = [k for k in kids if k["id"] == ORIG[0] and k["name"] == ORIG[1]]
    olds += [k for k in kids if k["name"] == "Genghis_FULL_cinematic.mp4" and k["id"] != KEEP]   # ушул сессиянын эски (v1, v2) варианттары
    for k in olds:
        d.svc.files().update(fileId=k["id"], body={"trashed": True}, fields="id,trashed").execute()
        print("🗑 корзинага:", k["name"], k["id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
