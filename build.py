import json, html, os
raw = json.load(open('raw_full.json'))
zh = json.load(open('zh.json'))
date = open('date.txt').read().strip() if os.path.exists('date.txt') else ""

# ESP32 机器人分类（独立数据，不与日/周/月热门混合）
esp32 = json.load(open('esp32_repos.json')) if os.path.exists('esp32_repos.json') else None
zh_esp32 = json.load(open('zh_esp32.json')) if os.path.exists('zh_esp32.json') else {}
esp32_meta = json.load(open('esp32_meta.json')) if os.path.exists('esp32_meta.json') else {}
if esp32 is not None:
    miss = [x['full_name'] for x in esp32 if x['full_name'] not in zh_esp32]
    if miss:
        print("WARNING missing zh_esp32:", len(miss), miss[:20])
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
        rows.append(f'''<tr><td class="rank">{x['rank']}</td><td class="name"><a href="https://github.com/{n}" target="_blank" rel="noopener">{n}</a><div class="desc">{desc}</div><div class="mlang">{lang}</div></td><td>{lang}</td><td class="num">{x['stargazers_count']}</td><td class="num">{forks}</td><td class="num">{upd}</td></tr>''')
    fetched = html.escape(esp32_meta.get('fetched_at', ''))
    note = html.escape(esp32_meta.get('note', ''))
    tab = '<button class="tab" data-t="esp32">ESP32 机器人</button>'
    panel = f'''<section id="esp32" class="panel"><h2>ESP32 机器人 <span>{len(esp32)} 个仓库 · 按 star 从高到低 · 数据抓取于 {fetched}（北京时间）</span></h2><p class="cnote">来自 GitHub 仓库搜索（多组 ESP32 + 机器人关键词及 topic 组合，合并去重），筛选出用 ESP32 开发板开发的机器人项目，按总 star 数从高到低排列。本分类独立于今日/本周/本月热门。{note}</p><table><thead><tr><th>#</th><th>仓库 / 简介</th><th>语言</th><th class="num">总 star</th><th class="num">fork</th><th class="num">最近更新</th></tr></thead><tbody>{"".join(rows)}</tbody></table>{PAGER}</section>'''
    return tab, panel

esp32_tab, esp32_html = esp32_panel()

tabs = "".join(f'<button class="tab{" active" if k == "daily" else ""}" data-t="{k}">{labels[k][0]}</button>' for k in labels) + esp32_tab
panels = "".join(f'<section id="{k}" class="panel{" active" if k == "daily" else ""}"><h2>{labels[k][0]} <span>{len(raw[k])} 个仓库</span></h2>{table(k)}</section>' for k in labels) + esp32_html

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
footer{{color:var(--muted);font-size:13px;margin-top:18px;line-height:1.6}}
@media (max-width:640px){{th:nth-child(3),td:nth-child(3),#esp32 th:nth-child(n+5),#esp32 td:nth-child(n+5){{display:none}}.mlang{{display:block;margin-top:4px;font-size:12px;color:var(--muted)}}th,td{{padding:10px 8px}}.pager{{padding:10px 8px}}.pbtns{{margin-left:0}}}}
</style></head><body><div class="wrap"><h1>GitHub 热门仓库榜单</h1><div class="meta">数据来自 GitHub Trending，更新于 {date}（北京时间）<br>每个榜单先列出 GitHub Trending 全语言总榜（保持原顺序），再用各编程语言的 Trending 榜单去重补充，补充部分按该时段新增 star 数从高到低排列，每类最多 100 个。带“语言榜”标记的仓库来自语言分类榜。</div><div class="tabs">{tabs}</div>{panels}<footer>每个工作日早上自动更新。标有“语言榜”的仓库不在全语言总榜中，而是来自对应语言的 Trending 榜单。</footer></div>
<script>
(function(){{
const KEYS=['daily','weekly','monthly'{",'esp32'" if esp32 is not None else ""}], SIZES=[20,50,100], DEFAULT_SIZE=20;
const tabs=[...document.querySelectorAll('.tab')];
const state={{}};
KEYS.forEach(k=>{{const p=document.getElementById(k);state[k]={{page:1,size:DEFAULT_SIZE,rows:[...p.querySelectorAll('tbody tr')],panel:p}};}});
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
  s.rows.forEach((r,i)=>{{r.style.display=(i>=a&&i<b)?'':'none';}});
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
function writeHash(){{const s=state[cur];let h='#'+cur;const q=[];if(s.page>1)q.push('p='+s.page);if(s.size!==DEFAULT_SIZE)q.push('n='+s.size);if(q.length)h+='&'+q.join('&');if(location.hash!==h)history.replaceState(null,'',h);}}
function show(k){{cur=k;tabs.forEach(b=>b.classList.toggle('active',b.dataset.t===k));KEYS.forEach(x=>document.getElementById(x).classList.toggle('active',x===k));}}
function readHash(){{
  const parts=location.hash.slice(1).split('&'); const k=parts[0];
  if(!KEYS.includes(k)) return;
  const s=state[k]; let p=1,size=DEFAULT_SIZE;
  parts.slice(1).forEach(q=>{{const [a,b]=q.split('='); if(a==='p'&&/^\\d+$/.test(b))p=+b; if(a==='n'&&SIZES.includes(+b))size=+b;}});
  s.page=p; s.size=size; render(k); show(k);
}}
tabs.forEach(b=>b.onclick=()=>{{show(b.dataset.t);writeHash();}});
KEYS.forEach(k=>{{state[k].panel.querySelector('select').onchange=e=>{{const s=state[k];const first=(s.page-1)*s.size;s.size=+e.target.value;s.page=Math.floor(first/s.size)+1;render(k);if(k===cur)writeHash();}};render(k);}});
readHash();
window.addEventListener('hashchange',readHash);
}})();
</script></body></html>'''
open('index.html', 'w').write(page)
print({k: len(raw[k]) for k in raw}, len(page))
