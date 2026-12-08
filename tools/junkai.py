#!/usr/bin/env python3
"""全部の画面を機械で回して確かめる道具（tools/check.py より重い。画面を直したときに使う）。

使い方：
  python3 tools/junkai.py pc [幅...]      PC（既定は 1280 と 900）
  python3 tools/junkai.py sp [幅...]      スマホ（既定は 390 と 360）
  結果は shots/junkai-<pc|sp>.json に書き、見つかったものを種類ごとに表示する。見つかったものが無ければ終了コード 0。

回すもの：
  PC：取り組み40件を1つずつ開き、成果指標・年度ごとの検証（全部の段を開く）・2つの年度の文を並べるを切り替える。
      まとめの図は年度5つで丸を全部1回ずつ選ぶ。何も選んでいない欄のますも全部押す。位置づけと年表のたたんだ節と、注の一覧を開く。
  スマホ：初めの画面を年度5つで、区分ごとの数のますを全部押す。基本目標4つ。取り組み40件×年度5つ（成果指標の箱と文の段を全部開く）。
      位置づけと年表（たたんだ節を開く）、値についての注。
確かめること（画面ごと）：コンソールのエラー、横のはみ出し、字の重なり、切れている字、空の箱、「undefined」「null」「NaN」、
  14px 未満の字、押す所の高さ（スマホ 44px 以上）、「注」を押したときの箱が画面の中にあるか、
  画面の字の決まり（作る側の言葉、「違い」「値が違う」「合わない」、「→」「▲」「▼」、R＋数字の年度、同じ説明の繰り返し）。
"""
import collections
import json
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')

PROBE = r'''([root, mobile]) => {
 const R = root ? document.querySelector(root) : document.body, out = [], W = document.documentElement.clientWidth;
 if (!R) return [['空', 'root が無い ' + root]];
 const tiny = e => { for (let a = e; a && a !== document.body; a = a.parentElement) { const r = a.getBoundingClientRect(); if (r.width <= 1 && r.height <= 1) return true; } return false; };
 const vis = e => { if (!e.getClientRects().length || tiny(e)) return false; const dt = e.closest('details:not([open])'); if (dt && !e.closest('summary') && e !== dt) return false; const cs = getComputedStyle(e); return cs.visibility !== 'hidden' && cs.display !== 'none'; };
 if (document.documentElement.scrollWidth > W) out.push(['はみ出し', 'ページ ' + document.documentElement.scrollWidth + ' > ' + W]);
 const leaves = [];
 R.querySelectorAll('*').forEach(e => {
  if (e.closest('.vh,script,style,[hidden]') || !vis(e)) return;
  let own = ''; for (const n of e.childNodes) if (n.nodeType === 3) own += n.textContent;
  own = own.trim();
  if (own) {
   const cs = getComputedStyle(e), f = parseFloat(cs.fontSize), r = e.getBoundingClientRect();
   if (f < 14) out.push(['小さい字', e.tagName + ' ' + f + 'px ' + own.slice(0, 20)]);
   if (/\b(undefined|null|NaN)\b/.test(own)) out.push(['undefined などの字', own.slice(0, 40)]);
   if ((cs.overflowX === 'hidden' || cs.overflowX === 'clip' || cs.textOverflow === 'ellipsis') && e.scrollWidth > e.clientWidth + 1) out.push(['切れている字', own.slice(0, 30)]);
   if (r.right > W + 1 && !e.closest('.nen-scroll')) out.push(['はみ出し', e.tagName + ' ' + own.slice(0, 20) + ' ' + Math.round(r.right)]);
   if (e.namespaceURI === 'http://www.w3.org/2000/svg' || cs.display.indexOf('inline') === 0 || cs.display === 'block' || cs.display === 'flex' || cs.display === 'table-cell' || cs.display === 'list-item' || cs.display === 'grid')
    leaves.push([e, e.getBoundingClientRect(), own]);
  }
 });
 /* 字の重なり：字を持つ要素どうし（親子を除く）で、矩形が 3px 以上重なるもの */
 for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) {
  const [a, ra, ta] = leaves[i], [b, rb, tb] = leaves[j];
  if (a.contains(b) || b.contains(a)) continue;
  const w = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left), h = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
  if (w > 3 && h > 3) {
   /* 同じ行の折り返しで矩形が重なって見えるだけのもの（inline の複数行）を除く */
   const ia = a.getClientRects(), ib = b.getClientRects(); let hit = false;
   for (const x of ia) for (const y of ib) { const w2 = Math.min(x.right, y.right) - Math.max(x.left, y.left), h2 = Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top); if (w2 > 3 && h2 > 3) hit = true; }
   if (hit) out.push(['重なり', ta.slice(0, 15) + ' ／ ' + tb.slice(0, 15)]);
  }
 }
 /* 空の箱・空の段 */
 R.querySelectorAll('li, dd, .m-box, .ind, .m-danb, .spanel, .nen-t td, .m-res, .m-cb, .zsel, .chart, .m-row').forEach(e => {
  if (e.closest('[hidden]') || !vis(e) || e.getAttribute('aria-hidden') === 'true') return;
  if (!e.textContent.trim() && !e.querySelector('svg,img,input,button,select')) out.push(['空の箱', e.className + ' ' + e.tagName]);
 });
 /* 押す所の高さ */
 if (mobile) R.querySelectorAll('button, a.m-row, input, summary, select').forEach(e => {
  if (e.closest('[hidden]') || !vis(e) || e.closest('.vh')) return;
  if (e.classList.contains('dm')) return;
  const r = e.getBoundingClientRect(); if (r.height < 43.5) out.push(['押す所が低い', e.className + ' ' + e.textContent.trim().slice(0, 12) + ' ' + Math.round(r.height)]);
 });
 /* その場で開く所：下線なし、左に「＋」「−」。別の画面へ移る所：右向きの印 */
 R.querySelectorAll('[aria-expanded], summary').forEach(e => {
  if (!vis(e) || e.closest('svg')) return;
  const ul = [e, ...e.querySelectorAll('*')].some(x => getComputedStyle(x).textDecorationLine.indexOf('underline') >= 0);
  if (ul) out.push(['開く所に下線', e.textContent.trim().slice(0, 20)]);
  const b = getComputedStyle(e, '::before').content;
  if (b !== '"＋"' && b !== '"−"') out.push(['開く所に＋−が無い', e.textContent.trim().slice(0, 20) + ' ' + b]);
 });
 R.querySelectorAll('a[data-goto], [data-gotab], a.m-row, .navbtn, #zgolist').forEach(e => {
  if (!vis(e)) return;
  if (getComputedStyle(e, '::after').content === 'none') out.push(['移る所に右向きの印が無い', e.textContent.trim().slice(0, 20)]);
 });
 /* 字の決まり */
 let s = ''; const w = document.createTreeWalker(R, NodeFilter.SHOW_TEXT);
 while (w.nextNode()) { const e = w.currentNode.parentElement; if (!e || e.closest('script,style,q,li,.vals,.tantou,.genten,.ltan,.m-rd,.m-dept,.vh,[hidden],footer,.nen-in,.ind h5,.m-bn,.tnm,.m-rn,.popi,.zsel h3,.portal-siblings') || !vis(e)) continue; s += w.currentNode.textContent + '\n'; }
 ['起票', '検収', '構造化', '台帳', '下書き', '材料', '依頼者', '段1', 'H4', '違い', '値が違う', '合わない'].forEach(x => { const i = s.indexOf(x); if (i >= 0) out.push(['字の決まり', x + '：' + s.slice(Math.max(0, i - 15), i + 10).replace(/\n/g, ' ')]); });
 if (/[→▲▼]/.test(s)) out.push(['字の決まり', '矢印']);
 const m = s.replace(/【[^】]*】/g, '').match(/(^|[^A-Za-z])R[1-9](?![0-9])/g); if (m) out.push(['字の決まり', 'R の年度 ' + m.slice(0, 3).join(' ')]);
 if (/KPI/.test(s.replace(/KPIの達成度/g, ''))) out.push(['字の決まり', 'KPI']);
 /* 同じ説明の繰り返し（同じ画面に、20字以上の同じ説明の文が2回以上） */
 const seen = {}; R.querySelectorAll('p.sub, p.note, dd').forEach(e => { if (!vis(e)) return; const t = e.textContent.trim(); if (t.length >= 20) seen[t] = (seen[t] || 0) + 1; });
 Object.keys(seen).forEach(t => { if (seen[t] > 1) out.push(['同じ説明の繰り返し', seen[t] + '回 ' + t.slice(0, 30)]); });
 return out;
}'''

TIPS = r'''(root) => { const R = document.querySelector(root) || document.body, out = []; let n = 0;
 const W = document.documentElement.clientWidth;
 [...R.querySelectorAll('button.dm')].filter(b => b.getClientRects().length && !b.closest('[hidden]')).forEach(b => {
  b.scrollIntoView({block: 'center'}); b.click(); n++;
  const t = document.getElementById('tip'), r = t.getBoundingClientRect();
  if (t.hidden || r.left < 0 || r.right > W + 1) out.push(['注の箱が画面の外', b.getAttribute('data-tip').slice(0, 30) + ' ' + Math.round(r.left) + '〜' + Math.round(r.right)]);
  b.click(); });
 return [n, out]; }'''


class Run:
    def __init__(self):
        self.found = []
        self.screens = 0
        self.clicks = 0

    def probe(self, pg, where, root=None, mobile=False, tips=True):
        self.screens += 1
        for k, v in pg.evaluate(PROBE, [root, mobile]):
            self.found.append((k, where, v))
        if tips:
            n, out = pg.evaluate(TIPS, root or 'body')
            self.clicks += n * 2
            for k, v in out:
                self.found.append((k, where, v))


def page(br, w, errs):
    ctx = br.new_context(viewport={'width': w, 'height': 900})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('request', lambda r: errs.append('外への通信 ' + r.url) if not r.url.startswith(('file://', 'data:')) else None)
    pg.goto(URL)
    pg.wait_for_timeout(400)
    return ctx, pg


def run_pc(br, w, R):
    errs = []
    ctx, pg = page(br, w, errs)
    ids = pg.evaluate('window.KENSHO.torikumi.map(t=>t.id)')
    # まとめの図：年度ごとに、何も選んでいない欄のますと、丸を全部
    for y in ('r3', 'r4', 'r5', 'r6', 'r7'):
        pg.evaluate(f'window.__zu.setYear("{y}",false)')
        pg.wait_for_timeout(50)
        R.probe(pg, f'{w} まとめ {y}', '#tp-matome')
        cells = pg.evaluate('document.querySelectorAll("#zsel .zg-b").length')
        for i in range(cells):
            pg.evaluate(f'document.querySelectorAll("#zsel .zg-b")[{i}].click()')
            R.clicks += 1
            R.probe(pg, f'{w} まとめ {y} ます{i}', '#zsel', tips=False)
            pg.evaluate('document.getElementById("pop-x")&&document.getElementById("pop-x").click()')
        keys = pg.evaluate('[...document.querySelectorAll("#fig .pt")].map(g=>g.dataset.ids.split(" ")[0])')
        for k in keys:
            pg.evaluate(f'(()=>{{const z=window.__zu;z.F.sel=null;}})()')
            pg.evaluate(f'window.__zuShow("{k}")')
            R.clicks += 1
            R.probe(pg, f'{w} まとめ {y} 丸 {k}', '#zsel')
        pg.evaluate('(()=>{window.__zu.F.sel=null;})()')
    # 取り組み
    for k in ids:
        pg.evaluate(f'window.__goTo("{k}",false)')
        pg.wait_for_timeout(60)
        R.clicks += 1
        pg.click(f'#st-{k}-shihyo')
        R.clicks += 1
        R.probe(pg, f'{w} 取り組み {k} 成果指標', f'#pr-{k}')
        pg.click(f'#st-{k}-nen')
        R.clicks += 1
        for y in ('r3', 'r4', 'r5', 'r6', 'r7'):
            pg.click(f'#p-{k} .nen-yh[data-y="{y}"]')
            n = pg.evaluate(f'(()=>{{const d=[...document.querySelectorAll("#p-{k} details")];d.forEach(x=>x.open=true);const b=[...document.querySelectorAll("#p-{k} .nb button.more")];b.forEach(x=>x.click());return d.length+b.length}})()')
            R.clicks += n + 1
            pg.wait_for_timeout(30)
            R.probe(pg, f'{w} 取り組み {k} 年度ごとの検証 {y}', f'#pr-{k}')
        pg.click(f'#p-{k} .nb-yseg .nen-y[data-y="r7"]')
        R.clicks += 1
        pg.evaluate(f'document.querySelector("#t-{k} .tbtn").click()')
    R.probe(pg, f'{w} 取り組みの一覧', '#tp-torikumi')
    pg.click('#tab-ichi')
    n = pg.evaluate('(()=>{const d=[...document.querySelectorAll("#tp-ichi details")];d.forEach(x=>x.open=true);return d.length})()')
    R.clicks += n + 1
    R.probe(pg, f'{w} 位置づけと年表', '#tp-ichi')
    pg.evaluate('document.getElementById("chu").open=true')
    R.clicks += 1
    R.probe(pg, f'{w} 注の一覧', '.chu-sec', tips=False)
    for e in errs:
        R.found.append(('コンソールのエラー', f'{w}', e))
    ctx.close()


def run_sp(br, w, R):
    errs = []
    ctx, pg = page(br, w, errs)
    ids = pg.evaluate('window.KENSHO.torikumi.map(t=>t.id)')
    ys = ('r3', 'r4', 'r5', 'r6', 'r7')
    for y in ys:
        pg.goto(URL + f'#m=home&y={y}')
        pg.wait_for_timeout(150)
        R.probe(pg, f'{w} 初めの画面 {y}', '#m-app', True)
        pg.click('#m-grid-b')
        cells = pg.evaluate('document.querySelectorAll(".m-gc").length')
        for i in range(cells):
            pg.evaluate(f'document.querySelectorAll(".m-gc")[{i}].click()')
            R.clicks += 1
            R.probe(pg, f'{w} 初めの画面 {y} ます{i}', '#m-grid', True, tips=False)
            pg.evaluate(f'document.querySelectorAll(".m-gc")[{i}].click()')
    for k in ('1', '2', '3', '4'):
        pg.goto(URL + f'#m=k&k={k}&y=r7')
        pg.wait_for_timeout(120)
        R.probe(pg, f'{w} 基本目標{k}', '#m-app', True)
    for k in ids:
        for y in ys:
            pg.goto(URL + f'#m=t&id={k}&y={y}')
            pg.wait_for_timeout(80)
            n = pg.evaluate('(()=>{let n=0;for(let i=0;i<20;i++){const b=document.querySelector(".m-bx[aria-expanded=false]");if(!b)break;b.click();n++;}return n})()')
            n += pg.evaluate('(()=>{const b=[...document.querySelectorAll("button[data-dan][aria-expanded=false]")];b.forEach(x=>x.click());return b.length})()')
            n += pg.evaluate('(()=>{const b=[...document.querySelectorAll("#m-app button.more")];b.forEach(x=>x.click());return b.length})()')
            R.clicks += n
            pg.wait_for_timeout(40)
            R.probe(pg, f'{w} 取り組み {k} {y}', '#m-app', True)
    pg.goto(URL + '#m=ichi')
    pg.wait_for_timeout(150)
    n = pg.evaluate('(()=>{const d=[...document.querySelectorAll("#m-app details")];d.forEach(x=>x.open=true);return d.length})()')
    R.clicks += n
    R.probe(pg, f'{w} 位置づけと年表', '#m-app', True)
    pg.goto(URL)
    pg.wait_for_timeout(150)
    pg.click('#m-chu-b')
    R.clicks += 1
    R.probe(pg, f'{w} 値についての注', '#m-app', True, tips=False)
    for e in errs:
        R.found.append(('コンソールのエラー', f'{w}', e))
    ctx.close()


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else 'pc'
    ws = [int(x) for x in sys.argv[2:]] or ([1280, 900] if kind == 'pc' else [390, 360])
    R = Run()
    chrome = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        for w in ws:
            (run_pc if kind == 'pc' else run_sp)(br, w, R)
        br.close()
    by = collections.defaultdict(list)
    for k, where, v in R.found:
        by[k].append((where, v))
    os.makedirs(os.path.join(ROOT, 'shots'), exist_ok=True)
    json.dump({'screens': R.screens, 'clicks': R.clicks, 'found': {k: v for k, v in by.items()}},
              open(os.path.join(ROOT, 'shots', f'junkai-{kind}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{kind} {ws}：画面 {R.screens}、押した所 {R.clicks}、見つかったもの {len(R.found)}')
    for k, v in by.items():
        uniq = collections.Counter(x[1] for x in v)
        print(f'  {k} {len(v)}件（字の種類 {len(uniq)}）')
        for t, c in uniq.most_common(6):
            ex = next(x[0] for x in v if x[1] == t)
            print(f'    {c}× {t}（例：{ex}）')
    return 1 if R.found else 0


if __name__ == '__main__':
    sys.exit(main())
