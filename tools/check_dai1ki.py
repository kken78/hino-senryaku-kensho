#!/usr/bin/env python3
"""第1期のページ dai1ki.html の検査（DESIGN.md ADR-19）。

使い方：python3 tools/check_dai1ki.py [--no-browser]

行うこと：
  0. 行の数の検算：hino-town-docs の検収の台帳（inputs-dai1ki.lock.json の版。sha256 を確かめる）の表ごとの行の数が、表の行の数と、
     data-dai1ki.js の kazu（画面に出す行と、出さない行の訳ごとの数）の和と同じ。画面に出す行の数を data から数え直して、kazu と同じ。
     合わなければ終了コード 1（hino-town-docs は HINO_TOWN_DOCS1、無ければ HINO_TOWN_DOCS、無ければ同じフォルダの hino-town-docs）
  1. hino-portal の shared/check.py --fonts --hyoki dai1ki.html と shared/check_mobile.mjs dai1ki.html
  2. Python の Playwright で、幅 1280・900・390px で開き、次を確かめる
     - コンソールのエラー 0、外への通信 0、横のはみ出し 0、見えている字の大きさが 14px 以上
     - 図の丸の位置と件数が、data-dai1ki.js の基準の報告書の一覧表の各年度の行と同じ（全年度）
     - 全部の施策を開き、成果指標と年度ごとの検証（全年度）を出しても、上の決まりが守られる。成果指標の表の「注」の数が data と同じ
     - スマホの3段：初めの画面（全年度）、基本目標の全部、施策の全部の全年度（文の段と成果指標の箱を全部開く）、位置づけと年表
     - 見えている字に「→」「▲」「▼」「違い」「値が違う」「合わない」が無い（原典の文の項目と引用を除く）。作る側の言葉が無い
第2期の index.html の検査は tools/check.py（変えていない）。
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTAL = os.environ.get('HINO_PORTAL') or os.path.join(os.path.dirname(ROOT), 'hino-portal')
HTML = os.path.join(ROOT, 'dai1ki.html')
URL = 'file://' + HTML
FAIL = []


def ok(c, m):
    if not c:
        FAIL.append(m)
    return c


def load_data():
    s = open(os.path.join(ROOT, 'data-dai1ki.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].strip().rstrip(';'))


def kensan():
    import csv
    import collections
    import hashlib
    lock = json.load(open(os.path.join(ROOT, 'inputs-dai1ki.lock.json'), encoding='utf-8'))
    td = os.environ.get('HINO_TOWN_DOCS1') or os.environ.get('HINO_TOWN_DOCS') or os.path.join(os.path.dirname(ROOT), 'hino-town-docs')
    rows = {}
    for i in lock['inputs']:
        if not i['repo'].endswith('hino-town-docs') or not i['path'].startswith('data/struct/'):
            continue
        f = os.path.join(td, i['path'])
        if not os.path.exists(f):
            ok(False, f'行の数の検算：{f} が無い')
            continue
        b = open(f, 'rb').read()
        if not ok(hashlib.sha256(b).hexdigest() == i['sha256'], f'行の数の検算：{i["path"]} の sha256 が inputs-dai1ki.lock.json と違う'):
            continue
        if i['path'].endswith('.tsv'):
            rows[i['path']] = list(csv.DictReader(b.decode('utf-8').splitlines(), delimiter='\t', quoting=csv.QUOTE_NONE))
    au = rows.get('data/struct/audit/senryaku1.tsv')
    if au is None:
        ok(False, '行の数の検算：検収の台帳を読めない')
        return
    led = collections.Counter(r['table'] for r in au)
    ok(all(r['checked'] == '✓' for r in au), f'行の数の検算：台帳で ✓ でない行 {sum(1 for r in au if r["checked"] != "✓")}')
    D = load_data()
    base, T = D['base'], D['torikumi']
    recount = {
        'senryaku1-sheet': sum(len(t['page'][y]) for t in T for y in D['years']),
        'senryaku1-bun': sum(len(v) for t in T for y in D['years'] for v in t['bun'][y].values()) + sum(len(t['naiyo']) for t in T),
        'senryaku1-tantou': sum(len(t['tantou']) for t in T),
        'senryaku1-ichiran': sum(len(t['pos']) for t in T),
        'senryaku1-ichiran-comment': sum(len(v) for t in T for v in t['icom'].values()),
        'senryaku1-kpi': sum(len(s['rows']) + (1 if s['kijun'] else 0) + sum(1 for y in s['byrep'] if y != base) for t in T for s in t['shihyo']),
        'senryaku1-minaoshi': sum(len(s['mi']['rows']) + 1 for t in T for s in t['shihyo'] if 'mi' in s),
    }
    out = []
    for t, n in sorted(led.items()):
        k = D['kazu'].get(t)
        if not ok(k is not None, f'行の数の検算：{t} が data の kazu に無い'):
            continue
        tbl = len(rows.get(f'data/struct/{t}.tsv', []))
        ok(tbl == n, f'行の数の検算：{t} の表の行 {tbl} と台帳の行 {n}')
        ok(k['daicho'] == n, f'行の数の検算：{t} の data の台帳の行 {k["daicho"]} と台帳の行 {n}')
        ok(k['page'] + sum(k['dasanai'].values()) == n, f'行の数の検算：{t} の画面に出す行と出さない行の和 {k["page"] + sum(k["dasanai"].values())} と台帳の行 {n}')
        ok(recount[t] == k['page'], f'行の数の検算：{t} の画面に出す行を data から数え直すと {recount[t]}（kazu は {k["page"]}）')
        out.append(f'{t[10:]} 台帳 {n}・画面 {recount[t]}')
    ok(set(led) == set(D['kazu']), f'行の数の検算：台帳の表 {sorted(led)} と data の kazu の表 {sorted(D["kazu"])}')
    print('[0] 行の数の検算：' + '、'.join(out))


def static():
    r = subprocess.run([sys.executable, os.path.join(PORTAL, 'shared', 'check.py'), '--fonts', '--hyoki', HTML], capture_output=True, text=True)
    o = (r.stdout + r.stderr).strip()
    print('[1] hino-portal shared/check.py：' + o)
    ok(r.returncode == 0 and '警告' not in o, 'shared/check.py')
    mod = os.environ.get('PLAYWRIGHT_MODULE') or next((m for m in ('/opt/node-tools/node_modules/playwright/index.mjs',
                                                                   '/opt/npm-tools/node_modules/playwright/index.mjs') if os.path.exists(m)), None)
    if mod:
        r = subprocess.run(['node', os.path.join(PORTAL, 'shared', 'check_mobile.mjs'), HTML], capture_output=True, text=True,
                           env={**os.environ, 'PLAYWRIGHT_MODULE': mod})
        print('[2] hino-portal shared/check_mobile.mjs：' + (r.stdout + r.stderr).strip().split('\n')[-1])
        ok(r.returncode == 0, 'check_mobile.mjs')


BASIC = r'''() => {
 const r={overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth};let mn=99,where='';
 const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while((n=walk.nextNode())){const e=n.parentElement;if(!n.textContent.trim()||!e)continue;
  if(e.closest('svg')&&!e.closest('svg text'))continue;
  const b=e.getBoundingClientRect();if(!b.width||!b.height)continue;const st=getComputedStyle(e);if(st.visibility==='hidden')continue;
  if(e.closest('.vh'))continue;const f=parseFloat(st.fontSize);if(f<mn){mn=f;where=e.outerHTML.slice(0,80);}}
 r.minFont=mn;r.where=where;
 const tx=document.body.innerText.replace(/<q>.*?<\/q>/g,'');r.text=tx;return r;}'''
WORDS = re.compile(r'→|▲|▼|値が違う|合わない|起票|検収|台帳|材料|kihyo')


def visible_text_check(pg, label):
    # 報告書の文の項目（li）と引用（q）を除いた字
    t = pg.evaluate('''()=>{const c=document.body.cloneNode(true);c.querySelectorAll('li,q,script,style,.vh,[hidden],.portal-siblings,.portal-foot,header').forEach(e=>e.remove());return c.innerText;}''')
    m = WORDS.findall(t)
    ok(not m, f'{label}：使わない字 {sorted(set(m))}')


def browser():
    from playwright.sync_api import sync_playwright
    D = load_data()
    NT = len(D['torikumi'])
    out = {}
    with sync_playwright() as p:
        exe = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
        b = p.chromium.launch(executable_path=exe)
        for w in (1280, 900, 390):
            pg = b.new_page(viewport={'width': w, 'height': 900})
            errs, reqs = [], []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('request', lambda r: reqs.append(r.url) if not r.url.startswith(('file:', 'data:')) else None)
            pg.goto(URL)
            pg.wait_for_timeout(600)
            worst = {'overflow': 0, 'minFont': 99}

            def basic(label):
                r = pg.evaluate(BASIC)
                worst['overflow'] = max(worst['overflow'], r['overflow'])
                if r['minFont'] < worst['minFont']:
                    worst['minFont'], worst['where'] = r['minFont'], label + ' ' + r['where']
                visible_text_check(pg, f'{w}px {label}')
            basic('初め')
            if w >= 768:
                # 図の丸
                for y in D['years']:
                    pg.click(f'#zyears button[data-y="{y}"]')
                    pg.wait_for_timeout(800)
                    got = pg.evaluate('()=>[...document.querySelectorAll("#fig g.pt")].map(g=>g.getAttribute("data-ids").split(" ").length).reduce((a,b)=>a+b,0)')
                    ok(got == NT, f'{w}px 図 {y}：丸の件数の和 {got}')
                    pos = pg.evaluate('y=>{const Z=window.__zu;return [...document.querySelectorAll("#fig g.pt")].map(g=>{const c=g.querySelector("circle.dot");return [g.getAttribute("data-ids"),+c.getAttribute("cx"),+c.getAttribute("cy")];}).concat([[Z.sx(0),Z.sy(0)]]);}', y)
                    o = pos.pop()
                    for ids, cx, cy in pos:
                        for i in ids.split(' '):
                            t = next(t for t in D['torikumi'] if t['id'] == i)
                            ex = pg.evaluate('a=>[window.__zu.sx(a[0]),window.__zu.sy(a[1])]', [t['pos'][y]['x'], t['pos'][y]['q']])
                            ok(abs(ex[0] - cx) < .01 and abs(ex[1] - cy) < .01, f'{w}px 図 {y} {i} の位置')
                basic('図の全年度')
                nchu = 0
                for t in D['torikumi']:
                    pg.evaluate(f'window.__goTo("{t["id"]}",false)')
                    pg.wait_for_timeout(60)
                    nchu += pg.evaluate(f'()=>document.querySelectorAll("#p-{t["id"]} table.t .dm").length')
                    pg.click(f'#st-{t["id"]}-nen')
                    for y in D['years']:
                        pg.click(f'#p-{t["id"]} .nen-yh[data-y="{y}"]')
                        pg.wait_for_timeout(30)
                    basic(f'{t["id"]} を開いた所')
                want = sum(1 for t in D['torikumi'] for s in t['shihyo'] for r in s['rows'] for c in r.get('d', {}))
                ok(nchu == want, f'{w}px 成果指標の表の注 {nchu}（data {want}）')
                out[f'chu{w}'] = [nchu, want]
                pg.click('#tab-ichi')
                pg.evaluate("document.querySelectorAll('#tp-ichi details').forEach(d=>d.open=true);document.getElementById('chu').open=true")
                basic('位置づけと年表・注の一覧')
            else:
                hs = [f'#m=home&y={y}' for y in D['years']] + [f'#m=k&k={k}&y={D["base"]}' for k in sorted(D['kihon'])] + ['#m=ichi']
                hs += [f'#m=t&id={t["id"]}&y={y}' for t in D['torikumi'] for y in D['years']]
                for h in hs:
                    pg.goto('about:blank')
                    pg.goto(URL + h)
                    pg.wait_for_timeout(80)
                    if '#m=t' in h:
                        for k in pg.eval_on_selector_all('.m-fold[data-dan]', 'es=>es.map(e=>e.getAttribute("data-dan"))'):
                            pg.click(f'.m-fold[data-dan="{k}"]')
                        for n in pg.eval_on_selector_all('.m-bx', 'es=>es.map(e=>e.getAttribute("data-n"))'):
                            pg.click(f'.m-bx[data-n="{n}"]')
                    basic(h)
                out['sp_screens'] = len(hs)
            ok(not errs, f'{w}px コンソールのエラー {errs[:3]}')
            ok(not reqs, f'{w}px 外への通信 {reqs[:3]}')
            ok(worst['overflow'] <= 0, f'{w}px 横のはみ出し {worst["overflow"]}px')
            ok(worst['minFont'] >= 14, f'{w}px 小さい字 {worst["minFont"]}px（{worst.get("where", "")}）')
            out[f'w{w}'] = {'errors': len(errs), 'requests': len(reqs), 'overflow': worst['overflow'], 'minFont': worst['minFont']}
            pg.close()
        b.close()
    print('[3] 実ブラウザ：' + json.dumps(out, ensure_ascii=False))


def main():
    kensan()
    if FAIL:
        print('行の数の検算で止めた：\n  ' + '\n  '.join(FAIL[:40]))
        return 1
    static()
    if '--no-browser' not in sys.argv:
        browser()
    if FAIL:
        print('問題あり：\n  ' + '\n  '.join(FAIL[:40]))
        return 1
    print('問題なし')
    return 0


if __name__ == '__main__':
    sys.exit(main())
