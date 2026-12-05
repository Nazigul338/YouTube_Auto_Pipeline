"""Кыргызча текстти Gemini менен текшерүү (грамматика, сөз тандоо, табигый угулуу, терминдердин бирдейлиги).
Колдонуу: python -m poultry_ig_agent.tools.proofread <папка>  → ар бир *.txt жанына <аты>.proofread.json:
{"corrected": "...", "issues": [{"original","fix","reason"}]}. Маанини жана сандарды өзгөртпөйт, факты кошпойт."""
import glob
import json
import os
import sys

from .. import llm

PROMPT = """Сен кыргыз тилинин тажрыйбалуу редакторусуң. Төмөнкү текст — Instagram'га коюлуучу кыска тоок чарбасы видеосунун
үн текстинин (же экрандагы жазуулардын) долбоору. Аны кылдат текшер:
- грамматика, сөз ирети, жөндөмөлөр жана мүчөлөр, сан атоочтор (биринчи, экинчи, үчүнчү...);
- сүйлөмдөр табигый, жөнөкөй, айыл фермерине түшүнүктүү кыргызча угулушу керек (орусчадан түз которуу эмес);
- терминдер бирдей болсун: «порода» деген сөздү гана колдон («тукум» менен аралаштырба);
- маанини, сандарды жана фактыларды ӨЗГӨРТПӨ, жаңы маалымат КОШПО, абзац бөлүүлөрүн (бош сап) сакта;
- текст үн менен окулат, ошондуктан оозеки сүйлөмдөр кыска жана ачык болсун.
Жоопту ГАНА JSON түрүндө бер: {"corrected": "<оңдолгон толук текст>", "issues": [{"original": "...", "fix": "...", "reason": "..."}]}.
Ката жок болсо issues бош болсун жана corrected баштапкы текст менен бирдей болсун.

ТЕКСТ:
"""


def main(folder):
    for p in sorted(glob.glob(os.path.join(folder, "*.txt"))):
        if os.path.basename(p) == "proofread_request.txt":
            continue
        text = open(p, encoding="utf-8").read()
        res = llm.generate_json(PROMPT + text, retries=3)
        json.dump(res, open(p[:-4] + ".proofread.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("==", os.path.basename(p), len(res.get("issues", [])), "оңдоо")


if __name__ == "__main__":
    main(sys.argv[1])
