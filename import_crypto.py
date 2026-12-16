#!/usr/bin/env python3
"""把已核对的虚拟币预测结果整理成站点快照 crypto_predictions.json（只读源文件，不做任何重新判定）。

源文件（只读）：
  /workspace/crypto-prediction-review/predictions.json
  /workspace/crypto-prediction-review/following_crypto_candidates.json
  /workspace/crypto-prediction-review/summary.md
用法：python3 import_crypto.py [源目录]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/workspace/crypto-prediction-review")

pred = json.load(open(SRC / "predictions.json", encoding="utf-8"))
cand = json.load(open(SRC / "following_crypto_candidates.json", encoding="utf-8"))
summary = (SRC / "summary.md").read_text(encoding="utf-8")

VERDICTS = ["正确", "错误", "尚未到期", "无法判定"]
rows = pred["predictions"]
totals = pred["verdict_totals"]

# 只做一致性校验；不一致就报错，不自行修改数字或判定
assert pred["total_samples"] == len(rows), (pred["total_samples"], len(rows))
for v in VERDICTS:
    assert totals[v] == sum(1 for r in rows if r["verdict"] == v), v
assert sum(totals.values()) == len(rows)
stats = pred["stats_by_author"]
assert set(stats) == {r["author"] for r in rows}
for a, s in stats.items():
    mine = [r for r in rows if r["author"] == a]
    assert s["total"] == len(mine), a
    for v in VERDICTS:
        assert s[v] == sum(1 for r in mine if r["verdict"] == v), (a, v)

reasons = {s["username"]: s.get("reason", "") for s in cand.get("selected", [])}

# summary.md 中的覆盖限制原文
gap_lines = []
in_gap = False
for line in summary.splitlines():
    if line.startswith("## "):
        in_gap = line.strip() == "## 缺口"
        continue
    if in_gap and line.startswith("- "):
        gap_lines.append(line[2:].strip())
sample_note = next((g for g in gap_lines if "代表性样本" in g), "")
assert sample_note, "summary.md 缺口中未找到代表性样本说明"

coverage_notes = [
    pred["coverage"]["note"],
    sample_note,
]

predictions = []
for r in rows:
    item = {
        "id": r["id"],
        "author": r["author"],
        "posted_at_beijing": r["posted_at_beijing"],
        "asset": r.get("asset", ""),
        "summary": r["summary"],
        "quote": r.get("quote", ""),
        "direction_or_target": r.get("direction_or_target", ""),
        "deadline_text": r.get("deadline_text") or "",
        "verdict": r["verdict"],
        "evidence": r["evidence"],
        "url": r["url"],
    }
    if r.get("note"):
        item["note"] = r["note"]
    if r.get("fix_note"):
        item["fix_note"] = r["fix_note"]
    predictions.append(item)

authors = []
for a, s in stats.items():
    authors.append(
        {
            "username": a,
            "total": s["total"],
            **{v: s[v] for v in VERDICTS},
            "reason": reasons.get(a, ""),
        }
    )

out = {
    "id": "crypto",
    "title": "虚拟币预测核对",
    "checked_at_beijing": pred["checked_at_beijing"],
    "window": pred["window"],
    "total_samples": pred["total_samples"],
    "author_count": len(stats),
    "verdict_totals": {v: totals[v] for v in VERDICTS},
    "coverage_notes": coverage_notes,
    "coverage_gaps": gap_lines,
    "price_source": pred.get("price_source", ""),
    "verdict_rules": pred.get("verdict_rules", {}),
    "coverage": {
        "following_total": pred["coverage"].get("following_total"),
        "accounts_searched": pred["coverage"].get("accounts_searched"),
        "not_fully_done": pred["coverage"].get("not_fully_done", []),
    },
    "authors": authors,
    "predictions": predictions,
}
(ROOT / "crypto_predictions.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
)
print("crypto_predictions.json", len(predictions), len(authors), out["verdict_totals"])
print(coverage_notes)
