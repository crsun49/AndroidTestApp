# 混合数据源：优先 GitHub Search API；API 被限速时改用 GitHub 网页搜索结果（github.com/search，HTML）
import json, os, re, time, html, hashlib, datetime, urllib.parse, subprocess
BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, "esp32_cache")
os.makedirs(CACHE, exist_ok=True)
API_GAP = 6.5
WEB_GAP = 7.0
_last = {"api": 0.0, "web": 0.0}
_block = {"api": 0.0, "web": 0.0}
SOURCE_COUNT = {"api": 0, "web": 0}

def _curl(url, accept=None):
    cmd = ["curl", "-s", "-L", "--max-time", "40", "--connect-timeout", "15", "-w", "\n%{http_code}", "-A", "Mozilla/5.0"]
    if accept: cmd += ["-H", "Accept: " + accept]
    r = subprocess.run(cmd + [url], capture_output=True, text=True)
    body, _, code = r.stdout.rpartition("\n")
    if r.returncode != 0:  # 超时或网络错误
        return "curl%d" % r.returncode, ""
    return code.strip(), body

def _throttle(src, gap):
    w = gap - (time.time() - _last[src])
    if w > 0: time.sleep(w)
    _last[src] = time.time()

def api_page(q, page):
    _throttle("api", API_GAP)
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
        {"q": q, "sort": "stars", "order": "desc", "per_page": 100, "page": page})
    code, body = _curl(url, "application/vnd.github+json")
    if code != "200": return code, None
    try:
        d = json.loads(body)
    except ValueError:
        return "badjson", None
    items = [{k: it.get(k) for k in ("full_name", "description", "language", "stargazers_count", "forks_count",
              "updated_at", "pushed_at", "created_at", "topics", "archived", "fork")} for it in d["items"]]
    return code, {"total_count": d["total_count"], "items": items, "src": "api"}

def parse_web(s):
    m = re.search(r'"result_count":(\d+)', s)
    total = int(m.group(1)) if m else None
    items = []
    for p in s.split('class="Result__Of4h7n"')[1:]:
        n = re.search(r'href="/([^"/]+/[^"/]+)"', p)
        if not n: continue
        d = re.search(r'<div class="Content__agXLbn">(.*?)</div>\s*(?:<div class="tokenList|<ul class="footer)', p, re.S)
        desc = html.unescape(re.sub(r"<[^>]+>", "", d.group(1))).strip() if d else ""
        topics = re.findall(r'href="/topics/([^"]+)"', p)
        lang = re.search(r'<span aria-label="([^"]+) language">', p)
        st = re.search(r'aria-label="(\d+) stars?"', p)
        up = re.search(r'title="([A-Z][a-z]{2} \d+, \d{4}, [^"]+ UTC)"', p)
        upd = ""
        if up:
            upd = datetime.datetime.strptime(up.group(1), "%b %d, %Y, %I:%M %p UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
        items.append({"full_name": html.unescape(n.group(1)), "description": desc or None,
                      "language": html.unescape(lang.group(1)) if lang else None,
                      "stargazers_count": int(st.group(1)) if st else 0, "forks_count": None,
                      "updated_at": upd, "pushed_at": None, "created_at": None, "topics": topics,
                      "archived": "title=\"Archived\"" in p, "fork": None, "desc_truncated": desc.endswith("…")})
    return total, items

def web_slice(q, page):
    """网页搜索每页 10 条；取 API 第 page 页（100 条）对应的网页第 10p-9 .. 10p 页"""
    items = []; total = None
    for wp in range(10 * page - 9, 10 * page + 1):
        url = "https://github.com/search?" + urllib.parse.urlencode(
            {"q": q, "type": "repositories", "s": "stars", "o": "desc", "p": wp})
        for attempt in range(20):
            _throttle("web", WEB_GAP)
            code, body = _curl(url)
            if code == "200": break
            if code == "404": return {"total_count": total or 0, "items": items, "src": "web"}
            print("  web HTTP", code, flush=True)
            if code == "429": raise RuntimeError("web 429")
            time.sleep(10)
        else:
            raise RuntimeError("web failed " + q)
        t, its = parse_web(body)
        if t is not None: total = t
        items += its
        if len(its) < 10 or (total is not None and wp * 10 >= total): break
    return {"total_count": total or 0, "items": items, "src": "web"}

def get_slice(q, page=1):
    key = hashlib.md5(f"{q}|{page}".encode()).hexdigest()
    path = os.path.join(CACHE, key + ".json")
    if os.path.exists(path): return json.load(open(path))
    api_fail = 0
    for rnd in range(400):
        code, d = api_page(q, page)
        if d is not None:
            SOURCE_COUNT["api"] += 1
            json.dump(d, open(path, "w"), ensure_ascii=False); return d
        if code == "422":
            print("422", q, flush=True); return {"total_count": 0, "items": [], "src": "api"}
        api_fail += 1
        print("  api HTTP", code, flush=True)
        # API 连续失败多次才尝试网页搜索（网页搜索限速更严）
        if api_fail >= 3 and time.time() >= _block["web"]:
            _throttle("web", WEB_GAP)
            url = "https://github.com/search?" + urllib.parse.urlencode(
                {"q": q, "type": "repositories", "s": "stars", "o": "desc"})
            wcode, _ = _curl(url)
            if wcode == "200":
                try:
                    d = web_slice(q, page)
                    SOURCE_COUNT["web"] += 1
                    json.dump(d, open(path, "w"), ensure_ascii=False); return d
                except RuntimeError:
                    pass
            _block["web"] = time.time() + 180
        time.sleep(8)
    raise RuntimeError("all sources failed: " + q)
