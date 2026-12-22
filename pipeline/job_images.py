"""jobs/job_images.txt («аты | промпт» саптары) боюнча Cloudflare FLUX сүрөттөрү → test_reports/job_images.

Акысыз лимит (cf_budget) сакталат: лимит бүтсө токтойт, төлөм жок.
"""
from __future__ import annotations

import sys
from pathlib import Path

from . import ai_images as ai
from . import cf_budget as cb
from . import cf_images as ci
from .cloudflare_ai import CloudflareAI, CloudflareError, QuotaError

JOB, OUT = Path("jobs/job_images.txt"), Path("test_reports/job_images")


def parse(text: str) -> list[tuple[str, str]]:
    out = []
    for ln in text.splitlines():
        if "|" in ln and not ln.startswith("#"):
            name, prompt = ln.split("|", 1)
            out.append((name.strip(), prompt.strip()))
    return out


def main() -> int:
    items = parse(JOB.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [(n, p) for n, p in items if not (OUT / f"{n}.jpg").exists()]
    cf = CloudflareAI.from_env(max_images=len(todo) + 2, timeout=180.0)
    if cf is None:
        print("❌ CLOUDFLARE ачкычы жок")
        return 1
    ledger = cb.LedgerStore(None, local=OUT / cb.LEDGER_NAME)
    budget = cb.Budget(ledger.load())
    est = cb.estimate_neurons(1024, 1024, ai.CF_STEPS)
    spec = ci.input_spec(ci.model_schema(cf, ai.CF_MODEL))
    bad = 0
    for n, p in todo:
        try:
            img, _ = ci.generate(cf, ai.CF_MODEL, p, steps=ai.CF_STEPS, spec=spec, budget=budget, est=est)
        except (cb.BudgetExceeded, QuotaError) as e:
            print(f"⛔ лимит: {str(e)[:120]}")
            bad += 1
            break
        except CloudflareError as e:
            print(f"❌ {n}: {str(e)[:120]}")
            bad += 1
            continue
        (OUT / f"{n}.jpg").write_bytes(img)
        print(f"🖼 {n}: {len(img) // 1024} КБ")
    ledger.save(budget.to_json())
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
