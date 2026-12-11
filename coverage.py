#!/usr/bin/env python3
"""根据 esp32_cache/ 判断 fetch_esp32.py 中每组查询是否抓全（只读缓存，不联网）。"""
import json, glob, os, hashlib, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
cached = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(os.path.join(BASE, "esp32_cache", "*.json"))}
def key(q, p=1): return hashlib.md5(f"{q}|{p}".encode()).hexdigest()
src = open(os.path.join(BASE, "fetch_esp32.py")).read()
ns = {}; exec(src[src.index("QUERIES = ["):src.index("IN = \" in")], ns)
QUERIES = ns["QUERIES"]; IN = " in:name,description,topics"
TODAY = datetime.date(2026, 12, 11)

def pages_ok(q, c, missing):
    pages = min(10, (c + 99) // 100)
    miss = [p for p in range(1, pages + 1) if key(q, p) not in cached]
    if miss: missing.append(f"{q} 缺页 {miss}")
    return not miss

def by_date(q, missing, lo=datetime.date(2015, 1, 1), hi=None):
    hi = hi or TODAY
    sub = f"{q} created:{lo.isoformat()}..{hi.isoformat()}"
    if key(sub) not in cached: missing.append(sub + " 未请求"); return False
    c = cached[key(sub)]["total_count"]
    if c <= 1000 or lo >= hi: return pages_ok(sub, c, missing)
    mid = lo + (hi - lo) // 2
    a = by_date(q, missing, lo, mid); b = by_date(q, missing, mid + datetime.timedelta(days=1), hi)
    return a and b

def star_range(q, lo, hi, missing):
    rng = f">={lo}" if hi is None else f"{lo}..{hi}"
    sub = f"{q} stars:{rng}"
    if key(sub) not in cached: missing.append(sub + " 未请求"); return False
    c = cached[key(sub)]["total_count"]
    if c == 0: return True
    if c <= 1000: return pages_ok(sub, c, missing)
    if hi is None:
        h = lo
        while True:
            k = key(f"{q} stars:>{h}")
            if k not in cached: missing.append(f"{q} stars:>{h} 未请求"); return False
            if cached[k]["total_count"] == 0: break
            h = h * 2 + 1
        hi = h
        if hi == lo: return by_date(sub, missing)
    if lo >= hi: return by_date(sub, missing)
    mid = (lo + hi) // 2
    a = star_range(q, lo, mid, missing); b = star_range(q, mid + 1, hi, missing)
    return a and b

def status(base):
    q = base + IN
    missing = []
    if key(q) not in cached: return "未开始", None, missing
    total = cached[key(q)]["total_count"]
    ok = True
    for s in range(6):
        sub = f"{q} stars:{s}"
        if key(sub) not in cached: missing.append(sub + " 未请求"); ok = False; continue
        c = cached[key(sub)]["total_count"]
        if c > 1000: ok = by_date(sub, missing) and ok
        elif c > 0: ok = pages_ok(sub, c, missing) and ok
    ok = star_range(q, 6, None, missing) and ok
    return ("完整" if ok else "部分"), total, missing

if __name__ == "__main__":
    for b in QUERIES:
        st, total, missing = status(b)
        print(f"{st}\t{total}\t{b}" + (f"\t缺 {len(missing)} 项: {missing[:3]}" if missing and st != "未开始" else ""))
