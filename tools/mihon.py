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


def clip_tip(pg, top_sel, extra=8):
    """top_sel の要素の上から、その要素と吹き出しの下端の大きいほうまでを撮る"""
    top = pg.evaluate('(s)=>document.querySelector(s).getBoundingClientRect().top+scrollY', top_sel) - extra
    bot = pg.evaluate('(s)=>{const a=document.querySelector(s).getBoundingClientRect().bottom,t=document.getElementById("tip"),b=t.hidden?0:t.getBoundingClientRect().bottom;return Math.max(a,b)+scrollY}', top_sel) + extra
    w = pg.viewport_size['width']
    return Image.open(io.BytesIO(pg.screenshot(full_page=True, clip={'x': 0, 'y': max(0, top), 'width': w, 'height': min(MAXH, bot - top)})))


HL = '([k,n,y])=>{const c=document.querySelectorAll(k+" .chart")[n],v=c.querySelector("svg"),l=v.querySelector(\'.hl[data-y="\'+y+\'"]\'),r=v.getBoundingClientRect();return [r.left+(+l.getAttribute("x1"))*r.width/c._hv.W,r.top+r.height/2]}'


def hover_shots(pc, sp, sizes):
    """値に重ねた所（成果指標の図とまとめの図）と、基準値の横の破線の見本"""
    for i, (k, n, y, lab) in enumerate((('1-2', 0, 'r5', '成果指標の図の令和5年度に重ねた（1-2。スマホは触った年度の線と表の行の太字だけ）'),
                                        ('2-7', 0, 'r5', '目標の値が改められた年度に重ねた（2-7。目標の値に注）'),
                                        ('3-6', 0, 'r5', '注のある値に重ねた（3-6。実績と達成率に注）')), 15):
        pc.goto('about:blank')
        pc.goto(URL)
        pc.wait_for_timeout(250)
        calm(pc)
        pc.evaluate(f'window.__goTo("{k}",false)')
        pc.click(f'#st-{k}-shihyo')
        pc.wait_for_timeout(200)
        pc.evaluate(f'document.querySelectorAll("#p-{k} .chart")[{n}].scrollIntoView({{block:"center"}})')
        x, yy = pc.evaluate(HL, [f'#p-{k}', n, y])
        pc.mouse.move(x, yy)
        pc.wait_for_timeout(150)
        a = clip_tip(pc, f'#p-{k} .ind:nth-of-type({n + 1})')
        sp.goto('about:blank')
        sp.goto(URL + f'#m=t&id={k}&y={y}')
        sp.wait_for_timeout(250)
        calm(sp)
        sp.click(f'.m-bx[data-n="{n}"]')
        sp.wait_for_timeout(150)
        sp.evaluate('document.querySelector(".m-chart").scrollIntoView({block:"center"})')
        x, yy = sp.evaluate(HL, ['#m-app', 0, y])
        sp.mouse.click(x, yy)
        sp.wait_for_timeout(150)
        b = clip_tip(sp, '.m-box')
        nm = f'mihon-{i}-atai-{k}-{y}.png'
        sizes[nm] = compose(nm, a, b, None, lab)
    # まとめの図の丸に重ねた所（スマホには図が無いので、スマホは初めの画面）
    for i, (sel, lab) in enumerate((('[data-n="1"]', 'まとめの図の丸に重ねた（1件の丸。スマホには図が無い）'),
                                     ('[data-n="7"]', 'まとめの図の数字の丸に重ねた（同じ位置に7件。スマホには図が無い）')), 18):
        pc.goto('about:blank')
        pc.goto(URL)
        pc.wait_for_timeout(300)
        calm(pc)
        # ページ全体を撮ると幅が変わって図が描き直され、吹き出しが消えるので、画面の中だけを撮る
        pc.evaluate('window.scrollTo(0, document.querySelector("#zu .zmain").getBoundingClientRect().top+scrollY-8)')
        pc.wait_for_timeout(200)
        pc.query_selector(f'#fig .pt{sel} .dot').hover()
        pc.wait_for_timeout(150)
        h = pc.evaluate('Math.min(900, Math.max(document.querySelector("#zu .zmain").getBoundingClientRect().bottom, document.getElementById("tip").getBoundingClientRect().bottom) + 8)')
        a = Image.open(io.BytesIO(pc.screenshot(clip={'x': 0, 'y': 0, 'width': 1280, 'height': h})))
        sp.goto('about:blank')
        sp.goto(URL)
        b = grab(sp, '#m-grid-b')
        nm = f'mihon-{i}-atai-maru{sel[9]}.png'
        sizes[nm] = compose(nm, a, b, None, lab)
    # 基準値の横の破線の見本（本体には入れていない。画像のためにだけ線を足す）
    pc.goto('about:blank')
    pc.goto(URL)
    pc.wait_for_timeout(250)
    calm(pc)
    pc.evaluate('window.__goTo("1-2",false)')
    pc.click('#st-1-2-shihyo')
    pc.wait_for_timeout(200)
    pc.evaluate('''(()=>{document.querySelectorAll("#p-1-2 .chart").forEach((c,n)=>{const s=window.KENSHO.torikumi.find(t=>t.id==="1-2").shihyo[n];if(!s.kijun)return;
      const v=parseFloat(s.kijun.ji.normalize("NFKC").replace(/[^0-9.]/g,"")),svg=c.querySelector("svg"),gs=[...svg.querySelectorAll("line.gr")];
      const val=l=>parseFloat(l.nextElementSibling.textContent.replace(/,/g,"")),a=gs[0],b=gs[gs.length-1],ya=+a.getAttribute("y1"),yb=+b.getAttribute("y1"),va=val(a),vb=val(b);
      const y=ya+(v-va)*(yb-ya)/(vb-va),NS="http://www.w3.org/2000/svg",l=document.createElementNS(NS,"line");
      [["x1",a.getAttribute("x1")],["x2",a.getAttribute("x2")],["y1",y],["y2",y],["stroke","var(--portal-ink)"],["stroke-width","1.5"],["stroke-dasharray","6 4"]].forEach(p=>l.setAttribute(p[0],p[1]));svg.appendChild(l);
      const t=document.createElementNS(NS,"text");t.setAttribute("x",+a.getAttribute("x1")+4);t.setAttribute("y",y-5);t.textContent="基準値 "+s.kijun.ji;svg.appendChild(t);});})()''')
    a = clip_tip(pc, '#sp-1-2-shihyo')
    sp.goto('about:blank')
    sp.goto(URL + '#m=t&id=1-2&y=r7')
    sp.wait_for_timeout(250)
    sp.click('.m-bx[data-n="0"]')
    b = clip_tip(sp, '.m-box')
    nm = 'mihon-20-kijun-hasen-mihon.png'
    sizes[nm] = compose(nm, a, b, None, '見本：基準値を横の破線で引いた形（PC だけ。本体には入れていない）')


def fig_at(pc, k, upto, cell=None):
    """取り組み k を選び、再生して upto の年度（r3〜r7。'end' は終わったあと）で止めた図と右の欄を撮る"""
    pc.goto('about:blank')
    pc.goto(URL)
    pc.wait_for_timeout(250)
    calm(pc)
    if cell:
        pc.evaluate(f'window.__zu.setCell(["{cell[0]}","{cell[1]}"])')
    pc.evaluate(f'window.__zuShow("{k}")')
    if upto:
        pc.evaluate('''(u)=>new Promise(d=>{const z=window.__zu;z.F.spd=0.05;z.onStep=y=>{if(y===u){z.F.spd=1000;z.onStep=null;d();}};z.play();})''', upto)
        pc.evaluate('window.__zu.F.spd=1')
    pc.evaluate('document.activeElement&&document.activeElement.blur&&document.activeElement.blur()')
    pc.evaluate('window.scrollTo(0, document.querySelector("#zu .zmain").getBoundingClientRect().top+scrollY-8)')
    pc.wait_for_timeout(200)
    h = pc.evaluate('Math.min(1400, document.querySelector("#zu .zmain").getBoundingClientRect().bottom + 8)')
    return Image.open(io.BytesIO(pc.screenshot(clip={'x': 0, 'y': 0, 'width': 1280, 'height': h})))


def sp_toriku(sp, k):
    sp.goto('about:blank')
    sp.goto(URL + f'#m=t&id={k}&y=r7')
    sp.wait_for_timeout(250)
    return grab(sp, '.m-res')


def play_shots(pc, sp, sizes):
    """取り組みを選んだときの道すじと再生"""
    for i, (k, upto, cell, lab) in enumerate((
            ('1-3', None, None, '1-3 を選んで止まっている（年度の字と向きの矢じり。スマホには図が無い）'),
            ('1-3', 'r5', None, '1-3 を選んで再生した途中（令和5年度まで進んだ所）'),
            ('1-3', 'end', None, '1-3 を選んで再生が終わった所'),
            ('2-5', 'end', None, '位置がほとんど変わらない取り組み（2-5）を再生したあと'),
            ('1-3', 'r5', 'SB', '量S・質B のますを選んだまま 1-3 を選んで再生した途中（令和5年度）'),
            ('4-7', None, None, '年度の字が込み合いやすい取り組み（4-7）を選んで止まっている')), 21):
        a = fig_at(pc, k, upto, cell)
        b = sp_toriku(sp, k)
        nm = f'mihon-{i}-saisei-{k}-{upto or "tomatte"}{"-" + cell.lower() if cell else ""}.png'
        sizes[nm] = compose(nm, a, b, None, lab)
    # 再生の途中のコマを横に並べた1枚（令和3〜7年度の5コマ。図だけ）
    frames = []
    for y in ('r3', 'r4', 'r5', 'r6', 'r7'):
        im = fig_at(pc, '1-3', y)
        x0 = pc.evaluate('Math.floor(document.getElementById("figbox").getBoundingClientRect().left) - 8')
        x1 = pc.evaluate('Math.ceil(document.getElementById("figbox").getBoundingClientRect().right) + 8')
        frames.append(im.crop((x0, 0, x1, im.height)))
    gap, pad, top = 16, 24, 60
    W = pad * 2 + sum(f.width for f in frames) + gap * 4
    H = top + max(f.height for f in frames) + pad
    out = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((pad, 14), '1-3 を選んで再生したときのコマ（PC。左から令和3・4・5・6・7年度まで進んだ所）', fill=(26, 32, 44), font=font(28))
    x = pad
    for f in frames:
        out.paste(f, (x, top))
        d.rectangle([x - 1, top - 1, x + f.width, top + f.height], outline=(200, 208, 220))
        x += f.width + gap
    nm = 'mihon-27-saisei-koma.png'
    out.save(os.path.join(OUT, nm))
    sizes[nm] = out.size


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
        hover_shots(pc, sp, sizes)
        play_shots(pc, sp, sizes)
        br.close()
    for k, v in sizes.items():
        print(os.path.join(OUT, k), v)


if __name__ == '__main__':
    main()
