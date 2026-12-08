#!/usr/bin/env python3
"""見比べの画像（PC とスマホを同じ場面で並べたもの）を shots/mihon/ に作る。

使い方：python3 tools/mihon.py
PC は幅 1280px、スマホは幅 390px の画面を撮り、端末の枠なしで横に並べ、上に「PC」「スマホ」と書く。フッターは切る。
Playwright（/usr/bin/google-chrome があればそれ）と Pillow を使う。外へは何も読みに行かない（file:// だけ）。
"""
import io
import os

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'shots', 'mihon')
MAXH = 4200
FONTS = ['/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def grab(pg, bottom_sel):
    """ページの上から、bottom_sel の下端まで（フッターの手前まで）を撮る"""
    calm(pg)
    pg.wait_for_timeout(300)
    y = pg.evaluate('(s)=>{const e=document.querySelector(s);return e?e.getBoundingClientRect().bottom+scrollY:document.documentElement.scrollHeight}', bottom_sel)
    w = pg.viewport_size['width']
    h = int(min(MAXH, y + 16))
    return Image.open(io.BytesIO(pg.screenshot(full_page=True, clip={'x': 0, 'y': 0, 'width': w, 'height': h})))


def calm(pg):
    """撮るときだけ、上に固定したタブの行を固定しない（ページ全体の画像の途中に重なるため）。フォーカスの印も外す"""
    pg.add_style_tag(content='.ttabs{position:static!important}')
    pg.evaluate('document.activeElement&&document.activeElement.blur&&document.activeElement.blur()')


def compose(name, pc, sp, out=None, title=''):
    gap, top, pad = 48, 56 + (44 if title else 0), 24
    W = pad + pc.width + gap + sp.width + pad
    H = top + max(pc.height, sp.height) + pad
    im = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    f = font(28)
    y0 = 12
    if title:
        d.text((pad, y0), title, fill=(26, 32, 44), font=f)
        y0 += 44
    d.text((pad, y0), 'PC（幅1280px）', fill=(26, 32, 44), font=font(24))
    d.text((pad + pc.width + gap, y0), 'スマホ（幅390px）', fill=(26, 32, 44), font=font(24))
    im.paste(pc, (pad, top))
    im.paste(sp, (pad + pc.width + gap, top))
    d.rectangle([pad - 1, top - 1, pad + pc.width, top + pc.height], outline=(200, 208, 220))
    d.rectangle([pad + pc.width + gap - 1, top - 1, pad + pc.width + gap + sp.width, top + sp.height], outline=(200, 208, 220))
    im.save(os.path.join(out or OUT, name))
    return im.size


def main():
    os.makedirs(OUT, exist_ok=True)
    chrome = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
    sizes = {}
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        pc = br.new_page(viewport={'width': 1280, 'height': 900})
        sp = br.new_page(viewport={'width': 390, 'height': 844})
        # 1 初めの画面
        pc.goto(URL)
        sp.goto(URL)
        a = grab(pc, '#zu .zmain')
        b = grab(sp, '#m-chu-b')
        sizes['mihon-1-hajime.png'] = compose('mihon-1-hajime.png', a, b)
        # 2 一覧
        pc.goto(URL + '#torikumi')
        sp.goto(URL + '#m=k&k=3&y=r7')
        a = grab(pc, '#list table.lt:nth-of-type(2)')
        b = grab(sp, '#m-app')
        sizes['mihon-2-ichiran.png'] = compose('mihon-2-ichiran.png', a, b)
        # 3 取り組み 3-6
        pc.goto(URL)
        pc.evaluate('window.__goTo("3-6",false)')
        pc.wait_for_timeout(300)
        pc.click('#st-3-6-nen')
        pc.wait_for_timeout(200)
        calm(pc)
        top = pc.evaluate('document.getElementById("t-3-6").getBoundingClientRect().top+scrollY-120')
        bot = pc.evaluate('document.getElementById("pr-3-6").getBoundingClientRect().bottom+scrollY+8')
        a = Image.open(io.BytesIO(pc.screenshot(full_page=True, clip={'x': 0, 'y': top, 'width': 1280, 'height': min(MAXH, bot - top)})))
        sp.goto(URL + '#m=t&id=3-6&y=r7')
        sp.wait_for_timeout(300)
        sp.click('.m-bx[data-n="0"]')
        sp.click('button[data-dan="jokyo"]')
        b = grab(sp, '#m-app')
        sizes['mihon-3-torikumi.png'] = compose('mihon-3-torikumi.png', a, b)
        # 4 位置づけと年表
        pc.goto(URL + '#ichi')
        sp.goto(URL + '#m=ichi')
        a = grab(pc, '#tp-ichi')
        b = grab(sp, '#m-app')
        sizes['mihon-4-ichi.png'] = compose('mihon-4-ichi.png', a, b)
        # 5〜9 取り組みを開いた所（PC は年度ごとの検証でその年度、スマホは成果指標の箱と文の段を1つずつ開く）
        for i, (k, y, lab) in enumerate((('3-6', 'r7', '3-6 令和7年度'), ('2-7', 'r5', '2-7 令和5年度（測定しない・途中から載った指標）'),
                                          ('1-8', 'r7', '1-8 令和7年度（文の項目が多い）'), ('1-4', 'r3', '1-4 令和3年度（前の年度の列が無い形）'),
                                          ('1-3', 'r5', '1-3 令和5年度（検証結果が大きく動いた）')), 5):
            pc.goto(URL)
            pc.wait_for_timeout(250)
            calm(pc)
            pc.evaluate(f'window.__goTo("{k}",false)')
            pc.click(f'#st-{k}-nen')
            pc.click(f'#p-{k} .nen-yh[data-y="{y}"]')
            pc.wait_for_timeout(200)
            top = pc.evaluate(f'document.getElementById("t-{k}").getBoundingClientRect().top+scrollY-8')
            bot = pc.evaluate(f'document.getElementById("pr-{k}").getBoundingClientRect().bottom+scrollY+8')
            a = Image.open(io.BytesIO(pc.screenshot(full_page=True, clip={'x': 0, 'y': top, 'width': 1280, 'height': min(MAXH, bot - top)})))
            sp.goto(URL + f'#m=t&id={k}&y={y}')
            sp.wait_for_timeout(250)
            sp.click('.m-bx[data-n="0"]')
            sp.click('button[data-dan="jokyo"]')
            b = grab(sp, '#m-app')
            n = f'mihon-{i}-{k}-{y}.png'
            sizes[n] = compose(n, a, b, None, lab)
        # 10〜14 区分のますを選んだ所（PC はまとめの図と右の欄、スマホは区分ごとの数の表）
        for i, (cell, y, zoom, lab) in enumerate(((None, 'r7', False, '区分を選んでいない（令和7年度）'),
                                                  ('SB', 'r7', False, '量S・質B を選んだ（令和7年度）'),
                                                  ('SB', 'r3', False, '量S・質B を選んだまま令和3年度に替えた'),
                                                  ('AA', 'r7', False, '量A・質A を選んだ（令和7年度。件数の少ないます）'),
                                                  ('SB', 'r7', True, '量S・質B を選び、量的検証の点7〜10点を拡大した（スマホは拡大の操作が無いので選んだ所）')), 10):
            pc.goto(URL)
            pc.wait_for_timeout(250)
            if zoom:
                pc.click('#zzoom')
                pc.wait_for_timeout(700)
            if cell:
                pc.click(f'#zsel .zg-b[data-r="{cell[0]}"][data-q="{cell[1]}"]')
            if y != 'r7':
                pc.click(f'#zyears button[data-y="{y}"]')
                pc.wait_for_timeout(900)
            calm(pc)
            pc.wait_for_timeout(200)
            top = pc.evaluate('document.getElementById("zu").getBoundingClientRect().top+scrollY-8')
            bot = pc.evaluate('document.querySelector("#zu .zmain").getBoundingClientRect().bottom+scrollY+8')
            a = Image.open(io.BytesIO(pc.screenshot(full_page=True, clip={'x': 0, 'y': top, 'width': 1280, 'height': min(MAXH, bot - top)})))
            sp.goto('about:blank')
            sp.goto(URL + '#m=home&y=r7')
            sp.wait_for_timeout(250)
            sp.click('#m-grid-b')
            if cell:
                sp.click(f'.m-gc[data-r="{cell[0]}"][data-q="{cell[1]}"]')
            if y != 'r7':
                sp.click(f'.m-yb[data-y="{y}"]')
            calm(sp)
            sp.wait_for_timeout(200)
            top = sp.evaluate('document.querySelector(".m-yseg").getBoundingClientRect().top+scrollY-8')
            bot = sp.evaluate('document.getElementById("m-grid").getBoundingClientRect().bottom+scrollY+8')
            b = Image.open(io.BytesIO(sp.screenshot(full_page=True, clip={'x': 0, 'y': top, 'width': 390, 'height': min(MAXH, bot - top)})))
            n = f'mihon-{i}-kubun-{(cell or "nashi").lower()}-{y}{"-kakudai" if zoom else ""}.png'
            sizes[n] = compose(n, a, b, None, lab)
        br.close()
    for k, v in sizes.items():
        print(os.path.join(OUT, k), v)


if __name__ == '__main__':
    main()
