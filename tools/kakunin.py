#!/usr/bin/env python3
"""形の違う取り組みを data.js から機械で選び、PC（幅1280）とスマホ（幅390）を左右に並べた画像を shots/kakunin/ に作る。

使い方：python3 tools/kakunin.py
選んだ取り組みと理由は shots/kakunin/erabi.tsv に書く。
"""
import io
import json
import os
import re

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

import mihon

ROOT = mihon.ROOT
URL = mihon.URL
OUT = os.path.join(ROOT, 'shots', 'kakunin')
RANK = {'S': 0, 'A': 1, 'B': 2, 'C': 3, 'D': 4}
YS = ['r3', 'r4', 'r5', 'r6', 'r7']


def load():
    s = open(os.path.join(ROOT, 'data.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:s.rindex(';')])


def choose(D):
    T = D['torikumi']
    pick = []   # (id, 年度, PC の切り替え, 理由)

    def add(t, y, sub, why):
        pick.append((t['id'], y, sub, why))

    by = {t['id']: t for t in T}
    for n, why in ((1, '成果指標が1つ'), (2, '成果指標が2つ'), (3, '成果指標が3つ以上')):
        c = [t for t in T if (len(t['shihyo']) == n if n < 3 else len(t['shihyo']) >= 3)]
        add(c[0], 'r7', 'shihyo', why)
    for k in ('2-1', '2-7'):
        add(by[k], 'r5', 'shihyo', '「測定しない」になった成果指標がある')
    add(by['2-7'], 'r5', 'nen', '年度ごとの検証の成果指標の段（途中から載った指標と「測定しない」）')
    add(by['2-4'], 'r7', 'shihyo', '成果指標の名前が報告書で替わった')
    add(by['4-1'], 'r6', 'shihyo', '成果指標の名前が替わり、令和6年度の値が別の報告書と別')
    add(by['4-6'], 'r7', 'shihyo', 'つなぎが決められない成果指標（総合戦略の版にだけある指標を別に出す）')
    t = max(T, key=lambda t: len('、'.join(t['tantou'])))
    add(t, 'r7', 'nen', f'担当部署の字がいちばん長い（{len("、".join(t["tantou"]))}字）')
    t = max(T, key=lambda t: len(t['name']))
    add(t, 'r7', 'nen', f'取り組みの名前がいちばん長い（{len(t["name"])}字）')
    for t in sorted(T, key=lambda t: -t['nchu'])[:2]:
        add(t, 'r4', 'shihyo', f'注がいちばん多い（{t["nchu"]}件）')
    add(by['1-11'], 'r6', 'nen', '一覧表の行に注がある')
    items = lambda t, y: sum(len(v) for v in t['bun'][y].values())
    t, y = max(((t, y) for t in T for y in YS), key=lambda z: items(*z))
    add(t, y, 'nen', f'文の項目がいちばん多い（{y} {items(t, y)}項目）')
    t, y = max(((t, y) for t in T for y in YS), key=lambda z: max((len(x) for v in z[0]['bun'][z[1]].values() for x in v), default=0))
    add(t, y, 'nen', '文の項目の字がいちばん長い')
    em = [(t, y) for t in T for y in YS if any(not t['bun'][y].get(r) for r in ('jokyo', 'kongo', 'seika'))]
    if em:
        add(em[0][0], em[0][1], 'nen', '文の欄が空の年度がある')
    m = [t for t in T if 'r3' in t['matome']]
    add(m[0] if m else T[0], 'r3', 'nen', '令和3年度（KPIの達成度の欄が無い、見出しは「実施していること」）で、④の見出しが1つにまとまっている')
    t = max(T, key=lambda t: max(RANK[t['pos'][a]['kekka']] - RANK[t['pos'][b]['kekka']] for a in YS for b in YS))
    add(t, 'r3', 'nen', '検証結果が年度で大きく動いた（' + '・'.join(t['pos'][y]['kekka'] for y in YS) + '）')
    seen, out = set(), []
    for p in pick:
        if (p[0], p[2]) in seen:
            continue
        seen.add((p[0], p[2]))
        out.append(p)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    D = load()
    picks = choose(D)
    chrome = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
    rows = []
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        pc = br.new_page(viewport={'width': 1280, 'height': 900})
        sp = br.new_page(viewport={'width': 390, 'height': 844})
        for i, (k, y, sub, why) in enumerate(picks, 1):
            pc.goto(URL)
            pc.wait_for_timeout(250)
            mihon.calm(pc)
            pc.evaluate(f'window.__goTo("{k}",false)')
            pc.click(f'#st-{k}-{sub}')
            if sub == 'nen':
                for d in ('jokyo', 'dekinai', 'kongo'):
                    pc.click(f'#p-{k} .nen-fold[data-k="{d}"]')
            pc.wait_for_timeout(200)
            top = pc.evaluate(f'document.getElementById("t-{k}").getBoundingClientRect().top+scrollY-8')
            bot = pc.evaluate(f'document.getElementById("pr-{k}").getBoundingClientRect().bottom+scrollY+8')
            a = Image.open(io.BytesIO(pc.screenshot(full_page=True, clip={'x': 0, 'y': top, 'width': 1280, 'height': min(mihon.MAXH, bot - top)})))
            sp.goto(URL + f'#m=t&id={k}&y={y}')
            sp.wait_for_timeout(250)
            sp.evaluate('(()=>{for(let i=0;i<10;i++){const b=document.querySelector(".m-bx[aria-expanded=false]");if(!b)break;b.click();}})()')
            for d in ('jokyo', 'dek'):
                if sp.query_selector(f'button[data-dan="{d}"]'):
                    sp.click(f'button[data-dan="{d}"]')
            b = mihon.grab(sp, '#m-app')
            name = f'kakunin-{i:02d}-{k}.png'
            mihon.compose(name, a, b, OUT, f'{k}（{why}）')
            rows.append((name, k, y, sub, why))
        br.close()
    with open(os.path.join(OUT, 'erabi.tsv'), 'w', encoding='utf-8') as f:
        f.write('file\tid\tsp_nendo\tpc\triyu\n')
        for r in rows:
            f.write('\t'.join(r) + '\n')
            print('\t'.join(r))


if __name__ == '__main__':
    main()
