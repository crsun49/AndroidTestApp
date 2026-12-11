import json, html
raw=json.load(open('raw.json')); zh=json.load(open('zh.json'))
date=open('date.txt').read().strip() if __import__('os').path.exists('date.txt') else "2026-12-11"
labels={"daily":("今日热门","今日新增"),"weekly":("本周热门","本周新增"),"monthly":("本月热门","本月新增")}
def table(key):
    rows=[]
    for x in raw[key]:
        n=html.escape(x['name'])
        rows.append(f'''<tr><td class="rank">{x['rank']}</td><td class="name"><a href="https://github.com/{n}" target="_blank" rel="noopener">{n}</a><div class="desc">{html.escape(zh.get(x['name'],x['desc']))}</div></td><td>{html.escape(x['lang']) or "—"}</td><td class="num">{x['stars']}</td><td class="num up">+{x['period']}</td></tr>''')
    return f'''<table><thead><tr><th>#</th><th>仓库 / 简介</th><th>语言</th><th class="num">总 star</th><th class="num">{labels[key][1]}</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'''
tabs="".join(f'<button class="tab{" active" if k=="daily" else ""}" data-t="{k}">{labels[k][0]}</button>' for k in labels)
panels="".join(f'<section id="{k}" class="panel{" active" if k=="daily" else ""}"><h2>{labels[k][0]} <span>{len(raw[k])} 个仓库</span></h2>{table(k)}</section>' for k in labels)
page=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GitHub 热门仓库榜单</title>
<style>
:root{{--bg:#f6f8fa;--card:#fff;--text:#1f2328;--muted:#656d76;--border:#d0d7de;--accent:#0969da;--up:#1a7f37}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0d1117;--card:#161b22;--text:#e6edf3;--muted:#8b949e;--border:#30363d;--accent:#58a6ff;--up:#3fb950}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:1100px;margin:0 auto;padding:28px 16px 48px}}h1{{margin:0 0 6px;font-size:26px}}.meta{{color:var(--muted);margin-bottom:20px;font-size:14px}}
.tabs{{display:flex;gap:8px;margin-bottom:16px;flex-wrap:wrap}}.tab{{border:1px solid var(--border);background:var(--card);color:var(--text);padding:8px 18px;border-radius:999px;font-size:15px;cursor:pointer}}.tab.active{{background:var(--accent);border-color:var(--accent);color:#fff}}
.panel{{display:none;background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:hidden}}.panel.active{{display:block}}
h2{{margin:0;padding:16px 18px;font-size:18px;border-bottom:1px solid var(--border)}}h2 span{{font-size:13px;color:var(--muted);font-weight:normal;margin-left:8px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{padding:12px 14px;text-align:left;vertical-align:top;border-bottom:1px solid var(--border)}}th{{color:var(--muted);font-weight:600;font-size:13px}}tr:last-child td{{border-bottom:none}}
.rank{{color:var(--muted);width:36px}}.name a{{color:var(--accent);font-weight:600;text-decoration:none}}.name a:hover{{text-decoration:underline}}.desc{{color:var(--muted);margin-top:4px;line-height:1.5}}
.num{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}.up{{color:var(--up)}}
footer{{color:var(--muted);font-size:13px;margin-top:18px}}
@media (max-width:640px){{th:nth-child(3),td:nth-child(3){{display:none}}th,td{{padding:10px 8px}}}}
</style></head><body><div class="wrap"><h1>GitHub 热门仓库榜单</h1><div class="meta">数据来自 GitHub Trending，更新于 {date}（北京时间）</div><div class="tabs">{tabs}</div>{panels}<footer>每个工作日早上自动更新。</footer></div>
<script>
const tabs=[...document.querySelectorAll('.tab')];
function show(t){{tabs.forEach(b=>b.classList.toggle('active',b.dataset.t===t));document.querySelectorAll('.panel').forEach(p=>p.classList.toggle('active',p.id===t));if(location.hash!=='#'+t)history.replaceState(null,'','#'+t)}}
tabs.forEach(b=>b.onclick=()=>show(b.dataset.t));
const h=location.hash.slice(1);if(['daily','weekly','monthly'].includes(h))show(h);
</script></body></html>'''
open('index.html','w').write(page)
print(len(page))
