import json, html, os
raw = json.load(open('raw_full.json'))
zh = json.load(open('zh.json'))
date = open('date.txt').read().strip() if os.path.exists('date.txt') else ""

# ESP32 机器人分类（独立数据，不与日/周/月热门混合）
esp32 = json.load(open('esp32_repos.json')) if os.path.exists('esp32_repos.json') else None
zh_esp32 = json.load(open('zh_esp32.json')) if os.path.exists('zh_esp32.json') else {}
esp32_meta = json.load(open('esp32_meta.json')) if os.path.exists('esp32_meta.json') else {}
esp32_thumbs = json.load(open('esp32_thumbs.json')) if os.path.exists('esp32_thumbs.json') else {}
esp32_thumb_map = (esp32_thumbs.get('thumbs') or {}) if isinstance(esp32_thumbs, dict) else {}
if esp32 is not None:
    miss = [x['full_name'] for x in esp32 if x['full_name'] not in zh_esp32]
    if miss:
        print("WARNING missing zh_esp32:", len(miss), miss[:20])
# X 每日热门（独立数据 x_hot.json，不存在时自动跳过）
xhot = json.load(open('x_hot.json')) if os.path.exists('x_hot.json') else None
labels = {"daily": ("今日热门", "今日新增"), "weekly": ("本周热门", "本周新增"), "monthly": ("本月热门", "本月新增")}

missing = [x['name'] for k in raw for x in raw[k] if not zh.get(x['name'])]
if missing:
    print("WARNING missing zh:", len(missing), missing)

def table(key):
    rows = []
    for x in raw[key]:
        n = html.escape(x['name'])
        src = x.get('source', 'trending')
        tag = '' if src == 'trending' else '<span class="src" title="来自按语言分类的 GitHub Trending 榜单">语言榜</span>'
        desc = html.escape(zh.get(x['name']) or x['desc'] or "暂无简介")
        rows.append(f'''<tr data-src="{src}"><td class="rank">{x['rank']}</td><td class="name"><a href="https://github.com/{n}" target="_blank" rel="noopener">{n}</a>{tag}<div class="desc">{desc}</div><div class="mlang">{html.escape(x['lang']) or "—"}</div></td><td>{html.escape(x['lang']) or "—"}</td><td class="num">{x['stars']}</td><td class="num up">+{x['period']}</td></tr>''')
    pager = f'''<div class="pager"><div class="pinfo"></div><div class="pbtns"></div><label class="psize">每页 <select aria-label="每页显示数量"><option value="20" selected>20</option><option value="50">50</option><option value="100">100</option></select> 个</label></div>'''
    return f'''<table><thead><tr><th>#</th><th>仓库 / 简介</th><th>语言</th><th class="num">总 star</th><th class="num">{labels[key][1]}</th></tr></thead><tbody>{"".join(rows)}</tbody></table>{pager}'''

PAGER = '''<div class="pager"><div class="pinfo"></div><div class="pbtns"></div><label class="psize">每页 <select aria-label="每页显示数量"><option value="20" selected>20</option><option value="50">50</option><option value="100">100</option></select> 个</label></div>'''

def esp32_thumb_html(full_name):
    """标题前缩略图：有图用远程 URL（懒加载），无图用占位。"""
    info = esp32_thumb_map.get(full_name) or {}
    url = info.get('url') if isinstance(info, dict) else None
    alt = html.escape((info.get('alt') if isinstance(info, dict) else None) or full_name)
    if url:
        u = html.escape(url, quote=True)
        return (
            f'<button type="button" class="thumb-btn" data-full="{u}" aria-label="查看 {alt} 大图">'
            f'<img class="thumb" data-src="{u}" alt="{alt}" width="56" height="56" decoding="async">'
            f'</button>'
        )
    return '<span class="thumb thumb-ph" title="暂无机器人图片" aria-hidden="true"></span>'

def esp32_panel():
    if esp32 is None:
        return "", ""
    rows = []
    for x in esp32:
        n = html.escape(x['full_name'])
        desc = html.escape(zh_esp32.get(x['full_name']) or "暂无简介")
        lang = html.escape(x.get('language') or "") or "—"
        forks = x.get('forks_count')
        forks = "—" if forks is None else str(forks)
        upd = (x.get('updated_at') or "")[:10] or "—"
        thumb = esp32_thumb_html(x['full_name'])
        rows.append(
            f'''<tr><td class="rank">{x['rank']}</td>'''
            f'''<td class="name"><div class="repo-line">{thumb}<div class="repo-main">'''
            f'''<a href="https://github.com/{n}" target="_blank" rel="noopener">{n}</a>'''
            f'''<div class="desc">{desc}</div><div class="mlang">{lang}</div></div></div></td>'''
            f'''<td>{lang}</td><td class="num">{x['stargazers_count']}</td>'''
            f'''<td class="num">{forks}</td><td class="num">{upd}</td></tr>'''
        )
    fetched = html.escape(esp32_meta.get('fetched_at', ''))
    note = html.escape(esp32_meta.get('note', ''))
    stats = esp32_thumbs.get('stats') if isinstance(esp32_thumbs, dict) else None
    thumb_note = ''
    if isinstance(stats, dict) and stats.get('total'):
        thumb_note = (
            f" 列表缩略图来自各仓库 README 中最像机器人外观的一张图"
            f"（有图 {stats.get('with_image', 0)} 个，占位 {stats.get('placeholder', 0)} 个）；"
            f"点击可放大查看。"
        )
    tab = '<button class="tab" data-t="esp32">ESP32 机器人</button>'
    panel = (
        f'''<section id="esp32" class="panel"><h2>ESP32 机器人 <span>{len(esp32)} 个仓库 · 按 star 从高到低 · 数据抓取于 {fetched}（北京时间）</span></h2>'''
        f'''<p class="cnote">来自 GitHub 仓库搜索（多组 ESP32 + 机器人关键词及 topic 组合，合并去重），筛选出用 ESP32 开发板开发的机器人项目，按总 star 数从高到低排列。本分类独立于今日/本周/本月热门。{note}{thumb_note}</p>'''
        f'''<table><thead><tr><th>#</th><th>仓库 / 简介</th><th>语言</th><th class="num">总 star</th><th class="num">fork</th><th class="num">最近更新</th></tr></thead>'''
        f'''<tbody>{"".join(rows)}</tbody></table>{PAGER}</section>'''
        '''<div id="lightbox" class="lightbox" hidden>'''
        '''<button type="button" class="lb-close" aria-label="关闭">×</button>'''
        '''<img class="lb-img" alt="放大预览">'''
        '''</div>'''
    )
    return tab, panel

esp32_tab, esp32_html = esp32_panel()

def fmt_num(n):
    if n is None:
        return "—"
    if n >= 100000000:
        return f"{n/100000000:.1f}亿".replace(".0亿","亿")
    if n >= 10000:
        return f"{n/10000:.1f}万".replace(".0万","万")
    return str(n)

def xhot_panel():
    if not xhot or not xhot.get('items'):
        return "", ""
    items = xhot['items']
    cats = xhot.get('categories') or []
    cards = []
    for x in items:
        u = html.escape(x['username'])
        name = html.escape(x['author_name'])
        cat = html.escape(x['category'])
        url = html.escape(x['url'])
        views = x.get('views')
        stats = (f'<span title="点赞 {x["likes"]:,}">❤ <b>{fmt_num(x["likes"])}</b> 点赞</span>'
                 f'<span title="转发 {x["reposts"]:,}">🔁 <b>{fmt_num(x["reposts"])}</b> 转发</span>'
                 f'<span title="回复 {x["replies"]:,}">💬 <b>{fmt_num(x["replies"])}</b> 回复</span>')
        if views:
            stats += f'<span title="浏览 {views:,}">👁 <b>{fmt_num(views)}</b> 浏览</span>'
        cards.append(f'''<article class="xcard" data-rank="{x['rank']}" data-cat="{cat}"><div class="xhead"><span class="xrank">#{x['rank']}</span><span class="xcat">{cat}</span><span class="xtime">{html.escape(x['created_local'])}</span></div><div class="xauthor"><a href="https://x.com/{u}" target="_blank" rel="noopener">{name}</a> <span class="xuser">@{u}</span></div><p class="xsum">{html.escape(x['summary'])}</p><blockquote class="xquote">{html.escape(x['excerpt'])}</blockquote><div class="xstats">{stats}</div><a class="xlink" href="{url}" target="_blank" rel="noopener">查看原帖 ↗</a></article>''')
    chips = f'<button class="xchip active" data-c="">全部 ({len(items)})</button>' + "".join(f'<button class="xchip" data-c="{html.escape(c["name"])}">{html.escape(c["name"])} ({c["count"]})</button>' for c in cats)
    views_sw = '<div class="xviews"><button class="xview active" data-v="cat">按分类展示</button><button class="xview" data-v="top">总榜 Top 20</button></div>'
    stat = f'共 {len(items)} 条 · 按分类展示 · 排序依据：{html.escape(xhot.get("sort_rule", "点赞数从高到低"))} · 更新于 {html.escape(xhot.get("updated_at", ""))} ({html.escape(xhot.get("timezone", ""))})'
    win = xhot.get('window') or {}
    note = html.escape(xhot.get('method', ''))
    tab = '<button class="tab" data-t="xhot">X 每日热门</button>'
    panel = f'''<section id="xhot" class="panel"><h2>X 每日热门 <span id="xstat">{stat}</span></h2><p class="cnote">抓取范围：过去 24 小时（UTC {html.escape(win.get('start_utc','')[:16].replace('T',' '))} 至 {html.escape(win.get('end_utc','')[:16].replace('T',' '))}）。{note}每日自动更新；独立于 GitHub 榜单。</p><div class="xbar"><div class="xchips">{chips}</div>{views_sw}</div><div id="xlist" class="xlist"></div><div id="xpool" hidden>{"".join(cards)}</div></section>'''
    return tab, panel

xhot_tab, xhot_html = xhot_panel()


tabs = "".join(f'<button class="tab{" active" if k == "daily" else ""}" data-t="{k}">{labels[k][0]}</button>' for k in labels) + esp32_tab + xhot_tab
panels = "".join(f'<section id="{k}" class="panel{" active" if k == "daily" else ""}"><h2>{labels[k][0]} <span>{len(raw[k])} 个仓库</span></h2>{table(k)}</section>' for k in labels) + esp32_html + xhot_html

page = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GitHub 热门仓库榜单</title>
<style>
:root{{--bg:#f6f8fa;--card:#fff;--text:#1f2328;--muted:#656d76;--border:#d0d7de;--accent:#0969da;--up:#1a7f37;--tag:#eaeef2}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0d1117;--card:#161b22;--text:#e6edf3;--muted:#8b949e;--border:#30363d;--accent:#58a6ff;--up:#3fb950;--tag:#21262d}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:1100px;margin:0 auto;padding:28px 16px 48px}}h1{{margin:0 0 6px;font-size:26px}}.meta{{color:var(--muted);margin-bottom:20px;font-size:14px;line-height:1.6}}
.tabs{{display:flex;gap:8px;margin-bottom:16px;flex-wrap:wrap}}.tab{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:8px 18px;border-radius:999px;font-size:15px;cursor:pointer}}.tab.active{{background:var(--accent);border-color:var(--accent);color:#fff}}
.panel{{display:none;background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:hidden}}.panel.active{{display:block}}
h2{{margin:0;padding:16px 18px;font-size:18px;border-bottom:1px solid var(--border)}}h2 span{{font-size:13px;color:var(--muted);font-weight:normal;margin-left:8px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{padding:12px 14px;text-align:left;vertical-align:top;border-bottom:1px solid var(--border)}}th{{color:var(--muted);font-weight:600;font-size:13px}}tbody tr:last-child td{{border-bottom:none}}
.rank{{color:var(--muted);width:44px}}.name a{{color:var(--accent);font-weight:600;text-decoration:none;word-break:break-all}}.name a:hover{{text-decoration:underline}}.desc{{color:var(--muted);margin-top:4px;line-height:1.5}}
.src{{display:inline-block;margin-left:6px;padding:0 6px;border-radius:999px;background:var(--tag);color:var(--muted);font-size:11px;vertical-align:1px}}
.mlang{{display:none}}
.cnote{{margin:0;padding:10px 18px;color:var(--muted);font-size:13px;line-height:1.6;border-bottom:1px solid var(--border)}}
.num{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}.up{{color:var(--up)}}
.pager{{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:12px 16px;border-top:1px solid var(--border);font-size:13px;color:var(--muted)}}
.pbtns{{display:flex;gap:4px;flex-wrap:wrap;margin-left:auto}}
.pbtns button{{min-width:34px;padding:5px 9px;border:1px solid var(--border);background:var(--card);color:var(--text);border-radius:6px;cursor:pointer;font-size:13px}}
.pbtns button.cur{{background:var(--accent);border-color:var(--accent);color:#fff}}
.pbtns button:disabled{{opacity:.45;cursor:default}}.pbtns .gap{{padding:5px 2px}}
.psize select{{border:1px solid var(--border);background:var(--card);color:var(--text);border-radius:6px;padding:4px 6px;font-size:13px}}
.xbar{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;padding:12px 18px;border-bottom:1px solid var(--border)}}
.xchips,.xviews{{display:flex;flex-wrap:wrap;gap:6px}}.xchip,.xview{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:5px 12px;border-radius:999px;font-size:13px;cursor:pointer}}.xchip.active,.xview.active{{background:var(--accent);border-color:var(--accent);color:#fff}}
.xlist{{padding:6px 18px 18px}}.xgroup h3{{margin:18px 0 10px;font-size:16px}}.xgroup h3 span{{font-size:12px;color:var(--muted);font-weight:normal;margin-left:6px}}
.xgrid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:12px;margin-top:12px}}.xgroup .xgrid{{margin-top:0}}
.xcard{{border:1px solid var(--border);border-radius:10px;padding:12px 14px;background:var(--bg);display:flex;flex-direction:column;gap:8px;min-width:0}}
.xhead{{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--muted)}}.xrank{{font-weight:700;color:var(--accent);font-size:15px}}.xcat{{background:var(--tag);padding:1px 8px;border-radius:999px}}.xtime{{margin-left:auto}}
.xauthor{{font-size:14px;overflow-wrap:anywhere}}.xauthor a{{color:var(--accent);font-weight:600;text-decoration:none}}.xauthor a:hover{{text-decoration:underline}}.xuser{{color:var(--muted)}}
.xsum{{margin:0;line-height:1.6;font-size:14px;overflow-wrap:anywhere}}.xquote{{margin:0;padding:6px 10px;border-left:3px solid var(--border);color:var(--muted);font-size:12.5px;line-height:1.5;overflow-wrap:anywhere;max-height:6.2em;overflow:hidden}}
.xstats{{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12.5px;color:var(--muted)}}.xstats b{{color:var(--text);font-weight:600}}.xlink{{color:var(--accent);font-size:13px;text-decoration:none;margin-top:auto}}.xlink:hover{{text-decoration:underline}}
.xempty{{padding:20px;color:var(--muted)}}
#xhot h2 span{{display:inline-block;line-height:1.5}}
@media (max-width:640px){{.xlist{{padding:4px 10px 14px}}.xbar{{padding:10px}}.xgrid{{grid-template-columns:1fr}}}}
footer{{color:var(--muted);font-size:13px;margin-top:18px;line-height:1.6}}
.repo-line{{display:flex;align-items:flex-start;gap:10px;min-width:0}}.repo-main{{min-width:0;flex:1}}.thumb-btn{{display:block;padding:0;border:1px solid var(--border);border-radius:8px;background:var(--tag);cursor:zoom-in;flex:0 0 auto;overflow:hidden;line-height:0}}.thumb-btn:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}.thumb{{width:56px;height:56px;object-fit:cover;display:block;background:var(--tag)}}.thumb-ph{{display:inline-block;width:56px;height:56px;border-radius:8px;border:1px dashed var(--border);background:linear-gradient(135deg,var(--tag) 0%,var(--bg) 100%);flex:0 0 auto;position:relative}}.thumb-ph::after{{content:"🤖";position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:22px;opacity:.55}}.lightbox{{position:fixed;inset:0;z-index:1000;background:rgba(0,0,0,.78);display:flex;align-items:center;justify-content:center;padding:24px;cursor:zoom-out}}.lightbox[hidden]{{display:none!important}}.lb-img{{max-width:min(960px,96vw);max-height:90vh;object-fit:contain;border-radius:8px;box-shadow:0 8px 40px rgba(0,0,0,.45);background:#111;cursor:default}}.lb-close{{position:fixed;top:14px;right:18px;width:40px;height:40px;border:none;border-radius:999px;background:rgba(255,255,255,.92);color:#111;font-size:28px;line-height:1;cursor:pointer;z-index:1001}}.lb-close:hover{{background:#fff}}@media (max-width:640px){{.thumb,.thumb-ph,.thumb-btn .thumb{{width:44px;height:44px}}.thumb-btn,.thumb-ph{{width:44px;height:44px}}.repo-line{{gap:8px}}}}@media (max-width:640px){{th:nth-child(3),td:nth-child(3),#esp32 th:nth-child(n+5),#esp32 td:nth-child(n+5){{display:none}}.mlang{{display:block;margin-top:4px;font-size:12px;color:var(--muted)}}th,td{{padding:10px 8px}}.pager{{padding:10px 8px}}.pbtns{{margin-left:0}}}}
</style></head><body><div class="wrap"><h1>GitHub 热门仓库榜单</h1><div class="meta">数据来自 GitHub Trending，更新于 {date}（北京时间）<br>每个榜单先列出 GitHub Trending 全语言总榜（保持原顺序），再用各编程语言的 Trending 榜单去重补充，补充部分按该时段新增 star 数从高到低排列，每类最多 100 个。带“语言榜”标记的仓库来自语言分类榜。</div><div class="tabs">{tabs}</div>{panels}<footer>每个工作日早上自动更新。标有“语言榜”的仓库不在全语言总榜中，而是来自对应语言的 Trending 榜单。</footer></div>
<script>
(function(){{
const KEYS=['daily','weekly','monthly'{",'esp32'" if esp32 is not None else ""}{",'xhot'" if xhot_tab else ""}], PAGED=KEYS.filter(k=>k!=='xhot'), SIZES=[20,50,100], DEFAULT_SIZE=20;
const tabs=[...document.querySelectorAll('.tab')];
const state={{}};
PAGED.forEach(k=>{{const p=document.getElementById(k);state[k]={{page:1,size:DEFAULT_SIZE,rows:[...p.querySelectorAll('tbody tr')],panel:p}};}});
let cur='daily';
function pages(k){{const s=state[k];return Math.max(1,Math.ceil(s.rows.length/s.size));}}
function pageList(p,n){{
  if(n<=7) return Array.from({{length:n}},(_,i)=>i+1);
  const set=new Set([1,n,p-1,p,p+1]); if(p<=3)[2,3,4].forEach(x=>set.add(x)); if(p>=n-2)[n-3,n-2,n-1].forEach(x=>set.add(x));
  const arr=[...set].filter(x=>x>=1&&x<=n).sort((a,b)=>a-b), out=[];
  arr.forEach((x,i)=>{{if(i&&x-arr[i-1]>1)out.push('…');out.push(x);}}); return out;
}}
function render(k){{
  const s=state[k], n=pages(k); s.page=Math.min(Math.max(1,s.page),n);
  const a=(s.page-1)*s.size, b=Math.min(a+s.size,s.rows.length);
  s.rows.forEach((r,i)=>{{const on=(i>=a&&i<b);r.style.display=on?'':'none';if(on&&s.panel.classList.contains('active'))loadThumbs(r);else unloadThumbs(r);}});
  const pg=s.panel.querySelector('.pager');
  pg.querySelector('.pinfo').textContent='第 '+s.page+' / '+n+' 页 · 显示第 '+(s.rows.length?a+1:0)+'–'+b+' 名 · 共 '+s.rows.length+' 个仓库';
  const box=pg.querySelector('.pbtns'); box.innerHTML='';
  const mk=(txt,go,opt)=>{{const btn=document.createElement('button');btn.textContent=txt;Object.assign(btn,opt||{{}});btn.onclick=()=>{{s.page=go;render(k);writeHash();scrollTop(k);}};box.appendChild(btn);return btn;}};
  mk('上一页',s.page-1,{{disabled:s.page<=1}});
  pageList(s.page,n).forEach(x=>{{if(x==='…'){{const g=document.createElement('span');g.className='gap';g.textContent='…';box.appendChild(g);}}else{{const btn=mk(String(x),x);if(x===s.page){{btn.className='cur';btn.setAttribute('aria-current','page');}}}}}});
  mk('下一页',s.page+1,{{disabled:s.page>=n}});
  pg.querySelector('select').value=String(s.size);
}}
function scrollTop(k){{const top=state[k].panel.getBoundingClientRect().top+window.scrollY-12; if(window.scrollY>top)window.scrollTo({{top:top}});}}
function writeHash(){{let h='#'+cur;const q=[];if(cur==='xhot'){{if(xs.c)q.push('c='+encodeURIComponent(xs.c));if(xs.v!=='cat')q.push('v=top');if(q.length)h+='&'+q.join('&');if(location.hash!==h)history.replaceState(null,'',h);return;}}const s=state[cur];if(s.page>1)q.push('p='+s.page);if(s.size!==DEFAULT_SIZE)q.push('n='+s.size);if(q.length)h+='&'+q.join('&');if(location.hash!==h)history.replaceState(null,'',h);}}
function show(k){{cur=k;tabs.forEach(b=>b.classList.toggle('active',b.dataset.t===k));KEYS.forEach(x=>document.getElementById(x).classList.toggle('active',x===k));if(state[k])render(k);}}
function readHash(){{
  const parts=location.hash.slice(1).split('&'); const k=parts[0];
  if(!KEYS.includes(k)) return;
  if(k==='xhot'){{parts.slice(1).forEach(q=>{{const i=q.indexOf('=');const a=q.slice(0,i),b=decodeURIComponent(q.slice(i+1));if(a==='c')xs.c=b;if(a==='v')xs.v=(b==='top'?'top':'cat');}});xRender();show(k);return;}}
  const s=state[k]; let p=1,size=DEFAULT_SIZE;
  parts.slice(1).forEach(q=>{{const [a,b]=q.split('='); if(a==='p'&&/^\\d+$/.test(b))p=+b; if(a==='n'&&SIZES.includes(+b))size=+b;}});
  s.page=p; s.size=size; render(k); show(k);
}}
tabs.forEach(b=>b.onclick=()=>{{show(b.dataset.t);writeHash();}});
PAGED.forEach(k=>{{state[k].panel.querySelector('select').onchange=e=>{{const s=state[k];const first=(s.page-1)*s.size;s.size=+e.target.value;s.page=Math.floor(first/s.size)+1;render(k);if(k===cur)writeHash();}};render(k);}});
const xs={{c:'',v:'cat'}};
const xpool=document.getElementById('xpool');
function xRender(){{
  if(!xpool) return;
  const list=document.getElementById('xlist');
  const cards=[...xpool.querySelectorAll('.xcard')].sort((a,b)=>a.dataset.rank-b.dataset.rank).filter(c=>!xs.c||c.dataset.cat===xs.c);
  list.innerHTML='';
  document.querySelectorAll('.xchip').forEach(b=>b.classList.toggle('active',b.dataset.c===xs.c));
  document.querySelectorAll('.xview').forEach(b=>b.classList.toggle('active',b.dataset.v===xs.v));
  if(!cards.length){{list.innerHTML='<div class="xempty">该分类暂无内容</div>';return;}}
  if(xs.v==='top'){{const g=document.createElement('div');g.className='xgrid';cards.forEach(c=>g.appendChild(c.cloneNode(true)));list.appendChild(g);return;}}
  const order=[...document.querySelectorAll('.xchip')].map(b=>b.dataset.c).filter(Boolean);
  order.forEach(cat=>{{const cs=cards.filter(c=>c.dataset.cat===cat);if(!cs.length)return;const sec=document.createElement('div');sec.className='xgroup';const h=document.createElement('h3');h.innerHTML='';h.textContent=cat;const sp=document.createElement('span');sp.textContent=cs.length+' 条';h.appendChild(sp);sec.appendChild(h);const g=document.createElement('div');g.className='xgrid';cs.forEach(c=>g.appendChild(c.cloneNode(true)));sec.appendChild(g);list.appendChild(sec);}});
}}
document.querySelectorAll('.xchip').forEach(b=>b.onclick=()=>{{xs.c=b.dataset.c;xRender();writeHash();}});
document.querySelectorAll('.xview').forEach(b=>b.onclick=()=>{{xs.v=b.dataset.v;xRender();writeHash();}});

function loadThumbs(row){{row.querySelectorAll('img.thumb[data-src]').forEach(img=>{{if(!img.getAttribute('src')){{img.src=img.dataset.src;img.loading='lazy';}}}});}}
function unloadThumbs(row){{row.querySelectorAll('img.thumb[data-src]').forEach(img=>{{if(img.getAttribute('src')){{img.removeAttribute('src');}}}});}}
(function setupLightbox(){{
  const box=document.getElementById('lightbox'); if(!box) return;
  const img=box.querySelector('.lb-img');
  const closeBtn=box.querySelector('.lb-close');
  function open(url){{img.src=url;box.hidden=false;document.body.style.overflow='hidden';}}
  function close(){{box.hidden=true;img.removeAttribute('src');document.body.style.overflow='';}}
  document.addEventListener('click',e=>{{const btn=e.target.closest('.thumb-btn'); if(!btn) return; e.preventDefault(); open(btn.dataset.full);}});
  box.addEventListener('click',e=>{{if(e.target===box)close();}});
  closeBtn.addEventListener('click',e=>{{e.stopPropagation();close();}});
  img.addEventListener('click',e=>e.stopPropagation());
  document.addEventListener('keydown',e=>{{if(e.key==='Escape'&&!box.hidden)close();}});
}})();
xRender();
readHash();
window.addEventListener('hashchange',readHash);
}})();
</script></body></html>'''
open('index.html', 'w').write(page)
print({k: len(raw[k]) for k in raw}, len(page))
