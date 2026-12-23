"""SPK-1: does Claude Haiku classify Hebrew inquiries well enough? (target: >= 90% accuracy)

The dataset is made-up example inquiries only. No real customer data.
Run (needs ANTHROPIC_API_KEY in the environment, costs a few cents):
    python -m spike.spk1_eval
"""

import json
import os
import time
from collections import Counter
from pathlib import Path

from app.classifier import AnthropicClient, classify

HERE = Path(__file__).parent
TARGET = 0.90


def main() -> None:
    model = os.getenv("PAUSA_CLASSIFIER_MODEL", "claude-haiku-5-5")
    client = AnthropicClient(model)
    rows = [json.loads(line) for line in (HERE / "dataset.jsonl").read_text("utf-8").splitlines() if line]
    results, confusion = [], Counter()
    start = time.time()
    for row in rows:
        r = classify(client, row["text"])
        ok = r.category.value == row["expected"]
        confusion[(row["expected"], r.category.value)] += 1
        results.append({**row, "got": r.category.value, "confidence": r.confidence, "ok": ok})
        print(("OK  " if ok else "MISS"), row["expected"], "->", r.category.value, f"{r.confidence:.2f}")

    acc = sum(x["ok"] for x in results) / len(results)
    low = sum(x["confidence"] < 0.7 for x in results)
    print(f"\nmodel: {model}  accuracy: {acc:.0%} ({len(rows)} inquiries)  below threshold: {low}")
    print(f"avg seconds per inquiry: {(time.time() - start) / len(rows):.2f}")
    print("PASS" if acc >= TARGET else "FAIL", f"(target {TARGET:.0%})")
    out = {"model": model, "accuracy": acc, "below_threshold": low, "results": results}
    (HERE / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")


if __name__ == "__main__":
    main()
