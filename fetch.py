import re, os, time, json, html, subprocess, sys, datetime
LANGS = """python typescript javascript go rust java c++ c c# php ruby swift kotlin dart shell vue html css jupyter-notebook zig lua cuda dockerfile svelte astro""".split()
PERIODS = ["daily", "weekly", "monthly"]
CACHE = "cache"
os.makedirs(CACHE, exist_ok=True)
def slug(l): return l.replace("+", "%2B").replace("#", "%23")
def get(url, path):
    import random
    code = ""
    for attempt in range(4):
        r = subprocess.run(["curl", "-s", "-L", "--compressed", "--max-time", "15", "--connect-timeout", "8", "-A", "Mozilla/5.0", "-o", path, "-w", "%{http_code}", url], capture_output=True, text=True)
        code = r.stdout
        if code == "200" and r.returncode == 0: return True
        if code == "404": return False
        time.sleep(1.5 * (attempt + 1) + random.random())
    print("FAIL", url, code, file=sys.stderr); return False
def parse(path):
    s = open(path, encoding="utf-8").read()
    out = []
    for a in s.split('<article class="Box-row"')[1:]:
        a = a.split("</article>")[0]
        m = re.search(r'<h2 class="h3 lh-condensed">.*?href="/([^"/]+/[^"/]+)"', a, re.S)
        if not m: continue
        name = html.unescape(m.group(1))
        d = re.search(r'<p class="col-9[^"]*">(.*?)</p>', a, re.S)
        desc = html.unescape(re.sub(r"\s+", " ", d.group(1)).strip()) if d else ""
        l = re.search(r'itemprop="programmingLanguage">([^<]*)<', a)
        lang = html.unescape(l.group(1).strip()) if l else ""
        st = re.search(r'href="/'+re.escape(name)+r'/stargazers".*?</svg>\s*([\d,]+)\s*</a>', a, re.S)
        stars = st.group(1) if st else ""
        p = re.search(r'([\d,]+)\s+stars?\s+(today|this week|this month)', a)
        period = p.group(1) if p else ""
        out.append(dict(name=name, lang=lang, stars=stars, period=period, desc=desc))
    return out

def fetch_one(job):
    import random
    per, lg = job
    time.sleep(random.random() * 0.3)
    if lg is None:
        path = f"{CACHE}/all_{per}.html"; url = f"https://github.com/trending?since={per}"
    else:
        path = f"{CACHE}/{slug(lg).replace('%','')}_{per}.html"; url = f"https://github.com/trending/{slug(lg)}?since={per}"
    ok = get(url, path)
    return (per, lg), (parse(path) if ok else [])

def main():
    from concurrent.futures import ThreadPoolExecutor
    started = datetime.datetime.now()
    data = {}; log = {}
    jobs = [(per, lg) for per in PERIODS for lg in [None] + LANGS]
    with ThreadPoolExecutor(max_workers=5) as ex_pool:
        results = dict(ex_pool.map(fetch_one, jobs))
    for per in PERIODS:
        base = results[(per, None)]
        seen = {x["name"] for x in base}
        extra = {}; counts = {"all": len(base)}
        for lg in LANGS:
            rows = results[(per, lg)]
            counts[lg] = len(rows)
            for x in rows:
                if x["name"] in seen: continue
                extra.setdefault(x["name"], x)
        num = lambda x: int(x["period"].replace(",", "") or 0)
        ex = sorted(extra.values(), key=lambda x: -num(x))
        lst = (base + ex)[:100]
        for i, x in enumerate(lst):
            x["rank"] = i + 1
            x["source"] = "trending" if i < len(base) else "language"
        data[per] = lst
        log[per] = dict(overall=len(base), extra_unique=len(extra), total=len(lst), per_lang=counts)
        print(per, "overall", len(base), "extra unique", len(extra), "=> total", len(lst), flush=True)
    json.dump(data, open("raw_full.json", "w"), ensure_ascii=False, indent=1)
    json.dump(data, open("raw.json", "w"), ensure_ascii=False, indent=1)
    log["started"] = started.strftime("%Y-%m-%d %H:%M"); log["finished"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(log, open("fetch_log.json", "w"), ensure_ascii=False, indent=1)
    # date.txt 固定使用北京时间 (UTC+8 / Asia/Shanghai)，不依赖系统时区
    from zoneinfo import ZoneInfo
    open("date.txt", "w").write(datetime.datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M"))
    print(log["started"], "->", log["finished"])
if __name__ == "__main__":
    main()
