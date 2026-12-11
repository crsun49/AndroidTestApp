#!/usr/bin/env python3
"""为 esp32_repos.json 中的仓库生成精简中文简介，写入 zh_esp32.json。
- 没有描述的写“暂无简介”
- 描述本身是中文的，直接精简
- 其他语言：优先用 Google 翻译公开接口（支持自动识别语言），失败时用 MyMemory，再用本地 Argos 翻译
- 翻译缓存 zh_esp32_cache.json，可重复运行，只翻译新增/变化的描述
- 人工润色的简介放在 zh_esp32_overrides.json（优先级最高）"""
import json, os, re, sys, time, hashlib, urllib.parse, subprocess

BASE = os.path.dirname(os.path.abspath(__file__))
def P(f): return os.path.join(BASE, f)

repos = json.load(open(P("esp32_repos.json")))
cache = json.load(open(P("zh_esp32_cache.json"))) if os.path.exists(P("zh_esp32_cache.json")) else {}
if "--redo-argos" in sys.argv:
    cache = {k: v for k, v in cache.items() if v.get("engine") != "argos"}
overrides = json.load(open(P("zh_esp32_overrides.json"))) if os.path.exists(P("zh_esp32_overrides.json")) else {}

def clean(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def is_chinese(s):
    cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
    letters = len(re.findall(r"[A-Za-z]", s))
    return cjk >= 4 and cjk >= letters * 0.5

def key(s): return hashlib.md5(s.encode()).hexdigest()

MM_STATE = {"blocked": False, "last": 0.0}
G_STATE = {"blocked": False, "fails": 0}
def google(s):
    """Google 翻译公开接口（dict-chrome-ex），支持自动识别语言"""
    if G_STATE["blocked"]: return None
    for attempt in range(4):
        r = subprocess.run(["curl", "-s", "-m", "30", "-X", "POST",
                            "https://translate.googleapis.com/translate_a/t?client=dict-chrome-ex&sl=auto&tl=zh-CN",
                            "--data-urlencode", "q=" + s[:1500]], capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            txt = d[0][0] if isinstance(d[0], list) else d[0]
            if isinstance(txt, str) and txt.strip():
                G_STATE["fails"] = 0
                return txt
        except Exception:
            pass
        time.sleep(2 + attempt * 3)
    G_STATE["fails"] += 1
    if G_STATE["fails"] >= 10:
        print("google translate unavailable, falling back", flush=True)
        G_STATE["blocked"] = True
    return None
MM_FAILS = {"consec": 0}
def mymemory(s):
    if MM_STATE["blocked"]: return None
    for attempt in range(8):
        w = 0.6 - (time.time() - MM_STATE["last"])
        if w > 0: time.sleep(w)
        MM_STATE["last"] = time.time()
        pair = "Autodetect|zh-CN" if attempt % 2 == 0 else "en|zh-CN"
        url = "https://api.mymemory.translated.net/get?" + urllib.parse.urlencode({"q": s[:480], "langpair": pair})
        r = subprocess.run(["curl", "-s", "-m", "30", url], capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
        except ValueError:
            time.sleep(2); continue
        txt = d.get("responseData", {}).get("translatedText") or ""
        if str(d.get("responseStatus")) == "200" and re.search(r"[\u4e00-\u9fff]", txt) and "MYMEMORY WARNING" not in txt.upper():
            MM_FAILS["consec"] = 0
            return txt
        # 429 额度提示在不同出口 IP 上间歇出现，重试；连续多次失败才停用
        MM_FAILS["consec"] += 1
        if MM_FAILS["consec"] >= 60:
            print("mymemory unavailable:", d.get("responseStatus"), str(d.get("responseDetails"))[:80], flush=True)
            MM_STATE["blocked"] = True
            return None
        time.sleep(1.5)
    return None

_argos = None
def argos(s):
    global _argos
    if _argos is None:
        import argostranslate.translate as t
        _argos = t
    # 非英文先转英文
    src = s
    if len(re.findall(r"[A-Za-z]", s)) < 3:
        return s
    return _argos.translate(s, "en", "zh")

POST = [
    (r"四重奏", "四足"), (r"四元组", "四足"), (r"丙烯", "加速度计"), (r"伺服器", "伺服电机"),
    (r"反动运动", "逆运动学"), (r"超音速传感器", "超声波传感器"), (r"超音速", "超声波"),
    (r",", "，"), (r"\s+，", "，"), (r"\(\s*", "（"), (r"\s*\)", "）"),
    (r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", ""),
]
def polish(s):
    s = s.strip()
    for a, b in POST:
        s = re.sub(a, b, s)
    return s

def prefer_chinese_part(src, zh):
    """描述本身是中英双语时，优先取其中的中文部分"""
    for text in (src, zh or ""):
        if len(re.findall(r"[\u4e00-\u9fff]", text)) >= 4 and len(re.findall(r"[A-Za-z]", text)) >= 10:
            segs = re.split(r"\s*[|｜]\s*|(?<=[。！？])\s+", text)
            # 括号内的中文
            segs += re.findall(r"[（(]([^()（）]*[\u4e00-\u9fff][^()（）]*)[)）]", text)
            good = []
            for g in segs:
                g = g.strip()
                cjk = len(re.findall(r"[\u4e00-\u9fff]", g)); lat = len(re.findall(r"[A-Za-z]", g))
                if cjk >= 4 and cjk >= lat * 0.6:
                    good.append(g)
            if good:
                best = max(good, key=len)
                return best
    return zh

def shorten(s, limit=70):
    s = s.strip()
    if len(s) <= limit: return s
    # 取前面的完整句子
    parts = re.split(r"(?<=[。！？!?；;])\s*", s)
    out = ""
    for p in parts:
        if not p: continue
        if len(out) + len(p) > limit: break
        out += p
    if len(out) >= 15: return out
    cut = s[:limit]
    m = max(cut.rfind("，"), cut.rfind("、"), cut.rfind(" "))
    if m >= 20: cut = cut[:m]
    return cut.rstrip("，、, ") + "…"

def main():
    use_mm = "--no-mymemory" not in sys.argv
    todo = []
    for x in repos:
        d = clean(x.get("description") or "")
        if not d or is_chinese(d): continue
        k = key(d)
        if k not in cache: todo.append((k, d))
    # 去重
    todo = list(dict(todo).items())
    print("to translate:", len(todo), flush=True)
    from concurrent.futures import ThreadPoolExecutor
    workers = int(os.environ.get("MM_WORKERS", "6"))
    def work(item):
        k, d = item
        zh = google(d)
        if zh: return k, d, zh, "google"
        zh = mymemory(d) if use_mm else None
        if zh: return k, d, zh, "mymemory"
        return k, d, None, None
    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for k, d, zh, src in ex.map(work, todo):
            if zh is None:
                try:
                    zh = argos(d); src = "argos"
                except Exception:
                    continue  # 翻译失败：不写入缓存，下次运行重试
            cache[k] = {"src": d, "zh": zh, "engine": src}
            done += 1
            if done % 50 == 0:
                json.dump(cache, open(P("zh_esp32_cache.json"), "w"), ensure_ascii=False, indent=0)
                print(done, "/", len(todo), src, d[:50], "=>", zh[:50], flush=True)
    json.dump(cache, open(P("zh_esp32_cache.json"), "w"), ensure_ascii=False, indent=0)
    out = {}
    for x in repos:
        n = x["full_name"]
        d = clean(x.get("description") or "")
        if n in overrides:
            out[n] = overrides[n]; continue
        if not d:
            out[n] = "暂无简介"; continue
        if is_chinese(d):
            out[n] = shorten(d); continue
        c = cache.get(key(d))
        if c and c.get("zh"):
            z = prefer_chinese_part(d, c["zh"])
            out[n] = shorten(polish(z))
        else:
            out[n] = shorten(d)
    json.dump(out, open(P("zh_esp32.json"), "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    print("written", len(out), Counter(v["engine"] for v in cache.values()))

if __name__ == "__main__":
    main()
