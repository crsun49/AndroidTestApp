const KEYS = __KEYS__;
const CATALOG_IDS = __CATALOG_IDS__;
const ALL = [...KEYS, ...CATALOG_IDS, "xhot"].concat(document.getElementById("crypto") ? ["crypto"] : []);
const state = {};
KEYS.forEach((k) => {
  const sec = document.getElementById(k);
  const rows = [...sec.querySelectorAll("tbody tr")];
  const pager = sec.querySelector(".pager");
  state[k] = { rows, pager, page: 1, size: 20 };
});
const catalogs = {};
let cur = "daily";
const tabs = [...document.querySelectorAll(".tab")];

function writeHash() {
  const st = state[cur];
  let h = "#" + cur;
  if (st && st.page > 1) h += "/p" + st.page;
  if (st && st.size !== 20) h += "/s" + st.size;
  if (cur === "xhot") {
    const c = document.querySelector(".xchip.active");
    const v = document.querySelector(".xview.active");
    if (c && c.dataset.c) h += "/c" + encodeURIComponent(c.dataset.c);
    if (v && v.dataset.v === "top") h += "/vtop";
  }
  if (location.hash !== h) history.replaceState(null, "", h);
}

function readHash() {
  const h = (location.hash || "#daily").slice(1);
  const parts = h.split("/");
  const k = parts[0];
  if (ALL.includes(k)) show(k);
  const st = state[cur];
  if (st) {
    parts.slice(1).forEach((p) => {
      if (p.startsWith("p")) st.page = Math.max(1, parseInt(p.slice(1), 10) || 1);
      if (p.startsWith("s")) {
        st.size = parseInt(p.slice(1), 10) || 20;
        const sel = st.pager && st.pager.querySelector("select");
        if (sel) sel.value = String(st.size);
      }
    });
    if (KEYS.includes(cur) || CATALOG_IDS.includes(cur)) render(cur);
  }
  if (cur === "crypto" && cv.ready) {
    cvApplyHash();
    cvRenderList();
  }
  if (cur === "xhot") {
    parts.slice(1).forEach((p) => {
      if (p.startsWith("c")) {
        const name = decodeURIComponent(p.slice(1));
        document.querySelectorAll(".xchip").forEach((b) =>
          b.classList.toggle("active", (b.dataset.c || "") === name)
        );
      }
      if (p === "vtop")
        document.querySelectorAll(".xview").forEach((b) =>
          b.classList.toggle("active", b.dataset.v === "top")
        );
    });
    xRender();
  }
}

function loadThumbs(row) {
  row.querySelectorAll("img.thumb[data-src]").forEach((img) => {
    if (!img.getAttribute("src")) {
      img.referrerPolicy = "no-referrer";
      img.src = img.dataset.src;
      img.loading = "lazy";
    }
  });
}
function unloadThumbs(row) {
  row.querySelectorAll("img.thumb[data-src]").forEach((img) => {
    if (img.getAttribute("src")) img.removeAttribute("src");
  });
}

function render(k) {
  const st = state[k];
  if (!st) return;
  const { rows, pager, page, size } = st;
  const total = rows.length;
  const pages = Math.max(1, Math.ceil(total / size));
  st.page = Math.min(page, pages);
  const start = (st.page - 1) * size;
  rows.forEach((r, i) => {
    const on = i >= start && i < start + size;
    r.style.display = on ? "" : "none";
    if (on) loadThumbs(r);
    else unloadThumbs(r);
  });
  if (!pager) return;
  const info = pager.querySelector(".pinfo");
  const btns = pager.querySelector(".pbtns");
  info.textContent = total
    ? "第 " + (start + 1) + "–" + Math.min(start + size, total) + " 个，共 " + total + " 个"
    : "暂无数据";
  btns.innerHTML = "";
  const add = (label, p, dis) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.disabled = !!dis;
    if (p === st.page) b.classList.add("active");
    b.onclick = () => {
      st.page = p;
      render(k);
      writeHash();
    };
    btns.appendChild(b);
  };
  add("«", 1, st.page === 1);
  add("‹", Math.max(1, st.page - 1), st.page === 1);
  let a = Math.max(1, st.page - 2),
    b = Math.min(pages, a + 4);
  a = Math.max(1, b - 4);
  for (let p = a; p <= b; p++) add(String(p), p, false);
  add("›", Math.min(pages, st.page + 1), st.page === pages);
  add("»", pages, st.page === pages);
  const sel = pager.querySelector("select");
  if (sel && !sel._bound) {
    sel._bound = 1;
    sel.onchange = () => {
      st.size = parseInt(sel.value, 10) || 20;
      st.page = 1;
      render(k);
      writeHash();
    };
  }
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

function thumbHtml(row, emoji) {
  if (row.thumb) {
    const u = esc(row.thumb);
    const alt = esc(row.alt || row.full_name);
    return (
      '<button type="button" class="thumb-btn" data-full="' +
      u +
      '" aria-label="查看 ' +
      alt +
      ' 大图"><img class="thumb" data-src="' +
      u +
      '" alt="' +
      alt +
      '" width="56" height="56" decoding="async" referrerpolicy="no-referrer"></button>'
    );
  }
  return (
    '<span class="thumb thumb-ph" data-emoji="' +
    esc(emoji || "📦") +
    '" title="暂无合适图片" aria-hidden="true"></span>'
  );
}

// 缩略图加载失败时回退为占位图（不改变原本能正常显示的缩略图）
document.addEventListener(
  "error",
  (e) => {
    const img = e.target;
    if (!img || img.tagName !== "IMG" || !img.classList.contains("thumb")) return;
    const btn = img.closest(".thumb-btn");
    if (!btn) return;
    const panel = img.closest(".catalog-panel");
    const emoji = (panel && panel.dataset.emoji) || "📦";
    const ph = document.createElement("span");
    ph.className = "thumb thumb-ph";
    ph.dataset.emoji = emoji;
    ph.title = "暂无合适图片";
    ph.setAttribute("aria-hidden", "true");
    btn.replaceWith(ph);
  },
  true
);

async function ensureCatalog(id) {
  if (catalogs[id] && catalogs[id].ready) return catalogs[id];
  const sec = document.getElementById(id);
  if (!sec) return null;
  const status = sec.querySelector(".cat-status");
  const wrap = sec.querySelector(".cat-table-wrap");
  const src = sec.dataset.src;
  catalogs[id] = catalogs[id] || { ready: false };
  if (catalogs[id].loading) return catalogs[id].loading;
  catalogs[id].loading = (async () => {
    try {
      status.hidden = false;
      status.textContent = "正在加载列表…";
      const resp = await fetch(src, { cache: "no-cache" });
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      const data = await resp.json();
      const tb = sec.querySelector("tbody");
      const emoji = data.placeholder_emoji || "📦";
      tb.innerHTML = data.rows
        .map((r) => {
          const n = esc(r.full_name);
          const desc = esc(r.desc || "暂无简介");
          const lang = esc(r.lang || "—");
          const forks = r.forks == null ? "—" : String(r.forks);
          const upd = esc(r.updated || "—");
          const thumb = thumbHtml(r, emoji);
          return (
            '<tr><td class="rank">' +
            r.rank +
            '</td><td class="name"><div class="repo-line">' +
            thumb +
            '<div class="repo-main"><a href="https://github.com/' +
            n +
            '" target="_blank" rel="noopener">' +
            n +
            '</a><div class="desc">' +
            desc +
            '</div><div class="mlang">' +
            lang +
            "</div></div></div></td><td>" +
            lang +
            '</td><td class="num">' +
            r.stars +
            '</td><td class="num">' +
            forks +
            '</td><td class="num">' +
            upd +
            "</td></tr>"
          );
        })
        .join("");
      const rows = [...tb.querySelectorAll("tr")];
      const pager = wrap.querySelector(".pager");
      state[id] = { rows, pager, page: 1, size: 20 };
      catalogs[id].ready = true;
      catalogs[id].data = data;
      status.hidden = true;
      wrap.hidden = false;
      render(id);
      return catalogs[id];
    } catch (e) {
      status.hidden = false;
      status.textContent = "列表加载失败：" + (e && e.message ? e.message : e);
      throw e;
    } finally {
      catalogs[id].loading = null;
    }
  })();
  return catalogs[id].loading;
}

function show(k) {
  cur = k;
  tabs.forEach((b) => b.classList.toggle("active", b.dataset.t === k));
  ALL.forEach((x) => {
    const el = document.getElementById(x);
    if (el) el.classList.toggle("active", x === k);
  });
  if (KEYS.includes(k)) render(k);
  if (CATALOG_IDS.includes(k)) ensureCatalog(k);
  if (k === "xhot") xRender();
  if (k === "crypto") ensureCrypto().catch(() => {});
}

tabs.forEach((b) => {
  b.onclick = () => {
    show(b.dataset.t);
    writeHash();
  };
});

const xs = { c: "", v: "cat" };
function xRender() {
  const pool = [...document.querySelectorAll("#xpool .xcard")];
  const list = document.getElementById("xlist");
  if (!list) return;
  document
    .querySelectorAll(".xchip")
    .forEach((b) => b.classList.toggle("active", (b.dataset.c || "") === xs.c));
  document
    .querySelectorAll(".xview")
    .forEach((b) => b.classList.toggle("active", b.dataset.v === xs.v));
  let items = pool;
  if (xs.c) items = items.filter((c) => c.dataset.cat === xs.c);
  if (xs.v === "top")
    items = items
      .slice()
      .sort((a, b) => +a.dataset.rank - +b.dataset.rank)
      .slice(0, 20);
  list.innerHTML = "";
  items.forEach((c) => list.appendChild(c.cloneNode(true)));
}
document.querySelectorAll(".xchip").forEach((b) => {
  b.onclick = () => {
    xs.c = b.dataset.c;
    xRender();
    writeHash();
  };
});
document.querySelectorAll(".xview").forEach((b) => {
  b.onclick = () => {
    xs.v = b.dataset.v;
    xRender();
    writeHash();
  };
});

(function setupLightbox() {
  const box = document.getElementById("lightbox");
  if (!box) return;
  const img = box.querySelector(".lb-img");
  const closeBtn = box.querySelector(".lb-close");
  function open(url) {
    img.src = url;
    box.hidden = false;
    document.body.style.overflow = "hidden";
  }
  function close() {
    box.hidden = true;
    img.removeAttribute("src");
    document.body.style.overflow = "";
  }
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".thumb-btn");
    if (!btn) return;
    e.preventDefault();
    open(btn.dataset.full);
  });
  box.addEventListener("click", (e) => {
    if (e.target === box) close();
  });
  closeBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    close();
  });
  img.addEventListener("click", (e) => e.stopPropagation());
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !box.hidden) close();
  });
})();

xRender();

// ---------- 虚拟币预测核对（独立分类，按需加载 data/crypto.json） ----------
const CV_VERDICTS = ["正确", "错误", "尚未到期", "无法判定"];
const CV_CLASS = { "正确": "cv-ok", "错误": "cv-bad", "尚未到期": "cv-pend", "无法判定": "cv-unk" };
const cv = { data: null, ready: false, loading: null, author: "", verdict: "", page: 1, size: 20 };

function cvBeijing(s) {
  return String(s || "").replace(/\s*Asia\/Shanghai\s*$/, "") + "（北京时间）";
}

function cvFiltered() {
  const all = cv.data.predictions || [];
  return all.filter(
    (p) => (!cv.author || p.author === cv.author) && (!cv.verdict || p.verdict === cv.verdict)
  );
}

function cvItemHtml(p, i) {
  const v = p.verdict;
  const cls = CV_CLASS[v] || "cv-unk";
  const quote = p.quote && p.quote !== p.summary
    ? '<blockquote class="cv-quote">原文：' + esc(p.quote) + "</blockquote>"
    : "";
  const meta = [];
  if (p.direction_or_target) meta.push("目标/方向：" + esc(p.direction_or_target));
  meta.push("期限：" + esc(p.deadline_text || "未写明"));
  const extra =
    (p.note ? '<div class="cv-fix">备注：' + esc(p.note) + "</div>" : "") +
    (p.fix_note ? '<div class="cv-fix">修订：' + esc(p.fix_note) + "</div>" : "");
  const url = esc(p.url || "");
  return (
    '<article class="cv-item" data-author="' + esc(p.author) + '" data-verdict="' + esc(v) + '">' +
    '<div class="cv-head"><span>#' + i + '</span><a class="cv-author" href="https://x.com/' + esc(p.author) +
    '" target="_blank" rel="noopener">@' + esc(p.author) + "</a>" +
    (p.asset ? '<span class="cv-asset">' + esc(p.asset) + "</span>" : "") +
    "<span>" + esc(cvBeijing(p.posted_at_beijing)) + "</span>" +
    '<span class="cv-badge ' + cls + '">' + esc(v) + "</span></div>" +
    '<p class="cv-sum">' + esc(p.summary) + "</p>" +
    quote +
    '<div class="cv-meta">' + meta.join(" · ") + "</div>" +
    '<div class="cv-evi"><b>核对依据：</b>' + esc(p.evidence) + "</div>" +
    extra +
    (url ? '<a class="cv-link" href="' + url + '" target="_blank" rel="noopener">查看原帖 ↗</a>' : "") +
    "</article>"
  );
}

function cvRenderList() {
  const body = document.getElementById("crypto-body");
  if (!body || !cv.data) return;
  const items = cvFiltered();
  const total = items.length;
  const pages = Math.max(1, Math.ceil(total / cv.size));
  cv.page = Math.min(Math.max(1, cv.page), pages);
  const start = (cv.page - 1) * cv.size;
  const list = body.querySelector(".cv-list");
  const slice = items.slice(start, start + cv.size);
  list.innerHTML = slice.length
    ? slice.map((p, j) => cvItemHtml(p, start + j + 1)).join("")
    : '<div class="cv-empty">没有符合筛选条件的预测</div>';
  const pager = body.querySelector(".cv-pager");
  pager.querySelector(".pinfo").textContent = total
    ? "第 " + (start + 1) + "–" + Math.min(start + cv.size, total) + " 条，共 " + total + " 条" +
      (cv.author || cv.verdict ? "（已筛选）" : "")
    : "暂无数据";
  const btns = pager.querySelector(".pbtns");
  btns.innerHTML = "";
  const add = (label, p, dis) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.disabled = !!dis;
    if (p === cv.page && !dis) b.classList.add("active");
    b.onclick = () => {
      cv.page = p;
      cvRenderList();
      cvWriteHash();
      const sec = document.getElementById("crypto");
      if (sec) sec.querySelector(".cv-filters").scrollIntoView({ block: "start" });
    };
    btns.appendChild(b);
  };
  add("«", 1, cv.page === 1);
  add("‹", Math.max(1, cv.page - 1), cv.page === 1);
  let a = Math.max(1, cv.page - 2),
    b = Math.min(pages, a + 4);
  a = Math.max(1, b - 4);
  for (let p = a; p <= b; p++) add(String(p), p, false);
  add("›", Math.min(pages, cv.page + 1), cv.page === pages);
  add("»", pages, cv.page === pages);
  const sel = body.querySelector(".cv-author-sel");
  if (sel) sel.value = cv.author;
  body.querySelectorAll(".cv-chip").forEach((c) =>
    c.classList.toggle("active", (c.dataset.v || "") === cv.verdict)
  );
}

function cvWriteHash() {
  if (cur !== "crypto") return;
  let h = "#crypto";
  if (cv.page > 1) h += "/p" + cv.page;
  if (cv.author) h += "/a" + encodeURIComponent(cv.author);
  if (cv.verdict) h += "/v" + encodeURIComponent(cv.verdict);
  if (location.hash !== h) history.replaceState(null, "", h);
}

function cvBuildBody() {
  const d = cv.data;
  const body = document.getElementById("crypto-body");
  const totals = d.verdict_totals || {};
  const cards =
    '<div class="cv-cards">' +
    '<div class="cv-card">样本总数<b data-cv="total">' + d.total_samples + "</b></div>" +
    CV_VERDICTS.map(
      (v) =>
        '<div class="cv-card">' + v + '<b class="' + CV_CLASS[v] + '" data-cv="' + v + '">' + totals[v] + "</b></div>"
    ).join("") +
    '<div class="cv-card">纳入博主<b data-cv="authors">' + d.author_count + "</b></div>" +
    "</div>";
  const notes =
    '<div class="cv-note"><b>覆盖限制：</b><ul>' +
    (d.coverage_notes || []).map((n) => "<li>" + esc(n) + "</li>").join("") +
    "<li>判定只有四种：正确、错误、尚未到期、无法判定。不计算准确率。</li>" +
    (d.price_source ? "<li>价格来源：" + esc(d.price_source) + "</li>" : "") +
    "</ul></div>";
  const authors = d.authors || [];
  const atable =
    '<div class="cv-sub">按博主统计（' + authors.length + " 位，点击博主可筛选）</div>" +
    '<div class="cv-authors-wrap"><table class="cv-authors"><thead><tr><th>博主</th><th class="num">样本</th>' +
    CV_VERDICTS.map((v) => '<th class="num">' + v + "</th>").join("") +
    "<th>纳入理由</th></tr></thead><tbody>" +
    authors
      .map(
        (a) =>
          '<tr><td><button type="button" class="cv-alink" data-a="' + esc(a.username) + '">@' + esc(a.username) +
          "</button></td><td class=\"num\">" + a.total + "</td>" +
          CV_VERDICTS.map((v) => '<td class="num">' + a[v] + "</td>").join("") +
          '<td class="cv-reason">' + esc(a.reason || "") + "</td></tr>"
      )
      .join("") +
    "</tbody></table></div>";
  const filters =
    '<div class="cv-sub">预测明细</div><div class="cv-filters">' +
    '<label>博主 <select class="cv-author-sel" aria-label="按博主筛选"><option value="">全部博主</option>' +
    authors.map((a) => '<option value="' + esc(a.username) + '">@' + esc(a.username) + "（" + a.total + "）</option>").join("") +
    "</select></label>" +
    '<div class="cv-chips" role="group" aria-label="按判定筛选"><button type="button" class="cv-chip active" data-v="">全部判定</button>' +
    CV_VERDICTS.map(
      (v) => '<button type="button" class="cv-chip" data-v="' + v + '">' + v + "（" + totals[v] + "）</button>"
    ).join("") +
    '</div><button type="button" class="cv-reset">清除筛选</button></div>';
  const pager =
    '<div class="pager cv-pager"><div class="pinfo"></div><div class="pbtns"></div>' +
    '<label class="psize">每页 <select aria-label="每页显示数量"><option value="20" selected>20</option>' +
    '<option value="50">50</option><option value="100">100</option><option value="200">全部</option></select> 条</label></div>';
  body.innerHTML = cards + notes + atable + filters + '<div class="cv-list"></div>' + pager;

  body.querySelector(".cv-author-sel").onchange = (e) => {
    cv.author = e.target.value;
    cv.page = 1;
    cvRenderList();
    cvWriteHash();
  };
  body.querySelectorAll(".cv-chip").forEach((c) => {
    c.onclick = () => {
      cv.verdict = c.dataset.v || "";
      cv.page = 1;
      cvRenderList();
      cvWriteHash();
    };
  });
  body.querySelector(".cv-reset").onclick = () => {
    cv.author = "";
    cv.verdict = "";
    cv.page = 1;
    cvRenderList();
    cvWriteHash();
  };
  body.querySelectorAll(".cv-alink").forEach((b) => {
    b.onclick = () => {
      cv.author = b.dataset.a;
      cv.page = 1;
      cvRenderList();
      cvWriteHash();
      body.querySelector(".cv-filters").scrollIntoView({ block: "start" });
    };
  });
  pager_sel_bind(body.querySelector(".cv-pager"));
}

function pager_sel_bind(pager) {
  const sel = pager.querySelector(".psize select");
  if (!sel) return;
  sel.value = String(cv.size);
  sel.onchange = () => {
    cv.size = parseInt(sel.value, 10) || 20;
    cv.page = 1;
    cvRenderList();
  };
}

async function ensureCrypto() {
  const sec = document.getElementById("crypto");
  if (!sec) return null;
  if (cv.ready) {
    cvRenderList();
    return cv;
  }
  if (cv.loading) return cv.loading;
  const status = document.getElementById("crypto-status");
  cv.loading = (async () => {
    try {
      status.hidden = false;
      status.textContent = "正在加载核对结果…";
      const resp = await fetch(sec.dataset.src, { cache: "no-cache" });
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      cv.data = await resp.json();
      cvBuildBody();
      cv.ready = true;
      status.hidden = true;
      document.getElementById("crypto-body").hidden = false;
      cvApplyHash();
      cvRenderList();
      return cv;
    } catch (e) {
      status.hidden = false;
      status.textContent = "核对结果加载失败：" + (e && e.message ? e.message : e);
      throw e;
    } finally {
      cv.loading = null;
    }
  })();
  return cv.loading;
}

function cvApplyHash() {
  const parts = (location.hash || "").slice(1).split("/");
  if (parts[0] !== "crypto") return;
  cv.page = 1;
  cv.author = "";
  cv.verdict = "";
  parts.slice(1).forEach((p) => {
    if (p.startsWith("p")) cv.page = Math.max(1, parseInt(p.slice(1), 10) || 1);
    if (p.startsWith("a")) cv.author = decodeURIComponent(p.slice(1));
    if (p.startsWith("v")) cv.verdict = decodeURIComponent(p.slice(1));
  });
}

readHash();
window.addEventListener("hashchange", readHash);
