#!/usr/bin/env python3
"""抓取 GitHub 上用 ESP32 开发板开发的机器人项目。
用法: python3 fetch_esp32.py            # 搜索 + 合并 + 过滤，输出 esp32_raw.json / esp32_repos.json / esp32_excluded.json
      python3 fetch_esp32.py --filter   # 只用缓存重新过滤
搜索使用 GitHub Search API（未认证限速 10 次/分钟，脚本会自动等待），单次查询超过 1000 条时按 star 区间、
再按创建时间区间递归分段，突破 1000 条上限。结果缓存在 esp32_cache/。"""
import json, os, sys, time, hashlib, datetime, re, urllib.parse, subprocess

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, "esp32_cache")
os.makedirs(CACHE, exist_ok=True)
API = "https://api.github.com/search/repositories"

# 查询组合（均限定在仓库名、描述、topics 中匹配）
QUERIES = [
    "esp32 robot", "esp32 robotics", "esp32-robot", "esp32 robotarm", "esp32 robotic",
    "esp32 \"robot arm\"", "esp32 humanoid", "esp32 quadruped", "esp32 hexapod", "esp32 spider",
    "esp32 \"self-balancing\"", "esp32 selfbalancing", "esp32 机器人", "esp32 机械臂", "esp32 小车",
    "esp32-s3 robot", "esp32cam robot", "esp32-cam robot", "esp32 rover", "esp32 walker",
    "esp32 manipulator", "esp32 \"robot car\"", "esp32 biped", "esp32 quadrupedal", "esp32 drone",
    "topic:esp32 topic:robot", "topic:esp32 topic:robotics", "topic:esp32-robot", "topic:esp32 topic:robot-arm",
    "topic:esp32 topic:humanoid", "topic:esp32 topic:quadruped", "topic:esp32 topic:hexapod",
    "topic:esp32robot", "topic:esp32 topic:spider-robot", "topic:esp32 topic:self-balancing-robot",
    "topic:esp32 topic:robotic-arm", "topic:esp32 topic:mobile-robot", "topic:esp32 topic:ros2",
    "topic:robot esp32", "topic:robotics esp32",
    "esp32-cam 机器人", "esp32 人形", "esp32 四足", "esp32 蜘蛛", "esp32 平衡车",
]
IN = " in:name,description,topics"

from hybrid import get_slice, SOURCE_COUNT

def api(q, page):
    return get_slice(q, page)

STATS = {}

def collect(q, out):
    """抓取查询 q 的全部结果（自动分段），写入 out: full_name -> item"""
    total = api(q, 1)["total_count"]
    # 低 star 区间逐个 star 值切分（0、1、2 星仓库数量最多）
    lo = 0
    while lo <= 5:
        sub = f"{q} stars:{lo}"
        c = api(sub, 1)["total_count"]
        if c > 1000: split_by_date(sub, c, out)
        elif c > 0: fetch_pages(sub, c, out)
        lo += 1
    split_star_range(q, 6, None, out)
    return total

def split_star_range(q, lo, hi, out):
    rng = f">={lo}" if hi is None else f"{lo}..{hi}"
    sub = f"{q} stars:{rng}"
    c = api(sub, 1)["total_count"]
    if c == 0: return
    if c <= 1000: fetch_pages(sub, c, out); return
    if hi is None:
        # 找到上界
        hi = lo
        while api(f"{q} stars:>{hi}", 1)["total_count"] > 0:
            hi = hi * 2 + 1
        if hi == lo: split_by_date(sub, c, out); return
    if lo >= hi: split_by_date(sub, c, out); return
    mid = (lo + hi) // 2
    split_star_range(q, lo, mid, out)
    split_star_range(q, mid + 1, hi, out)

def fetch_pages(q, total, out):
    pages = min(10, (total + 99) // 100)
    got = 0
    for p in range(1, pages + 1):
        d = api(q, p)
        for it in d["items"]:
            out[it["full_name"].lower()] = it
        got += len(d["items"])
    STATS[q] = {"total": total, "fetched": got}

def split_by_date(q, total, out, lo=datetime.date(2015, 1, 1), hi=None):
    hi = hi or datetime.date.today()
    sub = f"{q} created:{lo.isoformat()}..{hi.isoformat()}"
    c = api(sub, 1)["total_count"]
    if c <= 1000 or lo >= hi:
        if c > 1000: print("WARNING slice still >1000:", sub, c, flush=True)
        fetch_pages(sub, c, out)
        return
    mid = lo + (hi - lo) // 2
    split_by_date(q, c, out, lo, mid)
    split_by_date(q, c, out, mid + datetime.timedelta(days=1), hi)

def search_all():
    merged = {}
    log = {"queries": {}, "started": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    for base in QUERIES:
        q = base + IN
        before = len(merged)
        total = collect(q, merged)
        log["queries"][base] = {"total_count": total, "new_unique": len(merged) - before, "merged": len(merged)}
        print(f"{base!r}: total {total}, new {len(merged)-before}, merged {len(merged)}", flush=True)
    log["slices"] = STATS
    log["merged_unique"] = len(merged)
    log["finished"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(list(merged.values()), open(os.path.join(BASE, "esp32_raw.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(log, open(os.path.join(BASE, "esp32_fetch_log.json"), "w"), ensure_ascii=False, indent=1)
    return list(merged.values())

if __name__ == "__main__":
    if "--filter" not in sys.argv:
        search_all()
