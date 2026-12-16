#!/usr/bin/env python3
"""生成 index.html。

今日/本周/本月热门与 X 每日热门仍内嵌。
大型独立分类（ESP32、人体动作/体感等）写成 data/<id>.json，页面按需加载，
以减小首页体积；每日重建时只要对应 json 数据文件仍在，分类与缩略图会保留。
后续再加分类：在 CATALOGS 里追加一项并准备好 repos/zh/thumbs/meta 即可。
虚拟币预测核对：读取站点内快照 crypto_predictions.json（由 import_crypto.py 从核对结果生成），
写出 data/crypto.json 并输出独立标签；快照不存在时沿用已有 data/crypto.json。不参与每日刷新。
"""
from __future__ import annotations

import html
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

raw = json.load(open("raw_full.json"))
zh = json.load(open("zh.json"))
date = open("date.txt").read().strip() if os.path.exists("date.txt") else ""

xhot = json.load(open("x_hot.json")) if os.path.exists("x_hot.json") else None
labels = {
    "daily": ("今日热门", "今日新增"),
    "weekly": ("本周热门", "本周新增"),
    "monthly": ("本月热门", "本月新增"),
}

missing = [x["name"] for k in raw for x in raw[k] if not zh.get(x["name"])]
if missing:
    print("WARNING missing zh:", len(missing), missing)

# ---------- 可扩展独立分类（不进每日自动刷新抓取，但每日 build 会保留） ----------
# data_file: 生成到 data/<id>.json，页面懒加载
CATALOGS = [
    {
        "id": "esp32",
        "tab": "ESP32 机器人",
        "title": "ESP32 机器人",
        "repos": "esp32_repos.json",
        "zh": "zh_esp32.json",
        "thumbs": "esp32_thumbs.json",
        "meta": "esp32_meta.json",
        "placeholder_emoji": "🤖",
        "intro": (
            "来自 GitHub 仓库搜索（多组 ESP32 + 机器人关键词及 topic 组合，合并去重），"
            "筛选出用 ESP32 开发板开发的机器人项目，按总 star 数从高到低排列。"
            "本分类独立于今日/本周/本月热门。"
        ),
        "thumb_label": "机器人图片",
    },
    {
        "id": "motion",
        "tab": "人体动作 / 体感",
        "title": "人体动作检测 · 体感游戏",
        "repos": "motion_repos.json",
        "zh": "zh_motion.json",
        "thumbs": "motion_thumbs.json",
        "meta": "motion_meta.json",
        "placeholder_emoji": "🧍",
        "intro": (
            "GitHub 上人体姿态估计、动作识别、骨骼/关键点检测，以及摄像头/体感操控类游戏相关仓库；"
            "多组关键词与 topic 合并去重后筛选，按 star 从高到低。独立分类，不与热门榜混合。"
        ),
        "thumb_label": "姿态/体感图片",
    },
    # 预留：虚拟币博主预测核对 等，按同样结构追加即可
]


def load_json(path, default=None):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def table(key):
    rows = []
    for x in raw[key]:
        n = html.escape(x["name"])
        src = x.get("source", "trending")
        tag = (
            ""
            if src == "trending"
            else '<span class="src" title="来自按语言分类的 GitHub Trending 榜单">语言榜</span>'
        )
        desc = html.escape(zh.get(x["name"]) or x["desc"] or "暂无简介")
        rows.append(
            f'<tr data-src="{src}"><td class="rank">{x["rank"]}</td>'
            f'<td class="name"><a href="https://github.com/{n}" target="_blank" rel="noopener">{n}</a>{tag}'
            f'<div class="desc">{desc}</div><div class="mlang">{html.escape(x["lang"]) or "—"}</div></td>'
            f'<td>{html.escape(x["lang"]) or "—"}</td>'
            f'<td class="num">{x["stars"]}</td><td class="num up">+{x["period"]}</td></tr>'
        )
    pager = (
        '<div class="pager"><div class="pinfo"></div><div class="pbtns"></div>'
        '<label class="psize">每页 <select aria-label="每页显示数量">'
        '<option value="20" selected>20</option><option value="50">50</option>'
        '<option value="100">100</option></select> 个</label></div>'
    )
    return (
        f"<table><thead><tr><th>#</th><th>仓库 / 简介</th><th>语言</th>"
        f'<th class="num">总 star</th><th class="num">{labels[key][1]}</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>{pager}'
    )


PAGER = (
    '<div class="pager"><div class="pinfo"></div><div class="pbtns"></div>'
    '<label class="psize">每页 <select aria-label="每页显示数量">'
    '<option value="20" selected>20</option><option value="50">50</option>'
    '<option value="100">100</option></select> 个</label></div>'
)


def thumb_map(thumbs_obj):
    if not isinstance(thumbs_obj, dict):
        return {}
    t = thumbs_obj.get("thumbs") or thumbs_obj
    out = {}
    if not isinstance(t, dict):
        return out
    for k, v in t.items():
        if isinstance(v, dict) and v.get("url"):
            out[k] = {"url": v["url"], "alt": v.get("alt") or k}
        elif isinstance(v, str) and v.startswith("http"):
            out[k] = {"url": v, "alt": k}
    return out


def build_catalog_payload(cfg):
    repos = load_json(cfg["repos"])
    if repos is None:
        return None
    zh_map = load_json(cfg["zh"], {}) or {}
    thumbs_obj = load_json(cfg["thumbs"], {}) or {}
    meta = load_json(cfg["meta"], {}) or {}
    tmap = thumb_map(thumbs_obj)
    stats = thumbs_obj.get("stats") if isinstance(thumbs_obj, dict) else None
    rows = []
    for x in repos:
        fn = x["full_name"]
        th = tmap.get(fn)
        rows.append(
            {
                "rank": x.get("rank"),
                "full_name": fn,
                "desc": zh_map.get(fn) or "暂无简介",
                "lang": x.get("language") or "—",
                "stars": x.get("stargazers_count") or 0,
                "forks": x.get("forks_count"),
                "updated": (x.get("updated_at") or "")[:10] or "—",
                "thumb": th["url"] if th else None,
                "alt": (th.get("alt") if th else None) or fn,
            }
        )
    thumb_note = ""
    if isinstance(stats, dict) and stats.get("total"):
        thumb_note = (
            f"列表缩略图来自各仓库 README 中较能代表项目的一张图"
            f"（有图 {stats.get('with_image', 0)} 个，占位 {stats.get('placeholder', 0)} 个）；点击可放大。"
        )
    elif tmap:
        thumb_note = f"列表缩略图来自仓库 README；无合适图显示占位；点击可放大。"
    return {
        "id": cfg["id"],
        "title": cfg["title"],
        "count": len(repos),
        "fetched_at": meta.get("fetched_at", ""),
        "note": meta.get("note", ""),
        "intro": cfg["intro"],
        "thumb_note": thumb_note,
        "placeholder_emoji": cfg.get("placeholder_emoji") or "📦",
        "thumb_label": cfg.get("thumb_label") or "图片",
        "rows": rows,
    }


def write_catalog_data(payload):
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    path = data_dir / f"{payload['id']}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    return path, path.stat().st_size


def catalog_shell(cfg, payload):
    """面板外壳：表格由 JS 按需填充。"""
    cid = html.escape(cfg["id"])
    title = html.escape(cfg["title"])
    fetched = html.escape(payload.get("fetched_at") or "")
    intro = html.escape(payload.get("intro") or "")
    note = html.escape(payload.get("note") or "")
    thumb_note = html.escape(payload.get("thumb_note") or "")
    count = payload["count"]
    tab = f'<button class="tab" data-t="{cid}">{html.escape(cfg["tab"])}</button>'
    panel = (
        f'<section id="{cid}" class="panel catalog-panel" data-catalog="{cid}" data-src="data/{cid}.json" data-emoji="{html.escape(cfg.get("placeholder_emoji") or "📦")}">'
        f'<h2>{title} <span class="cat-stat">{count} 个仓库 · 按 star 从高到低'
        f'{(" · 数据抓取于 " + fetched + "（北京时间）") if fetched else ""}</span></h2>'
        f'<p class="cnote">{intro}{note} {thumb_note}</p>'
        f'<div class="cat-status">正在加载列表…</div>'
        f'<div class="cat-table-wrap" hidden>'
        f'<table><thead><tr><th>#</th><th>仓库 / 简介</th><th>语言</th>'
        f'<th class="num">总 star</th><th class="num">fork</th><th class="num">最近更新</th></tr></thead>'
        f'<tbody></tbody></table>{PAGER}</div></section>'
    )
    return tab, panel


def fmt_num(n):
    if n is None:
        return "—"
    if n >= 100000000:
        return f"{n/100000000:.1f}亿".replace(".0亿", "亿")
    if n >= 10000:
        return f"{n/10000:.1f}万".replace(".0万", "万")
    return str(n)


def xhot_panel():
    if not xhot or not xhot.get("items"):
        return "", ""
    items = xhot["items"]
    cats = xhot.get("categories") or []
    cards = []
    for x in items:
        u = html.escape(x["username"])
        name = html.escape(x["author_name"])
        cat = html.escape(x["category"])
        url = html.escape(x["url"])
        views = x.get("views")
        stats = (
            f'<span title="点赞 {x["likes"]:,}">❤ <b>{fmt_num(x["likes"])}</b> 点赞</span>'
            f'<span title="转发 {x["reposts"]:,}">🔁 <b>{fmt_num(x["reposts"])}</b> 转发</span>'
            f'<span title="回复 {x["replies"]:,}">💬 <b>{fmt_num(x["replies"])}</b> 回复</span>'
        )
        if views:
            stats += f'<span title="浏览 {views:,}">👁 <b>{fmt_num(views)}</b> 浏览</span>'
        cards.append(
            f'<article class="xcard" data-rank="{x["rank"]}" data-cat="{cat}">'
            f'<div class="xhead"><span class="xrank">#{x["rank"]}</span><span class="xcat">{cat}</span>'
            f'<span class="xtime">{html.escape(x["created_local"])}</span></div>'
            f'<div class="xauthor"><a href="https://x.com/{u}" target="_blank" rel="noopener">{name}</a> '
            f'<span class="xuser">@{u}</span></div>'
            f'<p class="xsum">{html.escape(x["summary"])}</p>'
            f'<blockquote class="xquote">{html.escape(x["excerpt"])}</blockquote>'
            f'<div class="xstats">{stats}</div>'
            f'<a class="xlink" href="{url}" target="_blank" rel="noopener">查看原帖 ↗</a></article>'
        )
    chips = f'<button class="xchip active" data-c="">全部 ({len(items)})</button>' + "".join(
        f'<button class="xchip" data-c="{html.escape(c["name"])}">{html.escape(c["name"])} ({c["count"]})</button>'
        for c in cats
    )
    views_sw = (
        '<div class="xviews"><button class="xview active" data-v="cat">按分类展示</button>'
        '<button class="xview" data-v="top">总榜 Top 20</button></div>'
    )
    stat = (
        f'共 {len(items)} 条 · 按分类展示 · 排序依据：{html.escape(xhot.get("sort_rule", "点赞数从高到低"))} · '
        f'更新于 {html.escape(xhot.get("updated_at", ""))} ({html.escape(xhot.get("timezone", ""))})'
    )
    win = xhot.get("window") or {}
    note = html.escape(xhot.get("method", ""))
    tab = '<button class="tab" data-t="xhot">X 每日热门</button>'
    panel = (
        f'<section id="xhot" class="panel"><h2>X 每日热门 <span id="xstat">{stat}</span></h2>'
        f'<p class="cnote">抓取范围：过去 24 小时（UTC {html.escape(win.get("start_utc","")[:16].replace("T"," "))} 至 '
        f'{html.escape(win.get("end_utc","")[:16].replace("T"," "))}）。{note}每日自动更新；独立于 GitHub 榜单。</p>'
        f'<div class="xbar"><div class="xchips">{chips}</div>{views_sw}</div>'
        f'<div id="xlist" class="xlist"></div><div id="xpool" hidden>{"".join(cards)}</div></section>'
    )
    return tab, panel


# ---------- 虚拟币预测核对（独立分类，按需加载 data/crypto.json；不参与每日刷新，不重新判定） ----------
CRYPTO_SRC = ROOT / "crypto_predictions.json"
CRYPTO_VERDICTS = ["正确", "错误", "尚未到期", "无法判定"]


def build_crypto():
    """返回 (tab, panel)。快照 crypto_predictions.json 存在时据此重写 data/crypto.json；
    快照缺失但 data/crypto.json 仍在时沿用已有文件；两者都没有则不输出该分类。"""
    data_path = ROOT / "data" / "crypto.json"
    snap = load_json(CRYPTO_SRC)
    if snap is not None:
        payload = dict(snap)
        payload["id"] = "crypto"
        data_path.parent.mkdir(exist_ok=True)
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    elif data_path.exists():
        payload = load_json(data_path)
    else:
        print("skip crypto (no crypto_predictions.json / data/crypto.json)")
        return "", ""
    total = payload["total_samples"]
    n_auth = payload["author_count"]
    totals = payload["verdict_totals"]
    checked = html.escape(payload.get("checked_at_beijing", "").replace(" Asia/Shanghai", ""))
    tab = '<button class="tab" data-t="crypto">虚拟币预测核对</button>'
    panel = (
        '<section id="crypto" class="panel crypto-panel" data-src="data/crypto.json">'
        f'<h2>虚拟币预测核对 <span>{total} 条样本 · {n_auth} 位博主'
        f'{(" · 核对时间 " + checked + "（北京时间）") if checked else ""}</span></h2>'
        '<div class="cat-status" id="crypto-status">正在加载核对结果…</div>'
        '<div id="crypto-body" hidden></div></section>'
    )
    data_sizes["crypto"] = data_path.stat().st_size
    print(f"crypto: {total} samples, {n_auth} authors, {totals} -> {data_path} ({data_sizes['crypto']} bytes)")
    return tab, panel


# Build catalogs
catalog_tabs = []
catalog_panels = []
catalog_ids = []
data_sizes = {}
for cfg in CATALOGS:
    payload = build_catalog_payload(cfg)
    if payload is None:
        print("skip catalog (no repos):", cfg["id"])
        continue
    path, size = write_catalog_data(payload)
    data_sizes[cfg["id"]] = size
    tab, panel = catalog_shell(cfg, payload)
    catalog_tabs.append(tab)
    catalog_panels.append(panel)
    catalog_ids.append(cfg["id"])
    print(f"catalog {cfg['id']}: {payload['count']} repos -> {path} ({size} bytes)")

xhot_tab, xhot_html = xhot_panel()
crypto_tab, crypto_html = build_crypto()

tabs = (
    "".join(
        f'<button class="tab{" active" if k == "daily" else ""}" data-t="{k}">{labels[k][0]}</button>'
        for k in labels
    )
    + "".join(catalog_tabs)
    + xhot_tab
    + crypto_tab
)
panels = (
    "".join(
        f'<section id="{k}" class="panel{" active" if k == "daily" else ""}">'
        f'<h2>{labels[k][0]} <span>{len(raw[k])} 个仓库</span></h2>{table(k)}</section>'
        for k in labels
    )
    + "".join(catalog_panels)
    + xhot_html
    + crypto_html
)

lightbox = (
    '<div id="lightbox" class="lightbox" hidden>'
    '<button type="button" class="lb-close" aria-label="关闭">×</button>'
    '<img class="lb-img" alt="放大预览">'
    "</div>"
)

catalog_ids_js = json.dumps(catalog_ids)


runtime_js = (ROOT / "page_runtime.js").read_text(encoding="utf-8")
runtime_js = runtime_js.replace("__KEYS__", json.dumps(list(labels))).replace(
    "__CATALOG_IDS__", catalog_ids_js
)

page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GitHub 热门仓库榜单</title>
<style>
:root{{--bg:#f6f8fa;--card:#fff;--text:#1f2328;--muted:#656d76;--border:#d0d7de;--accent:#0969da;--up:#1a7f37;--tag:#eaeef2}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0d1117;--card:#161b22;--text:#e6edf3;--muted:#8b949e;--border:#30363d;--accent:#58a6ff;--up:#3fb950;--tag:#21262d}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:1100px;margin:0 auto;padding:28px 16px 48px}}h1{{margin:0 0 6px;font-size:26px}}.meta{{color:var(--muted);margin-bottom:20px;font-size:14px;line-height:1.6}}
.tabs{{display:flex;gap:8px;margin-bottom:16px;flex-wrap:wrap}}.tab{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:8px 18px;border-radius:999px;font-size:15px;cursor:pointer}}.tab.active{{background:var(--accent);border-color:var(--accent);color:#fff}}
.panel{{display:none;background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:hidden}}.panel.active{{display:block}}
h2{{margin:0;padding:16px 18px;font-size:18px;border-bottom:1px solid var(--border)}}h2 span{{font-weight:400;color:var(--muted);font-size:13px;margin-left:8px}}
.cnote{{margin:0;padding:10px 18px;font-size:13px;color:var(--muted);line-height:1.55;border-bottom:1px solid var(--border);background:var(--bg)}}
table{{width:100%;border-collapse:collapse}}th,td{{padding:12px 14px;border-bottom:1px solid var(--border);vertical-align:top;text-align:left}}th{{font-size:12px;color:var(--muted);font-weight:600}}td.rank{{width:48px;color:var(--muted)}}td.num,th.num{{text-align:right;font-variant-numeric:tabular-nums}}td.up{{color:var(--up)}}
a{{color:var(--accent);text-decoration:none}}a:hover{{text-decoration:underline}}.desc{{margin-top:4px;color:var(--muted);font-size:13px;line-height:1.45}}.mlang{{display:none}}.src{{display:inline-block;margin-left:8px;padding:1px 8px;border-radius:999px;background:var(--tag);color:var(--muted);font-size:12px}}
.pager{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:12px 14px;border-top:1px solid var(--border);background:var(--bg)}}.pinfo{{color:var(--muted);font-size:13px}}.pbtns{{display:flex;gap:6px;flex-wrap:wrap;margin-left:auto}}.pbtns button{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:4px 10px;border-radius:8px;cursor:pointer}}.pbtns button.active,.pbtns button:hover{{border-color:var(--accent);color:var(--accent)}}.pbtns button:disabled{{opacity:.4;cursor:default}}.psize{{color:var(--muted);font-size:13px}}
.repo-line{{display:flex;gap:12px;align-items:flex-start}}.repo-main{{min-width:0;flex:1}}
.thumb-btn{{border:none;padding:0;background:transparent;cursor:zoom-in;border-radius:8px;overflow:hidden;flex:0 0 auto;width:56px;height:56px;box-shadow:inset 0 0 0 1px var(--border)}}.thumb-btn:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}.thumb{{width:56px;height:56px;object-fit:cover;display:block;background:var(--tag)}}
.thumb-ph{{display:inline-block;width:56px;height:56px;border-radius:8px;border:1px dashed var(--border);background:linear-gradient(135deg,var(--tag) 0%,var(--bg) 100%);flex:0 0 auto;position:relative}}.thumb-ph::after{{content:attr(data-emoji);position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:22px;opacity:.55}}
.lightbox{{position:fixed;inset:0;z-index:1000;background:rgba(0,0,0,.78);display:flex;align-items:center;justify-content:center;padding:24px;cursor:zoom-out}}.lightbox[hidden]{{display:none!important}}.lb-img{{max-width:min(960px,96vw);max-height:90vh;object-fit:contain;border-radius:8px;box-shadow:0 8px 40px rgba(0,0,0,.45);background:#111;cursor:default}}.lb-close{{position:fixed;top:14px;right:18px;width:40px;height:40px;border:none;border-radius:999px;background:rgba(255,255,255,.92);color:#111;font-size:28px;line-height:1;cursor:pointer;z-index:1001}}.lb-close:hover{{background:#fff}}
.cat-status{{padding:28px 18px;color:var(--muted);font-size:14px}}
.xbar{{padding:12px 18px;border-bottom:1px solid var(--border);display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}}.xchips{{display:flex;flex-wrap:wrap;gap:8px}}.xchip,.xview{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:4px 12px;border-radius:999px;font-size:13px;cursor:pointer}}.xchip.active,.xview.active{{background:var(--accent);border-color:var(--accent);color:#fff}}.xviews{{display:flex;gap:6px}}.xlist{{padding:12px;display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}}.xcard{{border:1px solid var(--border);border-radius:12px;padding:14px;background:var(--bg)}}.xhead{{display:flex;gap:8px;align-items:center;margin-bottom:8px;font-size:12px;color:var(--muted)}}.xrank{{font-weight:700;color:var(--text)}}.xcat{{padding:1px 8px;border-radius:999px;background:var(--tag)}}.xauthor{{margin-bottom:8px}}.xuser{{color:var(--muted);font-size:13px}}.xsum{{margin:0 0 8px;font-size:14px;line-height:1.5}}.xquote{{margin:0 0 10px;padding:8px 10px;border-left:3px solid var(--border);color:var(--muted);font-size:13px;line-height:1.45}}.xstats{{display:flex;flex-wrap:wrap;gap:10px;font-size:12px;color:var(--muted);margin-bottom:8px}}.xlink{{font-size:13px}}
.cv-cards{{display:flex;flex-wrap:wrap;gap:10px;padding:14px 18px;border-bottom:1px solid var(--border)}}.cv-card{{flex:1 1 120px;min-width:110px;border:1px solid var(--border);border-radius:10px;padding:10px 14px;background:var(--bg);font-size:13px;color:var(--muted)}}.cv-card b{{display:block;font-size:24px;color:var(--text);margin-top:2px;font-variant-numeric:tabular-nums}}.cv-note{{margin:0;padding:10px 18px;font-size:13px;line-height:1.6;color:var(--text);background:#fff8e1;border-bottom:1px solid var(--border)}}@media (prefers-color-scheme:dark){{.cv-note{{background:#2b2410}}}}.cv-note ul{{margin:4px 0 0;padding-left:18px}}.cv-sub{{margin:0;padding:12px 18px 6px;font-size:15px;font-weight:600}}.cv-authors-wrap{{overflow-x:auto;padding:0 18px 12px}}.cv-authors{{width:100%;border:1px solid var(--border);border-radius:8px;font-size:13px}}.cv-authors th,.cv-authors td{{padding:7px 10px}}.cv-authors td.num,.cv-authors th.num{{text-align:right}}.cv-authors button.cv-alink{{border:none;background:none;color:var(--accent);cursor:pointer;padding:0;font:inherit}}.cv-authors button.cv-alink:hover{{text-decoration:underline}}.cv-authors .cv-reason{{color:var(--muted);font-size:12px;margin-top:2px}}.cv-filters{{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;padding:12px 18px;border-top:1px solid var(--border);border-bottom:1px solid var(--border);background:var(--bg);font-size:13px;color:var(--muted)}}.cv-filters select{{font:inherit;color:var(--text);background:var(--card);border:1px solid var(--border);border-radius:8px;padding:4px 8px;max-width:100%}}.cv-chips{{display:flex;flex-wrap:wrap;gap:6px}}.cv-chip{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:4px 12px;border-radius:999px;font-size:13px;cursor:pointer}}.cv-chip.active{{background:var(--accent);border-color:var(--accent);color:#fff}}.cv-reset{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:4px 10px;border-radius:8px;cursor:pointer;font-size:13px}}.cv-list{{display:grid;gap:10px;padding:12px 18px}}.cv-item{{border:1px solid var(--border);border-radius:10px;padding:12px 14px;background:var(--card)}}.cv-head{{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-size:13px;color:var(--muted);margin-bottom:6px}}.cv-head .cv-author{{font-weight:600;color:var(--text);font-size:14px}}.cv-asset{{padding:1px 8px;border-radius:999px;background:var(--tag);font-size:12px}}.cv-badge{{margin-left:auto;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:600;border:1px solid currentColor}}.cv-ok{{color:#1a7f37}}.cv-bad{{color:#cf222e}}.cv-pend{{color:#9a6700}}.cv-unk{{color:var(--muted)}}@media (prefers-color-scheme:dark){{.cv-ok{{color:#3fb950}}.cv-bad{{color:#f85149}}.cv-pend{{color:#d29922}}}}.cv-sum{{margin:0 0 6px;font-size:15px;line-height:1.5}}.cv-quote{{margin:0 0 6px;padding:6px 10px;border-left:3px solid var(--border);color:var(--muted);font-size:13px;line-height:1.45;white-space:pre-wrap;word-break:break-word}}.cv-meta{{font-size:13px;color:var(--muted);line-height:1.5;margin-bottom:4px}}.cv-evi{{font-size:13px;line-height:1.55;margin:4px 0}}.cv-evi b,.cv-meta b{{color:var(--text);font-weight:600}}.cv-fix{{font-size:12px;color:var(--muted);line-height:1.5;margin-top:4px}}.cv-link{{font-size:13px;display:inline-block;margin-top:4px}}.cv-empty{{padding:20px 18px;color:var(--muted)}}footer{{margin-top:18px;color:var(--muted);font-size:13px;line-height:1.6}}
@media (max-width:640px){{.thumb,.thumb-ph,.thumb-btn .thumb{{width:44px;height:44px}}.thumb-btn,.thumb-ph{{width:44px;height:44px}}.repo-line{{gap:8px}}
th:nth-child(3),td:nth-child(3),.catalog-panel th:nth-child(n+5),.catalog-panel td:nth-child(n+5){{display:none}}.mlang{{display:block;margin-top:4px;font-size:12px;color:var(--muted)}}th,td{{padding:10px 8px}}.pager{{padding:10px 8px}}.pbtns{{margin-left:0}}
.cv-cards,.cv-list,.cv-authors-wrap,.cv-filters{{padding-left:10px;padding-right:10px}}.cv-card{{flex:1 1 40%;min-width:0}}.cv-badge{{margin-left:0}}.cv-authors .cv-reason{{display:none}}}}
</style></head><body><div class="wrap"><h1>GitHub 热门仓库榜单</h1><div class="meta">数据来自 GitHub Trending，更新于 {html.escape(date)}（北京时间）<br>每个榜单先列出 GitHub Trending 全语言总榜（保持原顺序），再用各编程语言的 Trending 榜单去重补充，补充部分按该时段新增 star 数从高到低排列，每类最多 100 个。带“语言榜”标记的仓库来自语言分类榜。ESP32 / 人体动作等独立分类按需加载，不混入热门榜。</div><div class="tabs">{tabs}</div>{panels}{lightbox}<footer>每个工作日早上自动更新。标有“语言榜”的仓库不在全语言总榜中，而是来自对应语言的 Trending 榜单。独立分类数据在每日重建时保留。</footer></div>
<script>
(function(){{
{runtime_js}
}})();
</script></body></html>"""

out = ROOT / "index.html"
out.write_text(page, encoding="utf-8")
print("index.html", out.stat().st_size, "data_sizes", data_sizes)
print({k: len(raw[k]) for k in raw})
