#!/usr/bin/env python3
"""index.html の検査（hino-portal の共通の検査と、このページの実ブラウザでの検査）。

使い方：
  python3 tools/check.py [--no-browser] [--shots]

行うこと：
  1. hino-portal の shared/check.py --fonts --hyoki index.html（共通の部品が正本と同じ、文字の大きさ、表記、太さ、外部からの読み込み）
  2. hino-portal の tools/updates.py --lint updates.tsv（更新情報の行の形）
  3. hino-portal の shared/check_mobile.mjs index.html（幅 360px と 1024px の文字の実寸と横のはみ出し。node と Playwright があるときだけ）
  4. Python の Playwright で、幅 1280・900・390px で開き、次を確かめる（--no-browser で飛ばす）
     - コンソールのエラー 0、外への通信 0、横のはみ出し 0、見えている字の大きさが 14px 以上
     - 見えている字に「→」「▲」「▼」が無い。年度は「令和◯年度」（原典の字の引用・項目の文を除く）。作る側の言葉が無い
     - 図の丸の位置が、令和7年度の報告書の一覧表の各年度の行と同じ（全年度）。同じ位置の丸の数字が件数と同じ
     - 40の取り組みを開き、成果指標の表と基準値・最終の目標値の「注」の数が data.js と同じ。折れ線の破線の丸の数が、表の目標・実績の印の数と同じ
     - 年度ごとの検証の表が5列で、幅 390px では1つの年度だけを出し、前後に送れる
     - 注の一覧の件数と、改訂の表の行の数が data.js と同じ。画面に「違い」「値が違う」「合わない」が無い（原典の字の引用と、報告書の文の項目を除く）
     - タブ：初めは「まとめ」。左右の矢印と End で移る。#ichi・#t-2-7 で直接開く。図から取り組みのタブのその取り組みを開ける
     - 幅 360px・高さ 800px の最初の1画面に、最初の数字（検証結果の数の表）が入る
  --shots：shots/ に画像を書く（各タブの初めの状態を幅 1280・390px で、取り組みを開いた所、スマホの最初の1画面）

hino-portal は、このリポジトリと同じフォルダの hino-portal か、環境変数 HINO_PORTAL で指す。
Playwright の Chrome は /usr/bin/google-chrome があればそれを使う。終了コード：問題が無ければ 0、あれば 1。
"""
import collections
import json
import unicodedata
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTAL = os.environ.get('HINO_PORTAL') or os.path.join(os.path.dirname(ROOT), 'hino-portal')
HTML = os.path.join(ROOT, 'index.html')
URL = 'file://' + HTML
FAIL = []
OUT = {}


def ok(cond, msg):
    if not cond:
        FAIL.append(msg)
    return cond


def run(cmd, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(env or {})})
    return r.returncode, (r.stdout + r.stderr).strip()


def static():
    c, o = run([sys.executable, os.path.join(PORTAL, 'shared', 'check.py'), '--fonts', '--hyoki', HTML])
    print('[1] hino-portal shared/check.py：' + o)
    ok(c == 0 and '警告' not in o, 'shared/check.py')
    up = os.path.join(PORTAL, 'tools', 'updates.py')
    if os.path.exists(up):
        c, o = run([sys.executable, up, '--lint', os.path.join(ROOT, 'updates.tsv')])
        print('[2] hino-portal tools/updates.py --lint：' + (o or f'終了コード {c}'))
        ok(c == 0, 'updates.py --lint')
    else:
        print('[2] hino-portal に tools/updates.py が無いので飛ばした')
    mod = os.environ.get('PLAYWRIGHT_MODULE')
    if not mod:
        for m in ('/opt/node-tools/node_modules/playwright/index.mjs', '/opt/npm-tools/node_modules/playwright/index.mjs'):
            if os.path.exists(m):
                mod = m
                break
    mj = os.path.join(PORTAL, 'shared', 'check_mobile.mjs')
    if mod and os.path.exists(mj):
        c, o = run(['node', mj, HTML], env={'PLAYWRIGHT_MODULE': mod})
        print('[3] hino-portal shared/check_mobile.mjs：' + o.replace('\n', ' / ')[:600])
        ok(c == 0, 'check_mobile.mjs')
    else:
        print('[3] node の Playwright が無いので check_mobile.mjs を飛ばした')


BASIC = r'''() => {
 const r={};r.overflow=document.documentElement.scrollWidth-document.documentElement.clientWidth;
 let mn=99,where='';
 document.querySelectorAll('body *').forEach(e=>{const cs=getComputedStyle(e);if(cs.display==='none'||cs.visibility==='hidden')return;
  if(!e.getClientRects().length||e.closest('.vh'))return;let has=false;for(const n of e.childNodes){if(n.nodeType===3&&n.textContent.trim()){has=true;break;}}
  if(!has)return;const f=parseFloat(cs.fontSize);if(f<mn){mn=f;where=e.tagName+':'+e.textContent.slice(0,20);}});
 r.minFont=mn;r.minWhere=where;return r;}'''

# 見えている字の決まり。原典の字（<q>、項目の文、報告書ごとの値、成果指標の名前）は見ない
TEXTRULE = r'''() => {
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let s='';const bad=[];
 while(w.nextNode()){const n=w.currentNode,e=n.parentElement;if(!e||e.closest('script,style,footer,.portal-siblings,.portal-head,details.bv'))continue;
  if(e.closest('q,li,.vals,.genten,.ind h5,.nen-t dt,.ist,.tantou,.ltan,.popi,.zsel h3,.ncard h4,.tbtn,dd,.kname,.y5 td'))continue;
  const cs=getComputedStyle(e);if(cs.display==='none'||!e.getClientRects().length)continue;s+=n.textContent+'\n';}
 s+=[...document.querySelectorAll('main [aria-label]')].map(e=>e.getAttribute('aria-label')).join('\n');
 if(/[→▲▼]/.test(s))bad.push('矢印');
 const r=s.replace(/【[^】]*】/g,'');
 const m=r.match(/(^|[^A-Za-z])R[1-9](?![0-9])/g);if(m)bad.push('R の年度 '+m.slice(0,5).join(' '));
 ['起票','検収','構造化','台帳','下書き','材料','KPI','依頼者','段1','H4'].forEach(x=>{if(s.indexOf(x)>=0)bad.push('作る側の言葉 '+x+'：'+s.slice(Math.max(0,s.indexOf(x)-20),s.indexOf(x)+20));});
 return bad;}'''

FIGPOS = r'''() => {const Z=window.__zu,F=Z.F;
 const xt=[...document.querySelectorAll('#fig .xt')].map(l=>[+l.dataset.v,+l.getAttribute('x1')]);
 const yt=[...document.querySelectorAll('#fig .yt')].map(l=>[+l.dataset.q,+l.getAttribute('y1')]);
 const a=xt[0],b=xt[xt.length-1],c=yt[0],d=yt[yt.length-1];const got={},cnt=[];
 document.querySelectorAll('#fig .pt').forEach(g=>{const dot=g.querySelector('.dot'),cx=+dot.getAttribute('cx'),cy=+dot.getAttribute('cy');
  const vx=a[0]+(b[0]-a[0])*(cx-a[1])/(b[1]-a[1]),vq=c[0]+(d[0]-c[0])*(cy-c[1])/(d[1]-c[1]);
  g.dataset.ids.split(' ').forEach(id=>{got[id]=[Math.round(vx*1000)/1000,Math.round(vq*1000)/1000];});cnt.push([+g.dataset.n,cx,cy]);});
 const nums=[...document.querySelectorAll('#fig .cnt')].map(t=>[+t.textContent,+t.getAttribute('x'),+t.getAttribute('y')-5]);
 return {year:F.year,got:got,cnt:cnt,nums:nums};}'''

WORDS = r'''() => {document.querySelectorAll('details').forEach(d=>d.open=true);
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let s='';
 while(w.nextNode()){const e=w.currentNode.parentElement;if(!e||e.closest('script,style,q,.nen-t li,.cols li'))continue;s+=w.currentNode.textContent+'\n';}
 s+=[...document.querySelectorAll('[aria-label],[data-tip]')].map(e=>(e.getAttribute('aria-label')||'')+(e.getAttribute('data-tip')||'')).join('\n');
 const bad=[];['違い','値が違う','合わない'].forEach(x=>{const i=s.indexOf(x);if(i>=0)bad.push(x+'：'+s.slice(Math.max(0,i-25),i+15));});return bad;}'''

MARKS = r'''() => {const D=window.KENSHO,out={tbl:0,kj:0,want_tbl:0,want_kj:0,ring:0,want_ring:0,nen5:0};
 D.torikumi.forEach(t=>{window.__goTo(t.id,false);const p=document.getElementById('p-'+t.id);
  out.tbl+=p.querySelectorAll('.ind table .dm').length;out.kj+=p.querySelectorAll('.ind dl.kv .dm').length;
  out.ring+=p.querySelectorAll('.chart .dmk').length;
  window.__subSel&&0;p.querySelectorAll('.stab[data-k=nen]').forEach(b=>b.click());const tr=p.querySelector('.nen-t thead tr');if(tr&&tr.querySelectorAll('th[scope=col]').length===5)out.nen5++;
  t.shihyo.forEach(s=>{s.rows.forEach(r=>{if(r.d){const ks=Object.keys(r.d);out.want_tbl+=ks.length;
    ks.forEach(k=>{if(k!=='tasseiritsu'&&r[k]!==''&&!isNaN(parseFloat(String(r[k]).normalize('NFKC').replace(/[,\s%]/g,''))))out.want_ring++;});}});
   if(s.kijun&&s.kijun.d)out.want_kj++;if(s.goal.d)out.want_kj++;});});
 return out;}'''


def browser(shots):
    import csv
    from playwright.sync_api import sync_playwright
    td = os.environ.get('HINO_TOWN_DOCS') or os.path.join(os.path.dirname(ROOT), 'hino-town-docs')
    IR = {}
    for r in csv.DictReader(open(os.path.join(td, 'data/struct/senryaku-ichiran.tsv'), encoding='utf-8'), delimiter='\t'):
        if r['doc'] == 'hyoka-r7-senryaku-kensho':
            IR[(r['kihon_no'] + '-' + r['no'], r['nendo'].lower())] = (int(r['ten1']), sum(int(r[f'ten{i}']) for i in range(2, 6)))
    sd = os.path.join(ROOT, 'shots')
    if shots:
        os.makedirs(sd, exist_ok=True)
    chrome = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()

        def page(w, h=900):
            ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
            pg = ctx.new_page()
            errs, reqs = [], []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('request', lambda r: reqs.append(r.url) if not r.url.startswith(('file://', 'data:')) else None)
            pg.goto(URL)
            pg.wait_for_timeout(400)
            return ctx, pg, errs, reqs

        def shot(pg, name, sel, sel2=None, maxh=4000):
            if not shots:
                return
            w = pg.viewport_size['width']
            box = pg.evaluate('''([a,b])=>{const A=document.querySelector(a).getBoundingClientRect(),B=document.querySelector(b||a).getBoundingClientRect();return [A.top+scrollY,B.bottom+scrollY]}''', [sel, sel2])
            y0 = max(0, int(box[0]) - 8)
            pg.screenshot(path=os.path.join(sd, name), full_page=True, clip={'x': 0, 'y': y0, 'width': w, 'height': min(maxh, int(box[1] - box[0]) + 16)})

        for w in (1280, 900, 390):
            ctx, pg, errs, reqs = page(w)
            b = pg.evaluate(BASIC)
            tr = pg.evaluate(TEXTRULE)
            ok(b['overflow'] <= 0, f'{w}: 横のはみ出し {b["overflow"]}')
            ok(b['minFont'] >= 14, f'{w}: 小さい字 {b["minFont"]} {b["minWhere"]}')
            ok(not tr, f'{w}: 字の決まり {tr}')
            if w >= 768:
                bad = []
                for y in ('r3', 'r4', 'r5', 'r6', 'r7'):
                    pg.evaluate(f'window.__zu.setYear("{y}",false)')
                    pg.wait_for_timeout(50)
                    f = pg.evaluate(FIGPOS)
                    bad += [(k, y) for k in f['got'] if tuple(f['got'][k]) != IR[(k, y)]]
                    ok(len(f['got']) == 40, f'{w}: 図の丸 {y} {len(f["got"])}')
                    nums = {(round(x), round(yy)): n for n, x, yy in f['nums']}
                    for n, x, yy in f['cnt']:
                        if n > 1:
                            ok(nums.get((round(x), round(yy))) == n, f'{w}: 丸の数字 {y} {n}')
                ok(not bad, f'{w}: 図の丸の位置が一覧表と違う {bad[:5]}')
                pg.evaluate('window.__zu.setYear("r7",false)')
            if w == 1280:
                cnt = pg.evaluate('''()=>{const D=window.KENSHO;let want=0;D.torikumi.forEach(t=>{want+=t.nchu;});
                  return {want:want,chu:document.querySelectorAll('#chu-list li').length,n:+document.getElementById('chu-n').textContent,
                  kaitei:D.kaitei.map(k=>k.rows.length),kaitei_rows:document.querySelectorAll('#kaitei tbody tr').length,hokoku:D.hokoku.length,
                  np:document.querySelectorAll('.np-pt').length,tabs:document.querySelectorAll('.ttab').length}}''')
                ok(cnt['chu'] == cnt['want'] == cnt['n'], f'注の一覧の件数 {cnt}')
                ok(cnt['kaitei_rows'] == sum(cnt['kaitei']) + cnt['hokoku'], f'改訂の表の行 {cnt}')
                ok(cnt['np'] == 9 and cnt['tabs'] == 3, f'年表の出来事とタブの数 {cnt}')
                OUT['chu'] = cnt
                # タブ：初めは「まとめ」。矢印キーで移る。# で直接開ける
                tb = pg.evaluate('''()=>{const s=[...document.querySelectorAll('.ttab')].map(b=>b.getAttribute('aria-selected'));
                  return {sel:s,shown:[...document.querySelectorAll('.tpanel')].filter(p=>!p.hidden).map(p=>p.id)}}''')
                ok(tb['sel'] == ['true', 'false', 'false'] and tb['shown'] == ['tp-matome'], f'初めのタブ {tb}')
                pg.focus('#tab-matome')
                pg.keyboard.press('ArrowRight')
                k = pg.evaluate('[document.activeElement.id,location.hash,document.getElementById("tp-torikumi").hidden]')
                ok(k == ['tab-torikumi', '#torikumi', False], f'矢印キーでタブを移る {k}')
                pg.keyboard.press('End')
                k = pg.evaluate('[document.activeElement.id,document.getElementById("tp-ichi").hidden]')
                ok(k == ['tab-ichi', False], f'End で最後のタブ {k}')
                pg.goto(URL + '#ichi')
                pg.wait_for_timeout(300)
                k = pg.evaluate('[document.getElementById("tp-ichi").hidden,document.getElementById("tab-ichi").getAttribute("aria-selected")]')
                ok(k == [False, 'true'], f'#ichi で開く {k}')
                pg.goto(URL + '#t-2-7')
                pg.wait_for_timeout(300)
                k = pg.evaluate('[document.getElementById("tp-torikumi").hidden,!!document.getElementById("p-2-7")&&!document.getElementById("p-2-7").hidden]')
                ok(k == [False, True], f'#t-2-7 で取り組みを開く {k}')
                pg.goto(URL)
                pg.wait_for_timeout(300)
                for t in ('matome', 'torikumi', 'ichi'):
                    pg.evaluate(f'document.getElementById("tab-{t}").click()')
                    pg.wait_for_timeout(200)
                    if shots:
                        pg.screenshot(path=os.path.join(sd, f'tab-{t}-1280.png'), full_page=True)
                    if t == 'ichi':
                        shot(pg, 'ichi-kaitei-1280.png', '#kaitei')
                    tr = pg.evaluate(TEXTRULE)
                    ok(not tr, f'{w}: {t} のタブの字の決まり {tr}')
                pg.evaluate('document.getElementById("tab-matome").click()')
                pg.wait_for_timeout(200)
                pg.evaluate('window.__zuShow("3-3")')
                pg.wait_for_timeout(200)
                # 図で選んで「取り組みのタブで…開く」
                pg.click('#zgolist')
                pg.wait_for_timeout(300)
                k = pg.evaluate('[document.getElementById("tp-torikumi").hidden,!!document.getElementById("p-3-3")&&!document.getElementById("p-3-3").hidden]')
                ok(k == [False, True], f'図から取り組みを開く {k}')
                mk = pg.evaluate(MARKS)
                OUT['marks'] = mk
                ok(mk['tbl'] == mk['want_tbl'], f'表の「違い」の印 {mk}')
                ok(mk['kj'] == mk['want_kj'], f'基準値・最終の目標値の印 {mk}')
                ok(mk['ring'] == mk['want_ring'], f'折れ線の破線の丸 {mk}')
                ok(mk['nen5'] == 40, f'年度ごとの検証の表の列 {mk}')
                tr = pg.evaluate(TEXTRULE)
                ok(not tr, f'{w}: 40件を開いた字の決まり {tr}')
                b = pg.evaluate(BASIC)
                ok(b['minFont'] >= 14, f'{w}: 40件を開いた小さい字 {b}')
                for sub in ('nen',):
                    pg.evaluate(f'document.querySelectorAll(".stab[data-k={sub}]").forEach(b=>b.click())')
                    pg.wait_for_timeout(300)
                    wd = pg.evaluate(WORDS)
                    ok(not wd, f'画面に「違い」「値が違う」「合わない」が無い（{sub}） {wd}')
                pg.evaluate('document.getElementById("tab-ichi").click()')
                wd = pg.evaluate(WORDS)
                ok(not wd, f'画面に「違い」「値が違う」「合わない」が無い {wd}')
                OUT['words'] = 'ok' if not wd else wd
                pg.goto(URL)
                pg.wait_for_timeout(300)
                pg.evaluate('window.__goTo("3-6",false)')
                pg.wait_for_timeout(200)
                pg.locator('#p-3-6 .ind').nth(1).locator('dl.kv .dm').first.click()
                pg.wait_for_timeout(100)
                shot(pg, 'torikumi-hiraku-chu-1280.png', '#t-3-6', '#pr-3-6')
                pg.keyboard.press('Escape')
                if shots:
                    pg.evaluate('document.getElementById("chu").open=true')
                    pg.wait_for_timeout(100)
                    shot(pg, 'chu-ichiran-1280.png', '.chu-sec', maxh=6000)
                    pg.evaluate('document.getElementById("chu").open=false')
                    pg.evaluate('document.getElementById("tab-torikumi").click()')
                    pg.wait_for_timeout(200)
                    shot(pg, 'torikumi-ichiran-1280.png', '#h-list', '#list')
                pg.click('#st-3-6-nen')
                pg.wait_for_timeout(200)
                shot(pg, 'torikumi-hiraku-nendo-1280.png', '#t-3-6', '#pr-3-6')
                pg.click('#p-3-6 .nen-yh[data-y="r5"]')
                pg.wait_for_timeout(100)
                k = pg.evaluate('[document.querySelector("#p-3-6 .nb-top").textContent,document.querySelectorAll("#p-3-6 .nb-l").length,document.querySelector("#p-3-6 .nb-yseg .nen-y[aria-pressed=true]").dataset.y]')
                ok(k == ['令和5年度の報告書の文', 1, 'r5'], f'年度の見出しで文の年度が替わる {k}')
                shot(pg, 'torikumi-hiraku-nendo-r5-1280.png', '#t-3-6', '#pr-3-6')
            if w == 390:
                for mw in (390, 360):
                    pg.set_viewport_size({'width': mw, 'height': 800})
                    H = {}

                    def mshot(name, key):
                        pg.wait_for_timeout(250)
                        H[key] = pg.evaluate('document.documentElement.scrollHeight')
                        bb = pg.evaluate(BASIC)
                        ok(bb['overflow'] <= 0 and bb['minFont'] >= 14, f'{mw}: {key} はみ出しか小さい字 {bb}')
                        tr = pg.evaluate(TEXTRULE)
                        ok(not tr, f'{mw}: {key} 字の決まり {tr}')
                        if shots:
                            pg.screenshot(path=os.path.join(sd, f'm-{name}-{mw}.png'), full_page=True)
                    pg.goto(URL)
                    pg.wait_for_timeout(400)
                    vis = pg.evaluate('[getComputedStyle(document.querySelector("main")).display,getComputedStyle(document.getElementById("m-app")).display]')
                    ok(vis == ['none', 'block'], f'{mw}: PC の作りが隠れ、狭い画面の作りが出る {vis}')
                    y = pg.evaluate('document.querySelector(".m-cn").getBoundingClientRect().bottom')
                    ok(y <= 800, f'{mw}: 最初の1画面に最初の数字 {y}')
                    OUT[f'first_number_bottom_{mw}'] = round(y)
                    cn = pg.evaluate('[...document.querySelectorAll(".m-cb")].map(e=>e.innerText.replace(/\\s+/g,""))')
                    ok(cn == ['A32優れている', 'B8実施できている'], f'{mw}: 令和7年度の数 {cn}')
                    small = pg.evaluate('[...document.querySelectorAll("#m-app button, #m-app a.m-row, #m-app input")].filter(e=>e.getClientRects().length&&e.getBoundingClientRect().height<43.5).map(e=>e.className+":"+e.textContent.slice(0,10))')
                    ok(not small, f'{mw}: 高さ44px 未満の押す所 {small[:5]}')
                    mshot('hajime-r7', '初めの画面（令和7年度）')
                    pg.click('.m-yb[data-y="r3"]')
                    cn3 = pg.evaluate('[document.querySelector(".m-h").textContent,location.hash]')
                    ok(cn3[0] == '令和3年度の検証結果' and 'y=r3' in cn3[1], f'{mw}: 年度の切り替え {cn3}')
                    mshot('hajime-r3', '初めの画面（令和3年度）')
                    pg.click('.m-yb[data-y="r7"]')
                    pg.click('#m-grid-b')
                    pg.click('.m-gc[data-r="S"][data-q="B"]')
                    mshot('kubun', '区分ごとの数を開いた所')
                    pg.goto(URL)
                    pg.wait_for_timeout(300)
                    pg.fill('#m-q', '観光')
                    k = pg.evaluate('document.querySelectorAll("#m-qres a.m-row").length')
                    ok(k >= 1, f'{mw}: 探す欄 {k}')
                    mshot('sagasu', '探す欄に字を入れた所')
                    pg.click('a[data-mk="3"]')
                    f = pg.evaluate('[document.activeElement.className,location.hash]')
                    ok(f[0] == 'm-h' and f[1].startswith('#m=k&k=3'), f'{mw}: 基本目標3 の画面と見出しへのフォーカス {f}')
                    mshot('kihon3', '基本目標3')
                    pg.click('a[data-mt="3-6"]')
                    mshot('t36-r7', '取り組み3-6（令和7年度）')
                    pg.click('.m-yp')
                    pg.click('.m-yp')
                    k = pg.evaluate('[document.querySelector(".m-yn").textContent,location.hash]')
                    ok(k[0] == '令和5年度' and 'y=r5' in k[1], f'{mw}: 年度の送り {k}')
                    mshot('t36-r5', '取り組み3-6（令和5年度）')
                    pg.click('.m-bx[data-n="1"]')
                    k = pg.evaluate('[document.querySelectorAll(".m-chart > svg").length,document.querySelectorAll(".m-5 tbody tr").length]')
                    ok(k == [1, 5], f'{mw}: 成果指標の箱を開く {k}')
                    mshot('t36-hako', '成果指標の箱を開いた所')
                    pg.click('.m-bx[data-n="1"]')
                    pg.click('button[data-dan="kp"]')
                    pg.click('button[data-dan="jokyo"]')
                    k = pg.evaluate('document.querySelectorAll("#m-dan-jokyo li").length')
                    ok(k >= 1, f'{mw}: 文の段を開く {k}')
                    mshot('t36-dan', '文の段を開いた所')
                    pg.go_back()
                    pg.wait_for_timeout(300)
                    k = pg.evaluate('[document.getElementById("m-app").dataset.m,location.hash]')
                    ok(k[0] == 'k', f'{mw}: ブラウザの戻るで基本目標へ {k}')
                    pg.goto(URL + '#m=t&id=2-7&y=r4')
                    pg.wait_for_timeout(300)
                    k = pg.evaluate('[document.getElementById("m-app").dataset.m,document.querySelector(".m-yn").textContent]')
                    ok(k == ['t', '令和4年度'], f'{mw}: # で取り組みと年度を直接開く {k}')
                    pg.goto(URL + '#m=ichi')
                    pg.wait_for_timeout(300)
                    mshot('ichi', '位置づけと年表')
                    pg.goto(URL)
                    pg.wait_for_timeout(300)
                    pg.click('#m-chu-b')
                    k = pg.evaluate('document.querySelectorAll("#m-chu li").length')
                    ok(k == OUT['chu']['want'], f'{mw}: 値についての注 {k}')
                    mshot('chu', '値についての注を開いた所')
                    OUT[f'm_heights_{mw}'] = H
                pg.set_viewport_size({'width': 390, 'height': 900})
                b = pg.evaluate(BASIC)
            ok(not errs, f'{w}: コンソールのエラー {errs[:3]}')
            ok(not reqs, f'{w}: 外への通信 {reqs[:3]}')
            OUT[f'w{w}'] = {'errors': len(errs), 'requests': len(reqs), 'overflow': b['overflow'], 'minFont': b['minFont']}
            ctx.close()
        br.close()


def tsv(path):
    ls = open(path, encoding='utf-8').read().rstrip('\n').split('\n')
    h = ls[0].split('\t')
    return [dict(zip(h, l.split('\t'))) for l in ls[1:]]


def kensho_json():
    """kensho.json：形、件数、入れない項目・使わない字、hino-town-docs の5つの表との照らし合わせ"""
    td = os.environ.get('HINO_TOWN_DOCS') or os.path.join(os.path.dirname(ROOT), 'hino-town-docs')
    try:
        K = json.load(open(os.path.join(ROOT, 'kensho.json'), encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        ok(False, f'kensho.json を JSON として読めない：{e}')
        return
    T = K['取り組み']
    ok(K['形の版'] == 1, 'kensho.json の形の版')
    ok(len(T) == 40, f'kensho.json の取り組みが {len(T)}')
    ok(sum(len(t['成果指標']) for t in T) == 65, 'kensho.json の成果指標が65でない')
    ok(all(len(t['年度ごとの検証']) == 5 and len(t['文']) == 5 for t in T), 'kensho.json の年度ごとの検証か文が5つでない')
    # 入れない項目と、使わない字（項目の名前と、値についての文。報告書の文の中は見ない）
    keys = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                keys.add(k)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(K)
    ng = [k for k in keys if any(w in k for w in ('査定', '差', '改善', '悪化', '和', '座標', '違い', '合わない')) or k in ('x', 'q', 'pos')]
    ok(not ng, f'kensho.json に入れない項目か使わない字の項目名：{ng}')
    ok(not any(w in K['値について'] for w in ('違い', '値が違う', '合わない')), 'kensho.json の値についての文に使わない字')
    # 定義：決まった項目、区分の名前が年度ごとの検証に出てくる字を全部含む、使わない字が無い
    D = K.get('定義')
    ok(isinstance(D, dict) and list(K).index('定義') == list(K).index('値について') + 1, 'kensho.json に「定義」が無いか、値についての次でない')
    if isinstance(D, dict):
        ok(list(D) == ['読み方', '点', '量的検証の区分', '質的検証の区分', '検証結果', '項目', '入れていないもの', '定義のもと'], f'定義の項目：{list(D)}')
        ok(list(D.get('点', {})) == ['①', '②', '③', '④', '⑤', '合計'], '定義の点の項目')
        ok(set(D.get('項目', {})) == {'担当部署', '総合戦略の本文', '年度ごとの検証', 'KPIの達成度', '成果指標', '文', '注', '注記', 'ページ'}, '定義の項目の説明')
        used = {e[c] for t in T for e in t['年度ごとの検証'] for c in ('量的検証', '質的検証', '検証結果')}
        used |= {n[c] for t in T for e in t['年度ごとの検証'] for n in e['注'] for c in ('量的検証', '質的検証', '検証結果')}
        names = set(D['量的検証の区分']) | set(D['質的検証の区分']) | set(D['検証結果'])
        ok(used <= names, f'定義に無い区分の字：{sorted(used - names)}')
        ok(set(D['量的検証の区分']) == {'量' + a for a in 'SABCD'} and set(D['質的検証の区分']) == {'質' + a for a in 'SABCD'} and set(D['検証結果']) == set('SABCD'), '定義の区分の名前')
        dt = json.dumps(D, ensure_ascii=False)
        ok(not any(w in dt for w in ('違い', '値が違う', '合わない')), '定義の文に使わない字')
        ok(bool(D['定義のもと']) and all(x.get('url') and x.get('ページ') for x in D['定義のもと']), '定義のもと')
    if not os.path.isdir(os.path.join(td, 'data', 'struct')):
        ok(False, 'kensho.json の照らし合わせ：hino-town-docs が無い')
        return
    S = {x: tsv(os.path.join(td, 'data', 'struct', f'senryaku-{x}.tsv')) for x in ('sheet', 'kpi', 'bun', 'tantou', 'ichiran')}
    YJ = lambda y: '令和' + y[1] + '年度'
    nen = lambda x: re.sub(r'\s', '', unicodedata.normalize('NFKC', x))
    doc = lambda y: f'hyoka-{y.lower()}-senryaku-kensho'
    n = 0
    bad = []

    def eq(a, b, where):
        nonlocal n
        n += 1
        if a != b:
            bad.append(f'{where}：{a!r} ／ {b!r}')
    sheet = {(r['doc'], r['kihon_no'], r['no']): r for r in S['sheet']}
    pages = {}
    for r in S['sheet']:
        pages[(r['doc'], r['page'])] = (r['kihon_no'], r['no'])
    ich = {(r['doc'], r['kihon_no'], r['no'], r['nendo']): r for r in S['ichiran']}
    TEN = [('ten1', '①'), ('ten2', '②'), ('ten3', '③'), ('ten4', '④'), ('ten5', '⑤'), ('gokei', '合計')]
    RAN = {'jokyo': '取り組み状況', 'seika': '実施したことの成果や効果', 'dekiteinai': '実施できていないこと', 'konnan': '実施が困難なこと',
           'kongo': '今後の取り組み', 'fumaete': '基本目標、基本的方向を踏まえて', 'kadai': '今後の課題', 'comment': '外部検証のコメント'}

    def owner(d, page):
        return pages.get((d, page)) or pages.get((d, str(int(page) - 1)))
    for t in T:
        kb, no = str(t['基本目標№']), str(t['取り組み№'])
        eq(t['ID'], f'{kb}-{no}', 'ID')
        s7 = sheet[(doc('R7'), kb, no)]
        eq(t['取り組み名'], s7['name'], t['ID'] + ' 名前')
        eq(t['取り組みの方向'], s7['houkou'], t['ID'] + ' 方向')
        tan = sorted((int(r['n']), r['ji']) for r in S['tantou'] if r['doc'] == doc('R7') and owner(r['doc'], r['page']) == (kb, no))
        eq(len(t['担当部署']), len(tan), t['ID'] + ' 担当部署の数')
        for x, (_, j) in zip(t['担当部署'], tan):
            eq(x, j, t['ID'] + ' 担当部署')
        for e in t['年度ごとの検証']:
            r = ich[(doc('R7'), kb, no, e['年度'])]
            for c, lab in TEN:
                eq(e['点'][lab], r[c], f"{t['ID']} {e['年度']} {lab}")
            for c, lab in (('ryo', '量的検証'), ('shitsu', '質的検証'), ('kekka', '検証結果')):
                eq(e[lab], r[c], f"{t['ID']} {e['年度']} {lab}")
            want = []
            for y in ('R3', 'R4', 'R5', 'R6'):
                o = ich[(doc(y), kb, no, e['年度'])]
                if o['note'] != '斜線' and any(o[c] != r[c] for c, _ in TEN + [('ryo', 0), ('shitsu', 0), ('kekka', 0)]):
                    want.append({'報告書': YJ(y), '点': {lab: o[c] for c, lab in TEN}, '量的検証': o['ryo'], '質的検証': o['shitsu'], '検証結果': o['kekka']})
            eq(e['注'], want, f"{t['ID']} {e['年度']} 一覧表の注")
        for e in t['KPIの達成度']:
            sh = sheet[(doc(e['年度']), kb, no)]
            eq(e['値'], sh['tasseido'], f"{t['ID']} {e['年度']} KPIの達成度")
            eq(str(e['ページ']), sh['page'], f"{t['ID']} {e['年度']} KPIの達成度のページ")
        eq([e['年度'] for e in t['KPIの達成度']], ['R4', 'R5', 'R6', 'R7'], t['ID'] + ' KPIの達成度の年度')
        # 成果指標：令和7年度の報告書のシートの指標を、番号の順に
        kp = collections.defaultdict(list)
        for r in S['kpi']:
            if r['doc'] == doc('R7') and owner(r['doc'], r['page']) == (kb, no):
                kp[int(r['shihyo_n'])].append(r)
        eq(len(t['成果指標']), len(kp), t['ID'] + ' 成果指標の数')
        for s, sn in zip(t['成果指標'], sorted(kp)):
            rows = kp[sn]
            eq(s['指標名'], rows[0]['shihyo'], t['ID'] + ' 指標名')
            kj = [r for r in rows if r['shu'] == 'kijun']
            eq(s['基準値'], {'年度の字': kj[0]['nendo'], '値': kj[0]['jisseki']} if kj else None, t['ID'] + ' 基準値')
            ny = {nen(r['nendo']): r for r in rows if r['shu'] == 'nendo'}
            for v in s['年度ごとの値']:
                r = ny[YJ(v['年度'])]
                for c, lab in (('mokuhyo', '目標'), ('jisseki', '実績'), ('tasseiritsu', '達成率')):
                    eq(v[lab], r[c], f"{t['ID']} {s['指標名'][:10]} {v['年度']} {lab}")
            eq(s['単位'], [r['tani'] for r in rows if r['tani']][0], t['ID'] + ' 単位')
            # 注：その報告書のこの取り組みのシートに、同じ年度・同じ欄の字として在る
            for c in s['注']:
                cand = [r for r in S['kpi'] if r['doc'] == doc('R' + c['報告書'][2]) and owner(r['doc'], r['page']) == (kb, no)]
                if c['項目'] == '基準値':
                    hit = any(r['shu'] == 'kijun' and r['jisseki'] == c['値'] for r in cand)
                else:
                    col = {'目標': 'mokuhyo', '実績': 'jisseki', '達成率': 'tasseiritsu'}[c['項目']]
                    hit = any(r['shu'] == 'nendo' and nen(r['nendo']) == YJ(c['年度']) and r[col] == c['値'] for r in cand)
                eq(hit, True, f"{t['ID']} 注 {c}")
        for b in t['文']:
            for ran, lab in RAN.items():
                want = [l for _, l in sorted((int(r['n']), r['line']) for r in S['bun'] if r['doc'] == doc(b['年度']) and r['ran'] == ran and owner(r['doc'], r['page']) == (kb, no))]
                eq(len(b[lab]), len(want), f"{t['ID']} {b['年度']} {lab} の項目の数")
                for i, (x, w) in enumerate(zip(b[lab], want)):
                    eq(x, w, f"{t['ID']} {b['年度']} {lab} {i + 1}")
    print(f'[5] kensho.json：取り組み {len(T)}、成果指標 {sum(len(t["成果指標"]) for t in T)}、hino-town-docs の5つの表と照らした値 {n}、合わない値 {len(bad)}')
    ok(not bad, 'kensho.json と hino-town-docs の表：' + '；'.join(bad[:5]))


def main():
    shots = '--shots' in sys.argv
    static()
    kensho_json()
    if '--no-browser' not in sys.argv:
        browser(shots)
        print('[4] 実ブラウザ：' + json.dumps(OUT, ensure_ascii=False))
    if FAIL:
        print('問題 %d 件' % len(FAIL))
        for f in FAIL:
            print('  - ' + f)
        return 1
    print('問題なし')
    return 0


if __name__ == '__main__':
    sys.exit(main())
