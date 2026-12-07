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
     - 40の取り組みを開き、成果指標の表と基準値・最終の目標値の「違い」の印の数が data.js と同じ。折れ線の破線の丸の数が、表の目標・実績の印の数と同じ
     - 年度ごとの検証の表が5列で、幅 390px では1つの年度だけを出し、前後に送れる
     - 値が違う成果指標の3つの区分の行の数が data.js と同じ
  --shots：shots/ に画像を書く（入口と年表、図、年度ごとの検証、「違い」の印、3つの区分、幅 390px の上から下まで）

hino-portal は、このリポジトリと同じフォルダの hino-portal か、環境変数 HINO_PORTAL で指す。
Playwright の Chrome は /usr/bin/google-chrome があればそれを使う。終了コード：問題が無ければ 0、あれば 1。
"""
import json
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
  if(e.closest('q,li,.vals,.ind h5,.nen-t dt,.ist,.tantou,.popi,.zsel h3,.ncard h4,.tbtn,dd,.kname,.y5 td'))continue;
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

MARKS = r'''() => {const D=window.KENSHO,out={tbl:0,kj:0,want_tbl:0,want_kj:0,ring:0,want_ring:0,nen5:0};
 D.torikumi.forEach(t=>{window.__goTo(t.id,false);const p=document.getElementById('p-'+t.id);
  out.tbl+=p.querySelectorAll('.ind table .dm').length;out.kj+=p.querySelectorAll('.ind dl.kv .dm').length;
  out.ring+=p.querySelectorAll('.chart .dmk').length;
  const tr=p.querySelector('.nen-t thead tr');if(tr&&tr.children.length===5)out.nen5++;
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
                cnt = pg.evaluate('''()=>{const D=window.KENSHO,c={a:0,b:0,c:0};D.diffs.forEach(d=>c[d.kind]++);
                  return {want:c,a:document.querySelectorAll('#tblDiffA tbody tr').length,b:document.querySelectorAll('#tblDiffB tbody tr').length,
                  c:document.querySelectorAll('#tblDiffC tbody tr').length,np:document.querySelectorAll('.np-pt').length}}''')
                ok(cnt['a'] == cnt['want']['a'] and cnt['b'] == cnt['want']['b'] and cnt['c'] == cnt['want']['c'], f'区分の行の数 {cnt}')
                ok(cnt['np'] == 9, f'年表の出来事 {cnt["np"]}')
                OUT['kubun'] = cnt
                shot(pg, 'a-iriguchi-nenpyo-1280.png', '.portal-page', '#nenpyo')
                pg.evaluate('document.getElementById("zu").scrollIntoView()')
                pg.evaluate('window.__zuShow("3-3")')
                pg.wait_for_timeout(200)
                shot(pg, 'b-zu-1280.png', '#zu')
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
                pg.goto(URL)
                pg.wait_for_timeout(300)
                pg.evaluate('window.__goTo("2-7",false)')
                pg.wait_for_timeout(200)
                shot(pg, 'c-nendo-1280.png', '#p-2-7 .nen')
                pg.evaluate('window.__goTo("3-6",false)')
                pg.wait_for_timeout(200)
                b0 = pg.locator('#p-3-6 .ind').nth(1).locator('dl.kv .dm').first
                b0.hover()
                pg.wait_for_timeout(100)
                shot(pg, 'd-chigai-1280.png', '#p-3-6 > h4:nth-of-type(3)', '#p-3-6 > h4:nth-of-type(4)')
                shot(pg, 'e-kubun-a-b-1280.png', '#h-diff', '#tblDiffB')
                shot(pg, 'e-kubun-c-1280.png', '#h-dc', '#tblDiffC', maxh=3000)
            if w == 900:
                shot(pg, 'a-iriguchi-nenpyo-900.png', '.portal-page', '#nenpyo')
                pg.evaluate('window.__goTo("2-7",false)')
                pg.wait_for_timeout(200)
                shot(pg, 'c-nendo-900.png', '#p-2-7 .nen', maxh=2000)
            if w == 390:
                if shots:
                    full = os.path.join(sd, 'f-sumaho-zentai-390.png')
                    pg.screenshot(path=full, full_page=True)
                    try:   # 上から下までの画像を、高さ 4000px ごとに分けた画像も書く（見るため）
                        from PIL import Image
                        im = Image.open(full)
                        for i, y in enumerate(range(0, im.size[1], 4000), 1):
                            im.crop((0, y, im.size[0], min(im.size[1], y + 4000))).save(os.path.join(sd, f'f-sumaho-zentai-390-{i:02d}.png'))
                    except ImportError:
                        pass
                pg.evaluate('window.__goTo("2-7",false)')
                pg.wait_for_timeout(200)
                v = pg.evaluate('''()=>[...document.querySelectorAll('#p-2-7 .nen-t tbody tr:not(.nen-h)')].map(tr=>[...tr.children].filter(td=>getComputedStyle(td).display!=='none').length)''')
                ok(all(x == 1 for x in v), f'390: 年度ごとの検証で出ている年度の数 {v}')
                pg.locator('#p-2-7 .nen-prev').click()
                pg.wait_for_timeout(100)
                cur = pg.evaluate('document.querySelector("#p-2-7 .nen-cury").textContent')
                ok(cur.startswith('令和6年度'), f'390: 前の年度へ送る {cur}')
                shot(pg, 'f-sumaho-nendo-390.png', '#p-2-7 .nen', maxh=6000)
                b = pg.evaluate(BASIC)
                ok(b['overflow'] <= 0 and b['minFont'] >= 14, f'390: 開いたあと {b}')
            ok(not errs, f'{w}: コンソールのエラー {errs[:3]}')
            ok(not reqs, f'{w}: 外への通信 {reqs[:3]}')
            OUT[f'w{w}'] = {'errors': len(errs), 'requests': len(reqs), 'overflow': b['overflow'], 'minFont': b['minFont']}
            ctx.close()
        br.close()


def main():
    shots = '--shots' in sys.argv
    static()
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
