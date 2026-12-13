#!/usr/bin/env python3
"""全部の画面を機械で回して確かめる道具（tools/check.py より重い。画面を直したときに使う）。

使い方：
  python3 tools/junkai.py pc [幅...] [--page index|dai1ki]      PC（既定は 1280 と 900）
  python3 tools/junkai.py sp [幅...] [--page index|dai1ki]      スマホ（既定は 390 と 360）
  --page を付けなければ、第2期のページ（index.html）と第1期のページ（dai1ki.html）の両方を回す。
  年度・基準の報告書・年度の字・施策の数は、ページのデータ（window.KENSHO）から取る。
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
PAGES = {'index': 'file://' + os.path.join(ROOT, 'index.html'), 'dai1ki': 'file://' + os.path.join(ROOT, 'dai1ki.html')}
URL = PAGES['index']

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

# 選んだ区分の領域：四角の4辺が区分の境目の線か図の枠と同じ座標か、四角の中の丸が選んだ区分の丸だけか、
# 薄くしていない丸の件数と四角の中の丸の件数が表の数と同じか（anim=true のときは座標だけ）
REGION = r'''(anim) => { const z = window.__zu, F = z.F, g = z.geo(), out = [], c = F.cell;
 const rects = document.querySelectorAll('#fig .zreg'), td = document.querySelectorAll('#zsel td.on');
 const lg = document.getElementById('zleg-k'), lgs = !!lg && getComputedStyle(lg).display !== 'none' && lg.getClientRects().length > 0;
 if (lgs !== !!c) out.push(['区分の領域', (c ? c.join('') : 'なし') + ' 説明の行「四角」が' + (lgs ? '出ている' : '出ていない')]);
 if (!c) { if (rects.length) out.push(['区分の領域', '選んでいないのに四角がある']); if (td.length) out.push(['区分の領域', '選んでいないのに表のますに印']); return out; }
 const key = c[0] + c[1], want = z.cellRect(c);
 if (td.length !== 1) out.push(['区分の領域', key + ' 表のますの印が ' + td.length]);
 const b = document.querySelector('#zsel td.on .zg-b'), n = b ? +b.textContent : 0;
 if (b && b.getAttribute('aria-pressed') !== 'true') out.push(['区分の領域', key + ' aria-pressed が無い']);
 const ths = [...document.querySelectorAll('#zsel th.on')].map(e => e.textContent).sort().join(',');
 if (ths !== ['質' + c[1], '量' + c[0]].sort().join(',')) out.push(['区分の領域', key + ' 見出しの印 ' + ths]);
 const ax = [...document.querySelectorAll('#fig .axon')].map(e => e.textContent);
 if (want && (ax.indexOf('質' + c[1]) < 0)) out.push(['区分の領域', key + ' 軸の名前の印 ' + ax.join(',')]);
 const head = document.getElementById('zc-h');
 if (!head || head.textContent !== '量' + c[0] + '・質' + c[1] + '（' + n + '件）') out.push(['区分の領域', key + ' 一覧の頭 ' + (head && head.textContent)]);
 if (!want) { if (rects.length) out.push(['区分の領域', key + ' 図の範囲の外なのに四角がある']);
  if (!anim && [...document.querySelectorAll('#fig .pt')].some(p => p.dataset.rq === key)) out.push(['区分の領域', key + ' 範囲の外の区分の丸が図にある']); return out; }
 if (rects.length !== 1) { out.push(['区分の領域', key + ' 四角が ' + rects.length]); return out; }
 const r = rects[0], x = +r.getAttribute('x'), y = +r.getAttribute('y'), w = +r.getAttribute('width'), h = +r.getAttribute('height');
 const xs = [g.X0, g.X1, ...[...document.querySelectorAll('#fig line.rb')].map(l => +l.getAttribute('x1'))];
 const ys = [g.Y0, g.Y1, ...[...document.querySelectorAll('#fig line.qb')].map(l => +l.getAttribute('y1'))];
 const on = (v, a) => a.some(u => Math.abs(u - v) < 0.01);
 if (!on(x, xs) || !on(x + w, xs) || !on(y, ys) || !on(y + h, ys)) out.push(['区分の領域', key + ' 四角の辺が境目の線と合わない ' + [x, y, w, h].map(Math.round).join(',')]);
 /* 四角の間に境目の線が入っていないか（ちょうど1つの区分か） */
 if (xs.some(u => u > x + 0.01 && u < x + w - 0.01) || ys.some(u => u > y + 0.01 && u < y + h - 0.01)) out.push(['区分の領域', key + ' 四角が区分を2つ以上またぐ']);
 if (anim) return out;
 let inn = 0, lit = 0;
 document.querySelectorAll('#fig .pt').forEach(p => { const d = p.querySelector('.dot'), cx = +d.getAttribute('cx'), cy = +d.getAttribute('cy'), k = +p.dataset.n;
  const inside = cx > x && cx < x + w && cy > y && cy < y + h;
  if (inside) { inn += k; if (p.dataset.rq !== key) out.push(['区分の領域', key + ' 四角の中にほかの区分の丸 ' + p.dataset.rq]); }
  else if (p.dataset.rq === key) out.push(['区分の領域', key + ' 区分の丸が四角の外']);
  if (!p.classList.contains('dim')) lit += k;
  if (inside === p.classList.contains('dim')) out.push(['区分の領域', key + ' 薄くする丸の向き']); });
 if (inn !== n || lit !== n) out.push(['区分の領域', key + ' 丸の件数 中' + inn + '・濃い' + lit + ' 表' + n]);
 return out; }'''

# 成果指標の図：年度ごとに重ねて（スマホは触って）、吹き出しの字が下の表の同じ年度の値と同じか、画面の左右の外に出ないか
CHART = r'''([root, touch]) => { const out = []; let n = 0; const W = document.documentElement.clientWidth, tip = document.getElementById('tip');
 const txt = e => { const c = e.cloneNode(true); c.querySelectorAll('.dm,.vh').forEach(x => x.remove()); return c.textContent.trim(); };
 document.querySelectorAll(root + ' .chart').forEach(c => { const v = c.querySelector('svg'); if (!v || !c._hv) return;
  let tb = c.nextElementSibling; while (tb && tb.tagName !== 'TABLE') tb = tb.nextElementSibling;
  if (!tb) { out.push(['成果指標の図の吹き出し', '下の表が無い']); return; }
  const name = (c.closest('.ind,.m-box').querySelector('h5,.m-bn') || {}).textContent || '';
  v.querySelectorAll('.hl').forEach(l => { const y = l.dataset.y, rc = v.getBoundingClientRect(), x = rc.left + (+l.getAttribute('x1')) * rc.width / c._hv.W, cy = rc.top + rc.height / 2;
   v.dispatchEvent(new PointerEvent(touch ? 'pointerdown' : 'pointermove', {bubbles: true, clientX: x, clientY: cy, pointerType: touch ? 'touch' : 'mouse'}));
   if (touch) v.dispatchEvent(new MouseEvent('click', {bubbles: true, clientX: x, clientY: cy}));
   n++;
   if (touch) {
    if (!tip.hidden) out.push(['成果指標の図（スマホ）', name.slice(0, 15) + ' ' + y + ' 吹き出しが出ている']);
    if (!l.classList.contains('on') || [...v.querySelectorAll('.hl.on')].length !== 1) out.push(['成果指標の図（スマホ）', name.slice(0, 15) + ' ' + y + ' 縦の線']);
    const bold = [...tb.querySelectorAll('tbody tr')].filter(r => getComputedStyle(r.querySelector('th')).fontWeight === '700' && getComputedStyle(r.querySelector('td')).fontWeight === '700').map(r => r.querySelector('th').textContent.trim());
    const yj = (window.KENSHO.yj || {})[y] || '令和' + y.slice(1) + '年度';
    if (bold.length !== 1 || bold[0] !== yj) out.push(['成果指標の図（スマホ）', name.slice(0, 15) + ' ' + y + ' 太字の行 ' + bold.join(',')]);
    return; }
   if (tip.hidden) { out.push(['成果指標の図の吹き出し', name.slice(0, 15) + ' ' + y + ' 出ない']); return; }
   const t = tip.textContent, r = tip.getBoundingClientRect();
   if (r.left < 0 || r.right > W + 1) out.push(['吹き出しが画面の外', name.slice(0, 15) + ' ' + y + ' ' + Math.round(r.left) + '〜' + Math.round(r.right)]);
   const tr0 = tb.getBoundingClientRect(); if (r.bottom > tr0.top + 0.5 && r.top < tr0.bottom) out.push(['吹き出しが表を隠す', name.slice(0, 15) + ' ' + y]);
   if (!l.classList.contains('on')) out.push(['成果指標の図の吹き出し', name.slice(0, 15) + ' ' + y + ' 縦の線が出ない']);
   const tr = [...tb.querySelectorAll('tbody tr')].find(x => x.querySelector('th').textContent.trim().indexOf(t.split('\n')[0]) === 0);
   if (!tr) { out.push(['成果指標の図の吹き出し', name.slice(0, 15) + ' ' + y + ' 表に年度の行が無い ' + t.split('\n')[0]]); return; }
   const tds = [...tr.querySelectorAll('td')], want = [];
   if (tds[0].classList.contains('emp1')) want.push(txt(tds[0]) + (tds[0].querySelector('.dm') ? '（注あり）' : ''));
   else ['目標', '実績', '達成率'].forEach((k, i) => want.push(k + ' ' + txt(tds[i]) + (tds[i].querySelector('.dm') ? '（注あり）' : '')));
   want.forEach(w => { if (t.indexOf(w) < 0) out.push(['成果指標の図の吹き出し', name.slice(0, 15) + ' ' + y + ' 「' + w + '」が無い：' + t.replace(/\n/g, ' ')]); });
   if (tds.length > 3 && !tds[0].classList.contains('emp1')) { const u = txt(tds[3]); if (u && t.indexOf('単位 ' + u) < 0) out.push(['成果指標の図の吹き出し', name.slice(0, 15) + ' ' + y + ' 単位']); }
  });
  v.dispatchEvent(new PointerEvent('pointerout', {bubbles: true, pointerType: 'mouse', relatedTarget: document.body}));
  if (touch) { document.body.click(); if (tb.querySelector('tr.hov') || v.querySelector('.hl.on')) out.push(['成果指標の図（スマホ）', name.slice(0, 15) + ' ほかを触っても印が残る']); }
 });
 if (!touch) { const t2 = document.getElementById('tip'); if (!t2.hidden && t2.classList.contains('tipl')) out.push(['成果指標の図の吹き出し', '離しても消えない']); }
 return [n, out]; }'''

# まとめの図：丸に焦点を当て、吹き出しの点と区分が data.js の値と同じか、画面の左右の外に出ないか
DOTS = r'''(y) => { const out = [], z = window.__zu, W = document.documentElement.clientWidth, tip = document.getElementById('tip'); let n = 0;
 z.groups(y).forEach(g => { const e = document.querySelector('#fig [data-key="' + g.key + '"]'); if (!e) return; e.focus({preventScroll: true}); n++;
  if (tip.hidden) { out.push(['まとめの図の吹き出し', y + ' ' + g.key + ' 出ない']); return; }
  const t = tip.textContent, r = tip.getBoundingClientRect(), p = g.its[0].pos[y];
  if (r.left < 0 || r.right > W + 1) out.push(['吹き出しが画面の外', y + ' ' + g.key]);
  const want = ['量的検証 ' + p.x + '点（量' + p.ryo + '）', '質的検証 ' + p.q + '点（質' + p.qk + '）'];
  if (g.its.length === 1) want.push(g.its[0].id + '　' + g.its[0].name, '検証結果 ' + p.kekka);
  else { want.push('同じ位置に' + g.its.length + '件'); g.its.slice(0, 5).forEach(t2 => want.push(t2.id + '　' + t2.name + '（検証結果 ' + t2.pos[y].kekka + '）'));
   if (g.its.length > 5) want.push('ほか' + (g.its.length - 5) + '件'); }
  g.its.forEach(t2 => { if (t2.pos[y].x !== p.x || t2.pos[y].q !== p.q || t2.pos[y].ryo !== p.ryo || t2.pos[y].qk !== p.qk) out.push(['まとめの図の吹き出し', y + ' ' + g.key + ' 同じ丸の区分がそろわない']); });
  want.forEach(w => { if (t.indexOf(w) < 0) out.push(['まとめの図の吹き出し', y + ' ' + g.key + ' 「' + w + '」が無い']); });
 });
 document.activeElement.blur();
 if (!tip.hidden && tip.classList.contains('tipl')) out.push(['まとめの図の吹き出し', y + ' 焦点を外しても消えない']);
 return [n, out]; }'''

# 取り組みを選んで再生：各年度で、選んだ丸の位置・道すじの点の数・右の欄の年度・年度のボタン。終わったら5年分
PLAYSEL = r'''async ([id, zoom, cell]) => { const z = window.__zu, F = z.F, out = [], D = window.KENSHO, YS = D.years, BASE = D.base || YS[YS.length - 1], YJ = D.yj || Object.fromEntries(YS.map(y => [y, '令和' + y.slice(1) + '年度'])), yj = y => YJ[y];
 /* 年度の字（「令和3〜5年度」「平成30年度〜令和元年度」「平成27年度」）を年度の印にする */
 const yjOf = {}; YS.forEach(y => { yjOf[YJ[y]] = y; });
 const parse = (txt, add) => { for (const m of txt.matchAll(/(平成|令和)(\d+|元)(?:年度)?(?:〜(?:(平成|令和)?(\d+|元)))?年度/g)) {
   const a = yjOf[m[1] + m[2] + '年度']; if (!a) continue; const b = m[4] ? yjOf[(m[3] || m[1]) + m[4] + '年度'] : a; if (!b) continue;
   for (let i = YS.indexOf(a); i <= YS.indexOf(b); i++) add(YS[i]); } };
 z.setZoom(zoom, false); z.setCell(cell ? [cell[0], cell[1]] : null); window.__zuShow(id); F.spd = 0.02;
 const t = window.KENSHO.torikumi.find(x => x.id === id); let steps = 0;
 const snap = y => { const end = y === 'end', yy = end ? BASE : y, k = YS.indexOf(yy), p = t.pos[yy];
  const c = document.querySelector('#fig .hcur'), h = document.querySelector('#fig .hist');
  if (!c || !h) { out.push(['選んだ取り組みの再生', id + ' ' + y + ' 丸か線が無い']); return; }
  if (Math.abs(+c.getAttribute('cx') - z.sx(p.x)) > 0.01 || Math.abs(+c.getAttribute('cy') - z.sy(p.q)) > 0.01) out.push(['選んだ取り組みの再生', id + ' ' + y + ' 丸の位置']);
  if (+h.dataset.n !== k + 1) out.push(['選んだ取り組みの再生', id + ' ' + y + ' 道すじの点の数 ' + h.dataset.n]);
  const seen = new Set([yy]); YS.slice(0, k + 1).forEach(v => { if (t.pos[v].x === p.x && t.pos[v].q === p.q) seen.add(v); });
  document.querySelectorAll('#fig .hdot').forEach(d => d.dataset.ys.split(' ').forEach(v => seen.add(v)));
  if (seen.size !== k + 1 || YS.slice(0, k + 1).some(v => !seen.has(v))) out.push(['選んだ取り組みの再生', id + ' ' + y + ' 通った年度の印 ' + [...seen].join(',')]);
  const b = document.querySelector('#zyears button[aria-pressed="true"]'), tr = document.querySelector('#zsel tr.cur th');
  if (!b || b.dataset.y !== yy) out.push(['選んだ取り組みの再生', id + ' ' + y + ' 年度のボタン']);
  if (!tr || tr.textContent.indexOf(yj(yy)) !== 0) out.push(['選んだ取り組みの再生', id + ' ' + y + ' 右の欄の年度 ' + (tr && tr.textContent)]);
  const labs = [...document.querySelectorAll('#fig .laby,#fig .labc')].map(e => e.textContent).join(' '), ly = new Set();
  parse(labs, v => ly.add(v));
  if (!zoom && (ly.size !== k + 1 || YS.slice(0, k + 1).some(v => !ly.has(v)))) out.push(['選んだ取り組みの再生', id + ' ' + y + ' 年度の字 ' + labs]);
  if (end && (F.pl || F.play)) out.push(['選んだ取り組みの再生', id + ' 終わっても再生の状態が残る']);
  const lg = document.getElementById('zleg-k'), lgs = !!lg && getComputedStyle(lg).display !== 'none' && lg.getClientRects().length > 0;
  if (lgs !== !!cell) out.push(['選んだ取り組みの再生', id + ' ' + y + ' 説明の行「四角」が' + (lgs ? '出ている' : '出ていない')]);
  steps++; };
 await new Promise(done => { z.onStep = y => { snap(y); if (y === 'end') done(); }; z.play(); setTimeout(done, 20000); });
 z.onStep = null; F.spd = 1;
 if (steps !== YS.length + 1) out.push(['選んだ取り組みの再生', id + ' 年度の数 ' + steps]);
 /* 途中で年度を押すと止まる */
 F.spd = 0.3; z.play(); await new Promise(r => setTimeout(r, 400)); document.querySelector('#zyears button[data-y="' + YS[1] + '"]').click();
 await new Promise(r => setTimeout(r, 900));
 if (F.year !== YS[1] || F.pl || F.play) out.push(['選んだ取り組みの再生', id + ' 途中で年度を押しても止まらない ' + F.year]);
 if (document.querySelector('#fig .hist') && +document.querySelector('#fig .hist').dataset.n !== YS.length) out.push(['選んだ取り組みの再生', id + ' 止めたあと全部の年度が出ない']);
 F.spd = 1; z.setCell(null); z.setZoom(false, false); F.sel = null; z.setYear(BASE, false);
 return out; }'''

# 取り組みを選んだときの字（年度の字と番号）が、たがいに重ならないか
LABELS = r'''(zoom) => { const z = window.__zu, out = [], bad = []; z.setZoom(zoom, false);
 window.KENSHO.torikumi.forEach(t => { window.__zuShow(t.id);
  const L = [...document.querySelectorAll('#fig .laby,#fig .labc,#fig .labid')].map(e => [e.textContent, e.getBoundingClientRect()]);
  let hit = false;
  for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const a = L[i][1], b = L[j][1];
   const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
   if (w > 1 && h > 1) { hit = true; out.push(['年度の字の重なり', t.id + ' ' + L[i][0] + ' ／ ' + L[j][0]]); } }
  if (hit) bad.push(t.id); });
 z.F.sel = null; z.setZoom(false, false); z.setYear(window.KENSHO.base || window.KENSHO.years[window.KENSHO.years.length - 1], false); return [bad, out]; }'''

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
    """URL（いま回しているページ）を開く"""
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
    # まとめの図：区分のますを全部押し、領域を確かめる（全体と拡大、全部の年度。選んだまま年度を替えたときも）
    ys = tuple(pg.evaluate('window.KENSHO.years'))
    base = pg.evaluate('window.KENSHO.base || window.KENSHO.years[window.KENSHO.years.length - 1]')   # 第2期の data.js には base が無い

    def region(where, anim=False):
        for k, v in pg.evaluate(REGION, anim):
            R.found.append((k, where, v))
    for zoom in (False, True):
        pg.evaluate(f'window.__zu.setZoom({"true" if zoom else "false"},false)')
        zn = '拡大' if zoom else '全体'
        for y in ys:
            pg.evaluate(f'window.__zu.setYear("{y}",false)')
            cells = pg.evaluate('[...document.querySelectorAll("#zsel .zg-b")].map(b=>b.dataset.r+b.dataset.q)')
            for rq in cells:
                pg.click(f'#zsel .zg-b[data-r="{rq[0]}"][data-q="{rq[1]}"]')
                R.clicks += 1
                region(f'{w} {zn} {y} {rq}')
                if not zoom:
                    R.probe(pg, f'{w} まとめ {y} ます{rq}', '#tp-matome', tips=False)
                for y2 in ys:
                    if y2 == y:
                        continue
                    pg.evaluate(f'window.__zu.setYear("{y2}",false)')
                    R.clicks += 1
                    region(f'{w} {zn} {y}→{y2} {rq}')
                pg.evaluate(f'window.__zu.setYear("{y}",false)')
                pg.click(f'#zsel .zg-b[data-r="{rq[0]}"][data-q="{rq[1]}"]')
                R.clicks += 1
                region(f'{w} {zn} {y} {rq} 外した')
    pg.evaluate('window.__zu.setZoom(false,false)')
    # 再生と拡大の動きの途中も、四角が崩れないか（量S・質B を選んで）
    pg.evaluate(f'window.__zu.setYear("{base}",false)')
    pg.click('#zsel .zg-b[data-r="S"][data-q="B"]' if pg.query_selector('#zsel .zg-b[data-r="S"][data-q="B"]') else '#zsel .zg-b')
    pg.click('#zplay')
    for i in range(16):
        pg.wait_for_timeout(150)
        region(f'{w} 再生の途中 {i}', True)
    pg.wait_for_function('!window.__zu.F.play&&!window.__zu.F.anim', timeout=15000)
    region(f'{w} 再生のあと')
    pg.click('#zzoom')
    for i in range(4):
        pg.wait_for_timeout(120)
        region(f'{w} 拡大の途中 {i}', True)
    pg.wait_for_timeout(500)
    region(f'{w} 拡大のあと')
    pg.click('#zall')
    pg.wait_for_timeout(600)
    pg.keyboard.press('Escape')
    region(f'{w} Escape のあと')
    if pg.evaluate('window.__zu.F.cell'):
        R.found.append(('区分の領域', f'{w}', 'Escape で外れない'))
    pg.evaluate('window.__zu.setCell(null)')
    # 取り組みを選んで再生（全部の取り組み。区分のますを選んだまま・拡大したときも数件）
    for k in ids:
        for k2, v2 in pg.evaluate(PLAYSEL, [k, False, None]):
            R.found.append((k2, f'{w}', v2))
        R.clicks += 2
    for k, zoom, cell in ((ids[2], False, 'SB'), (ids[2], True, None), (ids[len(ids) // 2], True, 'SB'), (ids[-1], False, 'AA')):
        for k2, v2 in pg.evaluate(PLAYSEL, [k, zoom, cell]):
            R.found.append((k2, f'{w} 拡大{zoom} ます{cell}', v2))
        R.clicks += 3
    for zoom in (False, True):
        bad, out = pg.evaluate(LABELS, zoom)
        for k2, v2 in out:
            R.found.append((k2, f'{w} {"拡大" if zoom else "全体"}', v2))
        R.clicks += len(ids)
    # まとめの図：年度ごとに、丸を全部
    for y in ys:
        pg.evaluate(f'window.__zu.setYear("{y}",false)')
        pg.wait_for_timeout(50)
        R.probe(pg, f'{w} まとめ {y}', '#tp-matome')
        n, out = pg.evaluate(DOTS, y)
        R.clicks += n
        for k2, v2 in out:
            R.found.append((k2, f'{w} まとめ {y}', v2))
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
        n, out = pg.evaluate(CHART, [f'#pr-{k}', False])
        R.clicks += n
        R.charts = getattr(R, 'charts', 0) + n
        for k2, v2 in out:
            R.found.append((k2, f'{w} 取り組み {k}', v2))
        pg.click(f'#st-{k}-nen')
        R.clicks += 1
        for y in ys:
            pg.click(f'#p-{k} .nen-yh[data-y="{y}"]')
            n = pg.evaluate(f'(()=>{{const d=[...document.querySelectorAll("#p-{k} details")];d.forEach(x=>x.open=true);const b=[...document.querySelectorAll("#p-{k} .nb button.more")];b.forEach(x=>x.click());return d.length+b.length}})()')
            R.clicks += n + 1
            pg.wait_for_timeout(30)
            R.probe(pg, f'{w} 取り組み {k} 年度ごとの検証 {y}', f'#pr-{k}')
        pg.click(f'#p-{k} .nb-yseg .nen-y[data-y="{base}"]')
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
    ys = tuple(pg.evaluate('window.KENSHO.years'))
    base = pg.evaluate('window.KENSHO.base || window.KENSHO.years[window.KENSHO.years.length - 1]')   # 第2期の data.js には base が無い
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
            chk = pg.evaluate('''(()=>{const b=document.querySelector(".m-gc[aria-pressed=true]"),td=document.querySelectorAll("#m-grid td.on"),th=document.querySelectorAll("#m-grid th.on"),h=document.getElementById("m-gh");
              if(!b)return "押したますの印が無い";const k="量"+b.dataset.r+"・質"+b.dataset.q+"（"+b.textContent+"件）";
              if(td.length!==1||th.length!==2)return "ますか見出しの印の数 "+td.length+" "+th.length;if(!h||h.textContent!==k)return "一覧の頭 "+(h&&h.textContent);
              if(document.querySelectorAll("#m-grid .m-list li").length!==+b.textContent)return "一覧の件数";return ""})()''')
            if chk:
                R.found.append(('区分の印', f'{w} {y} ます{i}', chk))
            pg.evaluate(f'document.querySelectorAll(".m-gc")[{i}].click()')
            if pg.evaluate('document.querySelectorAll("#m-grid td.on, #m-grid th.on").length'):
                R.found.append(('区分の印', f'{w} {y} ます{i}', 'もう一度押しても外れない'))
    for k in sorted(pg.evaluate('Object.keys(window.KENSHO.kihon)')):
        pg.goto(URL + f'#m=k&k={k}&y={base}')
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
            if y == base:
                n, out = pg.evaluate(CHART, ['#m-app', True])
                R.clicks += n
                R.charts = getattr(R, 'charts', 0) + n
                for k2, v2 in out:
                    R.found.append((k2, f'{w} 取り組み {k}', v2))
                pg.evaluate('document.body.click()')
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
    global URL
    args = sys.argv[1:]
    pages = list(PAGES)
    if '--page' in args:
        i = args.index('--page')
        pages = [args[i + 1]]
        del args[i:i + 2]
    kind = args[0] if args else 'pc'
    ws = [int(x) for x in args[1:]] or ([1280, 900] if kind == 'pc' else [390, 360])
    R = Run()
    chrome = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        for pgname in pages:
            URL = PAGES[pgname]
            n0 = len(R.found)
            for w in ws:
                (run_pc if kind == 'pc' else run_sp)(br, w, R)
            R.found[n0:] = [(k, f'{pgname} {where}', v) for k, where, v in R.found[n0:]]
        br.close()
    by = collections.defaultdict(list)
    for k, where, v in R.found:
        by[k].append((where, v))
    os.makedirs(os.path.join(ROOT, 'shots'), exist_ok=True)
    json.dump({'screens': R.screens, 'clicks': R.clicks, 'found': {k: v for k, v in by.items()}},
              open(os.path.join(ROOT, 'shots', f'junkai-{kind}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{kind} {ws} {"・".join(pages)}：画面 {R.screens}、押した所 {R.clicks}、成果指標の図の年度 {getattr(R, "charts", 0)}、見つかったもの {len(R.found)}')
    for k, v in by.items():
        uniq = collections.Counter(x[1] for x in v)
        print(f'  {k} {len(v)}件（字の種類 {len(uniq)}）')
        for t, c in uniq.most_common(6):
            ex = next(x[0] for x in v if x[1] == t)
            print(f'    {c}× {t}（例：{ex}）')
    return 1 if R.found else 0


if __name__ == '__main__':
    sys.exit(main())
