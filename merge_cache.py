#!/usr/bin/env python3
"""从 esp32_cache/ 重建去重候选 esp32_raw.json（优先使用 Search API 记录，补充缺失的 forks/描述）。"""
import json, glob, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
def merge():
    seen = {}; first = last = None
    files = glob.glob(os.path.join(BASE, "esp32_cache", "*.json"))
    for f in files:
        t = os.path.getmtime(f)
        first = t if first is None else min(first, t); last = t if last is None else max(last, t)
        d = json.load(open(f))
        for it in d.get("items", []):
            k = it["full_name"].lower()
            old = seen.get(k)
            if old is None: seen[k] = dict(it); continue
            # 合并：优先字段更完整的记录
            new = dict(it)
            if old.get("forks_count") is not None and new.get("forks_count") is None:
                new = dict(old)
            for fld in ("description", "language", "forks_count", "created_at", "pushed_at"):
                if new.get(fld) in (None, "") and old.get(fld) not in (None, ""): new[fld] = old[fld]
            if old.get("updated_at") and (not new.get("updated_at") or old["updated_at"] > new["updated_at"]) and new.get("stargazers_count") == old.get("stargazers_count"):
                new["updated_at"] = old["updated_at"]
            new["stargazers_count"] = max(new.get("stargazers_count") or 0, old.get("stargazers_count") or 0)
            new["topics"] = list(dict.fromkeys((new.get("topics") or []) + (old.get("topics") or [])))
            seen[k] = new
    fmt = lambda t: datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")
    return list(seen.values()), {"cache_files": len(files), "first": fmt(first), "last": fmt(last)}
if __name__ == "__main__":
    items, info = merge()
    json.dump(items, open(os.path.join(BASE, "esp32_raw.json"), "w"), ensure_ascii=False, indent=1)
    print(len(items), info)
