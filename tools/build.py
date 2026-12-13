#!/usr/bin/env python3
"""総合戦略の検証のページ（index.html と data.js）と、報告書の値の JSON（kensho.json）を、材料から作る。標準ライブラリだけを使う。

材料（inputs.lock.json に、リポジトリ・commit・パス・sha256 を記録）：
  hino-town-docs    data/struct/senryaku-sheet.tsv・-kpi・-bun・-tantou・-ichiran（施策検証シートと一覧表。DOCS_SCHEMA.md §13.17）
                    data/struct/audit/senryaku.tsv（検収の台帳）、data/struct/issues/hyoka-r6・r7-senryaku-kensho.tsv（原典の誤りの記録）
                    data/sources.tsv（資料の台帳）、data/text/hyoka-r3〜r7-senryaku-kensho.txt（表紙の発行の年月を読む）
  shiga-hino-plans  data/plans/senryaku2.json（取り組み e001〜e040）、data/text_raw/senryaku2/ の3つの版と新旧対照表、
                    data/sources_index.tsv
このリポジトリ：
  data/shihyo-taio.tsv     成果指標の対応の表（下書き。作成者が確認する前）
  data/shihyo-keikaku.tsv  総合戦略の3つの版の成果指標の基準値と目標値（下書き。作成者が確認の前）
  tools/portal/            hino-portal の shared/ の写し（共通の見出し・ナビ・ページの一覧・フッター・shell.css）

材料の置き場所：このリポジトリと同じフォルダの hino-town-docs と shiga-hino-plans。別の場所にあるときは、
環境変数 HINO_TOWN_DOCS・SHIGA_HINO_PLANS か、--town-docs・--plans で指す。

検算（どれかが合わなければ、何も書かずに終了コード 1 で止まる）：
  1. 材料の sha256 が inputs.lock.json と同じ。リポジトリごとに commit が1つ
  2. 5つの表の全部の行が検収の台帳にあり、checked が ✓
  3. 報告書5冊の表紙に、題と発行の年月が1つずつある。総合戦略の3つの版の表紙の年月と、延長のお知らせの行がある
  4. 5冊の200枚のシートが、総合戦略の取り組み e001〜e040 に、基本目標の番号・取り組みの番号・名前で結び付く
  5. 一覧の表の1,000行：①〜⑤の和が合計、点が本文の区分の境目と合う、各年度の行の検証結果がその年度のシートと同じ
  6. 対応の表の66行で、5冊の報告書の指標がすべて1回ずつつながる。版の値と名前が、版の文字のそのページにある
  7. 注のうち、総合戦略の改訂と合うとしたものは、改訂の前後の値が報告書にあり、令和6年3月の改訂は新旧対照表のページが1つに決まる
  8. 令和7年度の報告書の成果指標が65
  9. 書き出す index.html に、埋め残し（{{…}}）が無い

使い方：
  python3 tools/build.py            index.html・data.js・kensho.json を書く
  python3 tools/build.py --check    作り直したものが、いまの index.html・data.js・kensho.json と同じかを確かめる（違えば終了コード 1。書かない）
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_data as B  # noqa: E402

ROOT = B.ROOT
YEARS, YJ = B.YEARS, B.YJ
PORTAL = os.path.join(HERE, 'portal')
TITLE = '総合戦略の検証（第2期 令和3〜7年度）'
REPO_URL = 'https://github.com/kken78/hino-senryaku-kensho'
TENKI = '2026年12月7日'      # データを転記した日（材料の版を上げたら直す）
# ---- 公開のときに直す所（ここだけ）。ライセンス・ソースコード・データのリンクは 2026-12-08 に入れた ----
PAGE_URL = 'https://kken78.github.io/hino-senryaku-kensho/'   # 公開したときのページの URL（canonical・og:url）
NOINDEX = False              # 検索エンジンに載せないとき True（<meta name="robots" content="noindex">）。2026-12-12 に False にした（依頼者の決定。DESIGN.md ADR-1）
FOOT_SOURCE = '<a href="https://github.com/kken78/hino-senryaku-kensho" target="_blank" rel="noopener">kken78/hino-senryaku-kensho{{NT}}</a>（GitHub）'
FOOT_LICENSE = 'コードは MIT License。data.js と kensho.json の構造は CC BY 4.0。転記した文字と数字は日野町の公表資料によるもので、このリポジトリのライセンスの対象外です。data.js と kensho.json は hino-town-docs と shiga-hino-plans のデータの構造（CC BY 4.0）をもとに作成しています。'
FOOT_DATA_LINK = '<a href="https://github.com/kken78/hino-senryaku-kensho/blob/main/data.js" target="_blank" rel="noopener">data.js（このページで使うデータ）{{NT}}</a>、<a href="https://github.com/kken78/hino-senryaku-kensho/blob/main/inputs.lock.json" target="_blank" rel="noopener">inputs.lock.json（使った資料の版の記録）{{NT}}</a>。'


def portal(name):
    return open(os.path.join(PORTAL, name), encoding='utf-8').read().strip()


NT = '<svg class="newtab" viewBox="0 0 16 16" role="img" aria-label="（新しいタブで開きます）"><path d="M9 2h5v5M14 2L7 9M12 10v4H2V4h4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'
NTP = NT.replace('（新しいタブで開きます）', '（PDF、新しいタブで開きます）')


def ext(url, text, pdf=False):
    return f'<a href="{url}" target="_blank" rel="noopener">{text}{NTP if pdf else NT}</a>'


# 第1期と第2期の切り替え（DESIGN.md ADR-19。2026-12-13）。tools/build_page1.py が、KISW_LABEL[1] と第1期のデータの年度が同じことを確かめる。第1期のページは dai1ki.html（tools/build_page1.py）
KISW_LABEL = {1: '第1期（平成27〜令和2年度）', 2: '第2期（令和3〜7年度）'}
KISW_HREF = {1: 'dai1ki.html', 2: 'index.html'}


def kisw(cur):
    return ('<nav class="h-kisw" aria-label="総合戦略の期"><ul class="kisw">' +
            ''.join(f'<li><span aria-current="page">{KISW_LABEL[k]}</span></li>' if k == cur else f'<li><a href="{KISW_HREF[k]}">{KISW_LABEL[k]}</a></li>'
                    for k in (1, 2)) + '</ul></nav>')


KISW2 = kisw(2)


def render(data, meta):
    D = data
    hk = meta['hakko']
    pd = D['plan_docs']
    t = TEMPLATE
    for k, v in (('{{SHELL}}', portal('shell.css')), ('{{ZU_SECTION}}', ZU_SECTION.strip()), ('{{ZU_CSS}}', ZU_CSS.strip()),
                 ('{{ZU_JS}}', ZU_JS.strip()), ('{{NEN_CSS}}', NEN_CSS.strip()), ('{{NEN_JS}}', NEN_JS.strip()), ('{{M_JS}}', M_JS.strip())):
        t = t.replace(k, v)
    t = t.replace('{{HEADER}}', portal('header.html').replace('<a href="https://kken78.github.io/hino-portal/#g-plan">',
                                                              '<a href="https://kken78.github.io/hino-portal/#g-plan" aria-current="page">'))
    sib = portal('siblings-plan.html')
    cur = '<a href="' + PAGE_URL + '">総合戦略の検証</a>'
    if sib.count(cur) != 1:
        raise SystemExit('tools/portal/siblings-plan.html に、このページのリンク（' + cur + '）が1つではありません')
    t = t.replace('{{SIBLINGS}}', sib.replace(cur, '<span aria-current="page">総合戦略の検証</span>'))
    li = []
    for y in reversed(YEARS):
        d = D['docs'][y]
        li.append(f'<li>{ext(d["url"], d["title"], True)}（PDF：{d["mb"]}MB。{d["hakko"]}）</li>')
    for b in ('r6', 'r4', 'r3', 'taisho'):
        p = pd[b]
        li.append(f'<li>{ext(p["url"], "日野町くらし安心ひとづくり総合戦略（第2期） " + p["label"], True)}（PDF：{p["mb"]}{p["unit"]}）</li>')
    li.append(f'<li>{ext(D["encho"]["url"], "町のお知らせ「『第2期日野町くらし安心ひとづくり総合戦略』の計画期間を延長します」")}（2026年1月27日公開）</li>')
    t = t.replace('{{SRCLI}}', '\n'.join(li))
    ich = meta['ich_diff']
    ich_txt = '、'.join(f'{k} の{YJ[y]}' for (k, y) in sorted(ich, key=lambda x: (B.keyf(x[0]), x[1])))
    ev = events(D, meta)
    t = t.replace('{{FOOT_SOURCE}}', FOOT_SOURCE).replace('{{FOOT_LICENSE}}', FOOT_LICENSE).replace('{{FOOT_DATA_LINK}}', FOOT_DATA_LINK)
    t = t.replace('{{HEADMETA}}', head_meta())
    rep = {'KISW': KISW2, 'R7URL': D['docs']['r7']['url'], 'PAGEURL': D['page_url'], 'NTP': NTP, 'NT': NT, 'TITLE': TITLE,
           'ICHN': str(len(ich)), 'ICHTXT': ich_txt, 'TENKI': TENKI, 'REPO': REPO_URL,
           'R7HAKKO': hk['r7']['ji'], 'NENPYO': nenpyo_html(ev), 'NENPYO_TBL': nenpyo_table(ev),
           'HONPEN6': ext(pd['r6']['url'] + '#page=8', '総合戦略（令和6年3月改訂版）6ページ', True),
           'HONPEN10': ext(pd['r6']['url'] + '#page=12', '同 10ページ', True),
           'HAJIME': ext(D['docs']['r7']['url'] + '#page=3', '報告書（令和7年度）1ページ', True),
           'SOGO6': ext('https://www.town.shiga-hino.lg.jp/cmsfiles/contents/0000001/1791/06.pdf#page=2', '第6次日野町総合計画 第4部 計画の推進（PDF の2ページ）', True),
           'COUNTNOTE': '各年度の報告書の施策検証シートの検証結果を数えても、同じ数です。' if D['count_same'] else '各年度の報告書の施策検証シートの検証結果を数えると、違う数になる年度があります。'}
    for k, v in rep.items():
        t = t.replace('{{' + k + '}}', v)
    left = re.findall(r'\{\{\w+\}\}', t)
    if left:
        raise B.BuildError(f'index.html に埋め残しがある：{left}')
    return t


ICON = '<link rel="icon" href="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNiAyNiI+PHJlY3Qgd2lkdGg9IjI2IiBoZWlnaHQ9IjI2IiByeD0iNiIgZmlsbD0iI0VGRjNGOSIvPjxyZWN0IHg9IjMiIHk9IjE1IiB3aWR0aD0iMjAiIGhlaWdodD0iMy40IiByeD0iMS43IiBmaWxsPSIjMUU0RTlDIi8+PHJlY3QgeD0iNS41IiB5PSI5LjUiIHdpZHRoPSIxNSIgaGVpZ2h0PSIzLjQiIHJ4PSIxLjciIGZpbGw9IiMzQjZGQkYiLz48cmVjdCB4PSI5IiB5PSI0IiB3aWR0aD0iOCIgaGVpZ2h0PSIzLjQiIHJ4PSIxLjciIGZpbGw9IiNDMzNEMkUiLz48L3N2Zz4=">'


def head_meta():
    """ページの頭の meta（手本の hino-shisan と同じ形。ファビコンはポータルと同じ図を data: で持つので、ファイルは要らない）"""
    desc = '日野町くらし安心ひとづくり総合戦略（第2期）の取り組み40について、令和3〜7年度の施策検証結果報告書の点・検証結果・成果指標・内部検証の文を並べる（非公式）。'
    h = [f'<link rel="canonical" href="{PAGE_URL}">', ICON, '<meta property="og:type" content="website">',
         '<meta property="og:site_name" content="日野町データポータル（非公式）">',
         f'<meta property="og:title" content="{TITLE}｜日野町データポータル">',
         '<meta property="og:description" content="日野町の総合戦略（第2期）の毎年の施策検証の結果（令和3〜7年度）を、取り組みごとに並べる。公開資料から作成した個人の試作。">',
         f'<meta property="og:url" content="{PAGE_URL}">']
    if NOINDEX:
        h.insert(0, '<meta name="robots" content="noindex">')
    return '\n'.join(h)


def zen(n):
    return str(n)


def events(D, meta):
    """年表の出来事（前後の順。因果は書かない）"""
    pd, hk = D['plan_docs'], meta['hakko']
    ev = [
        dict(nen=3, tsuki=3, lane='plan', text='総合戦略（第2期）を策定。計画期間は令和3年度から令和7年度',
             src=ext(pd['r3']['url'], '令和3年3月策定の版 表紙', True)),
        dict(nen=4, tsuki=12, lane='plan', text='総合戦略を改訂（令和4年12月改訂版）',
             src=ext(pd['r4']['url'], '令和4年12月改訂版 表紙', True)),
        dict(nen=6, tsuki=3, lane='plan', text='総合戦略を改訂（令和6年3月改訂版）',
             src=ext(pd['r6']['url'], '令和6年3月改訂版 表紙', True) + '、' + ext(pd['taisho']['url'], '新旧対照表', True)),
        dict(nen=8, tsuki=1, lane='plan', text='計画期間を「令和3(2021)年度から令和8(2026)年度」に読み替えるお知らせ（戦略の改定は行わない）',
             src=ext(D['encho']['url'], '町のお知らせ（2026年1月27日公開）')),
    ]
    for y in YEARS:
        d = D['docs'][y]
        ev.append(dict(nen=hk[y]['nen'], tsuki=hk[y]['tsuki'], lane='rep', text=f'施策検証結果報告書（{YJ[y]}）',
                       src=ext(d['url'], f'報告書（{YJ[y]}）表紙', True)))
    ev.sort(key=lambda e: (e['nen'], e['tsuki']))
    for i, e in enumerate(ev, 1):
        e['no'] = i
        e['ym'] = (2018 + e['nen'], e['tsuki'])
        e['ji'] = f'令和{e["nen"]}年{e["tsuki"]}月'
    return ev


# 年表の横軸：令和3年3月（策定）から令和9年3月（令和8年度の終わり）まで
T0 = (3, 3)
TN = 73


def np_pos(ym, start, n):
    """年表の横の位置（％）。ym・start は（西暦, 月）、n は横軸の月の数。第1期と第2期で共通"""
    m = (ym[0] - start[0]) * 12 + (ym[1] - start[1])
    return (m + 0.5) / n * 100


def np_zu(ev, start, n, nendo, bands, aria, key):
    """年表の図（第1期と第2期で共通）。nendo は [(年度の字の頭, その年度の4月の（西暦, 月）)]、bands は [(始まり, 終わりか None, class)]。
    出来事は ev の ym（（西暦, 月））の位置に、段（plan・rep）ごとに番号の印で置く"""
    w = 12 / n * 100
    half = 0.5 / n * 100
    h = [f'<div class="nenpyo" role="img" aria-label="{aria}">', '<div class="np-in">', '<div class="np-axis" aria-hidden="true">']
    for lab, ym in nendo:
        a = np_pos(ym, start, n) - half
        h.append(f'<span class="np-yr" style="left:{a:.3f}%;width:{w:.3f}%">{lab}<span class="np-br"></span>年度</span>')
    h.append('</div>')
    for lane, lab in (('plan', '総合戦略'), ('rep', '報告書')):
        h.append(f'<div class="np-lane np-{lane}" aria-hidden="true"><span class="np-lab">{lab}</span>')
        if lane == 'plan':
            for a_ym, b_ym, cls in bands:
                a = np_pos(a_ym, start, n) - half
                b = 100 if b_ym is None else np_pos(b_ym, start, n) - half
                h.append(f'<span class="{cls}" style="left:{a:.3f}%;width:{b - a:.3f}%"></span>')
        for e in ev:
            if e['lane'] == lane:
                h.append(f'<span class="np-pt" style="left:{np_pos(e["ym"], start, n):.3f}%">{e["no"]}</span>')
        h.append('</div>')
    h.append('<div class="np-ticks" aria-hidden="true">')
    for _, ym in nendo:
        h.append(f'<span class="np-tick" style="left:{np_pos(ym, start, n) - half:.3f}%"></span>')
    h.append('</div></div></div>')
    h.append(f'<p class="np-key sub" aria-hidden="true">{key}</p>')
    return '\n'.join(h)


def nenpyo_html(ev):
    return np_zu(ev, (2018 + T0[0], T0[1]), TN, [(f'令和{nen}', (2018 + nen, 4)) for nen in range(3, 9)],
                 [((2021, 4), (2026, 4), 'np-band'), ((2026, 4), None, 'np-band np-ext')],
                 '令和3年度から令和8年度までの、総合戦略の策定・改訂・延長と、報告書の発行の時期。出来事は下の表',
                 '<span class="np-k1"></span>計画期間（令和3〜7年度）<span class="np-k2"></span>延長した令和8年度　丸と四角の数字は下の表の番号')


def nenpyo_table(ev):
    """年表の出来事の表（第1期と第2期で共通）。時期の字は ev の ji"""
    h = ['<table class="t st nptbl" aria-label="年表の出来事"><thead><tr><th scope="col" class="nw">番号</th><th scope="col">時期</th><th scope="col">出来事</th><th scope="col">出典</th></tr></thead><tbody>']
    for e in ev:
        h.append(f'<tr><td class="n" data-label="番号">{e["no"]}</td><th scope="row" class="nw">{e["ji"]}</th>'
                 f'<td data-label="出来事" class="wide">{e["text"]}</td><td data-label="出典" class="wide">{e["src"]}</td></tr>')
    h.append('</tbody></table>')
    return '\n'.join(h)


def main(argv=None):
    ap = argparse.ArgumentParser(description='総合戦略の検証のページを作る')
    ap.add_argument('--town-docs', default=os.environ.get('HINO_TOWN_DOCS') or os.path.join(os.path.dirname(ROOT), 'hino-town-docs'))
    ap.add_argument('--plans', default=os.environ.get('SHIGA_HINO_PLANS') or os.path.join(os.path.dirname(ROOT), 'shiga-hino-plans'))
    # 第1期（DESIGN.md ADR-19。inputs-dai1ki.lock.json。第2期と別の版なので、別のフォルダを指せる）
    ap.add_argument('--town-docs1', default=os.environ.get('HINO_TOWN_DOCS1'))
    ap.add_argument('--plans1', default=os.environ.get('SHIGA_HINO_PLANS1'))
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args(argv)
    try:
        inp = B.Inputs({'hino-town-docs': a.town_docs, 'shiga-hino-plans': a.plans})
        data, meta = B.build(inp)
        html = render(data, meta)
        import build_page1
        out1, meta1 = build_page1.build_all(a.town_docs1 or a.town_docs, a.plans1 or a.plans)
    except B.BuildError as e:
        print('止めた：' + str(e), file=sys.stderr)
        return 1
    js = '/* tools/build.py が作る。手で直さない */\nwindow.KENSHO=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    kj = json.dumps(meta['kensho'], ensure_ascii=False, indent=1) + '\n'
    out = {'index.html': html, 'data.js': js, 'kensho.json': kj}
    out.update(out1)
    meta['log'] += ['第1期：' + l for l in meta1['log']]
    if a.check:
        bad = [f for f, s in out.items() if not os.path.exists(os.path.join(ROOT, f)) or open(os.path.join(ROOT, f), encoding='utf-8').read() != s]
        if bad:
            print('作り直したものと違う：' + '、'.join(bad), file=sys.stderr)
            return 1
        print('、'.join(out) + ' は、材料から作り直したものと同じ')
        return 0
    for f, s in out.items():
        with open(os.path.join(ROOT, f), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(s)
    for l in meta['log']:
        print(l)
    import collections
    c = collections.Counter(x['kind'] for x in data['diffs'])
    print(f"注のもとになる値の別：{len(data['diffs'])}（改訂の前後の値 {c['a']}、報告書に理由 {c['b']}、そのほか {c['c']}）。一覧表の行 {len(data['iall'])}")
    print('書いた：' + '、'.join(f'{f}（{len(v.encode())} バイト）' for f, v in out.items()))
    return 0


TEMPLATE = r'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#1E4E9C">
<title>{{TITLE}}｜日野町データポータル（非公式）</title>
<meta name="description" content="日野町くらし安心ひとづくり総合戦略（第2期）の取り組み40について、令和3〜7年度の施策検証結果報告書の点・検証結果・成果指標・内部検証の文を、令和7年度の報告書に立って並べる（非公式）。">
{{HEADMETA}}
<!-- portal-shared:css start -->
<style>
{{SHELL}}
</style>
<!-- portal-shared:css end -->
<style>
body{margin:0;background:var(--portal-bg);color:var(--portal-ink);font-family:var(--portal-font);font-size:var(--portal-fs);line-height:1.7;letter-spacing:.02em}
*{box-sizing:border-box}
a{color:var(--portal-ai);text-decoration:underline}
:focus-visible{outline:2px solid #000;box-shadow:0 0 0 4px #FFD43D;outline-offset:1px}
main{padding:0 0 var(--portal-sp3)}
/* 第1期と第2期の切り替え（ページの頭。別のページへ移る） */
.kisw{display:flex;flex-wrap:wrap;gap:var(--portal-sp1);margin:var(--portal-sp1) 0;padding:0;list-style:none}
.kisw a,.kisw span{display:inline-flex;align-items:center;min-height:44px;padding:4px var(--portal-sp2);border:1px solid var(--portal-ai);border-radius:4px;font-weight:700;text-decoration:none}
.kisw a{background:var(--portal-card);color:var(--portal-ai)}
.kisw span[aria-current]{background:var(--portal-ai);color:var(--portal-card)}
/* 幅768px未満では、ページの頭には出さず、初めの画面の検証結果の数の下に出す（最初の1画面に最初の数字を入れるため。ADR-9） */
@media (max-width:767px){.portal-page .h-kisw{display:none}}
.m-kisw .kisw{margin:var(--portal-sp2) 0 0}
.sec{background:var(--portal-card);border:1px solid var(--portal-line);border-radius:8px;padding:var(--portal-sp3);margin:0 0 var(--portal-sp3)}
.sec>h2{font-size:var(--portal-fs-h3);line-height:1.4;margin:0 0 var(--portal-sp2)}
h3{font-size:var(--portal-fs-h1);line-height:1.4;margin:var(--portal-sp3) 0 var(--portal-sp1)}
h4{font-size:var(--portal-fs);line-height:1.4;margin:var(--portal-sp3) 0 var(--portal-sp1);padding-bottom:4px;border-bottom:1px solid var(--portal-line)}
h5{font-size:var(--portal-fs);line-height:1.4;margin:var(--portal-sp2) 0 4px}
p{margin:0 0 var(--portal-sp1)}
.sub{font-size:var(--portal-fs-sub);color:var(--portal-muted)}
.num{white-space:nowrap}
.newtab{display:inline-block;width:14px;height:14px;margin-left:2px;vertical-align:-1px}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
caption.vh{position:absolute!important;width:1px!important;height:1px!important;padding:0!important;overflow:hidden}
dl.kv{display:grid;grid-template-columns:auto 1fr;gap:4px var(--portal-sp2);margin:0 0 var(--portal-sp1)}
dl.kv dt{color:var(--portal-muted);margin:0}
dl.kv dd{margin:0;min-width:0;overflow-wrap:anywhere}
dl.kv dd .sub{display:block}
/* 注の印 */
.dm{display:inline-block;font-size:var(--portal-fs-sub);line-height:1.5;font-weight:700;color:var(--portal-ink);background:var(--portal-card);border:1px solid var(--portal-ink);border-radius:3px;padding:1px 5px;margin:0 0 0 4px;cursor:pointer;vertical-align:1px;letter-spacing:0;min-height:24px}
.dm:hover{background:var(--portal-bg)}
#tip{position:absolute;z-index:20;max-width:360px;background:var(--portal-card);color:var(--portal-ink);border:2px solid var(--portal-ink);border-radius:4px;padding:6px 10px;font-size:var(--portal-fs-sub);line-height:1.6;box-shadow:0 2px 8px rgba(0,0,0,.18);overflow-wrap:anywhere}
#tip[hidden]{display:none}
#tip.tipl{white-space:pre-line;pointer-events:none}
/* 表 */
table.t{border-collapse:collapse;width:100%;margin:0 0 var(--portal-sp1)}
.t caption{text-align:left;font-weight:700;padding:0 0 4px}
.t th,.t td{border-bottom:1px solid var(--portal-line);padding:6px var(--portal-sp1);text-align:left;vertical-align:top}
.t thead th{border-bottom:2px solid var(--portal-ink);font-weight:700}
.t td.n,.t th.n{text-align:right;white-space:nowrap}
.t .kname{font-weight:400;color:var(--portal-muted)}
.t .vals{white-space:normal}
.t .vals span{display:block}
.t .vals b{font-weight:400;white-space:nowrap;color:var(--portal-muted)}
table.dt{table-layout:fixed}
.dt td.nw{white-space:nowrap}
@media (max-width:767px){
 .sec{padding:var(--portal-sp2)}
 table.st,table.st tbody,table.st tr,table.st caption{display:block;width:100%}
 table.st thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
 table.st tr{border-bottom:1px solid var(--portal-line);padding:var(--portal-sp1) 0}
 table.st th,table.st td{border:0;padding:0}
 table.st tbody th{display:block;font-weight:700}
 table.st td{display:inline-block;margin:0 var(--portal-sp2) 0 0;text-align:left}
 table.st td.n{text-align:left}
 table.st td[data-label]::before{content:attr(data-label) "　";color:var(--portal-muted);font-weight:400}
 table.st td.wide{display:block;margin:0}
 table.st td.nou{display:none}
 table.dt{table-layout:auto}
}
/* 絞り込み */
.filters{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--portal-sp2) var(--portal-sp3);margin:0 0 var(--portal-sp2)}
.filters .full{grid-column:1/-1}
.flabel{display:block;font-weight:700;margin:0 0 4px}
.seg{display:flex;flex-wrap:wrap;gap:var(--portal-sp1)}
button,select,input{font-family:inherit;font-size:var(--portal-fs);letter-spacing:inherit}
.seg button,.more{background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);border-radius:4px;padding:4px var(--portal-sp2);min-height:40px;cursor:pointer}
.seg button[aria-pressed="true"]{background:var(--portal-ai);color:var(--portal-card);font-weight:700}
select,input[type="search"]{width:100%;min-height:40px;border:1px solid var(--portal-muted);border-radius:4px;padding:4px var(--portal-sp1);background:var(--portal-card);color:var(--portal-ink)}
.chk{display:flex;gap:var(--portal-sp1);align-items:flex-start;cursor:pointer}
.chk input{width:20px;height:20px;margin:4px 0 0;flex:none}
.kname-sel{margin:4px 0 0}
.kname-sel:empty{margin:0}
.count{font-weight:700;margin:var(--portal-sp2) 0 0}
#filters .count{margin:0}
.lsort{max-width:360px;margin:0 0 var(--portal-sp2)}
.fstat{display:flex;flex-wrap:wrap;gap:4px var(--portal-sp2);align-items:center;margin:0 0 var(--portal-sp2);padding:var(--portal-sp1) var(--portal-sp2);background:var(--portal-bg);border-left:4px solid var(--portal-ai)}
.fstat[hidden]{display:none}
.fstat-t{font-weight:700}
.fstat .more{margin:0}
@media (max-width:767px){.fstat{display:none}}
/* 一覧 */
.row{border-top:1px solid var(--portal-line);padding:var(--portal-sp2) 0}
.row-main{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--portal-sp1) var(--portal-sp3);align-items:start}
@media (min-width:960px){.row-main{grid-template-columns:minmax(0,1fr) auto}}
.tbtn{display:block;width:100%;text-align:left;background:none;border:0;padding:0 0 0 22px;margin:0;color:var(--portal-ai);font-size:var(--portal-fs-h1);font-weight:700;line-height:1.4;cursor:pointer;text-decoration:underline;position:relative}
.tbtn::before{content:"";position:absolute;left:2px;top:.45em;width:8px;height:8px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg)}
.tbtn[aria-expanded="true"]::before{transform:rotate(45deg);top:.3em}
.tantou{margin:4px 0 0 22px;font-size:var(--portal-fs-sub);color:var(--portal-muted)}
.tags{margin:4px 0 0 22px}
.tag{display:inline-block;border:1px solid var(--portal-ink);border-radius:3px;padding:0 6px;font-size:var(--portal-fs-sub);line-height:1.6;margin:0 var(--portal-sp1) 4px 0;white-space:nowrap}
/* 5年の点と検証結果（幅768px以上は表、767px以下は線） */
.y5w{margin-left:22px}
@media (min-width:960px){.y5w{margin-left:0}}
table.y5{border-collapse:collapse;table-layout:fixed;width:476px}
.y5 col.y5h{width:106px}
.y5 col.y5c{width:74px}
.y5 th,.y5 td{font-size:var(--portal-fs-sub);padding:0;text-align:center;font-weight:400;border-bottom:1px solid var(--portal-line);letter-spacing:0}
.y5 thead th{color:var(--portal-muted);white-space:nowrap;padding:0 0 2px}
.y5 tbody th{text-align:left;color:var(--portal-muted);white-space:nowrap;padding:0 4px 0 0}
.y5 td.k{font-size:var(--portal-fs);font-weight:700;padding:2px 0;white-space:nowrap}
.y5 td.k .dm{font-weight:700}
.y5 svg,.sp svg{display:block}
.y5 svg text,.sp svg text{font-family:var(--portal-font);font-size:14px}
.y5m .nl{margin:var(--portal-sp1) 0 0;font-size:var(--portal-fs-sub);color:var(--portal-muted)}
.y5m .nk{margin:var(--portal-sp1) 0 0}
@media (min-width:768px){.y5m{display:none}}
@media (max-width:767px){table.y5{display:none}.y5w,.tantou,.tags{margin-left:0}}
.panel{margin:var(--portal-sp2) 0 0;padding:var(--portal-sp1) var(--portal-sp2) var(--portal-sp2);border-left:4px solid var(--portal-ai);background:var(--portal-bg)}
.panel h4:first-child{margin-top:var(--portal-sp1)}
.ind{margin:0 0 var(--portal-sp3)}
.chart{max-width:560px;margin:var(--portal-sp1) 0}
.chart svg{display:block}
.chart text{font-size:var(--portal-fs-sub);fill:var(--portal-ink);font-family:var(--portal-font)}
.chart .ax{stroke:var(--portal-muted);stroke-width:1}
.chart .gr{stroke:var(--portal-line);stroke-width:1}
.chart .s1{stroke:var(--portal-cat1);fill:none;stroke-width:2}
.chart .s2{stroke:var(--portal-cat2);fill:none;stroke-width:2}
.chart .m1{stroke:var(--portal-cat1);fill:var(--portal-card);stroke-width:2}
.chart .m2{fill:var(--portal-cat2)}
.chart .hl{stroke:var(--portal-ink);stroke-width:1;stroke-dasharray:2 3;visibility:hidden}
.chart .hl.on{visibility:visible}
.chart .m1.on{stroke-width:3.5}
.chart .m2.on{stroke:var(--portal-ink);stroke-width:2}
.chart svg:focus{outline:none}
.chart svg:focus-visible{outline:3px solid var(--portal-ink);outline-offset:2px}
.ranh{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 var(--portal-sp2);margin:var(--portal-sp2) 0 4px}
.ranh h5{margin:0}
.cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:var(--portal-sp1) var(--portal-sp3)}
.colh{font-weight:700;margin:0 0 4px;border-bottom:1px solid var(--portal-line)}
.cols ul{margin:0;padding-left:1.2em}
.cols li{margin:0 0 var(--portal-sp1);overflow-wrap:anywhere}
.more{margin:0 0 var(--portal-sp1);min-height:36px}
.gotorow{font-weight:700}
@media (max-width:767px){
 .filters{grid-template-columns:1fr}
 .cols{grid-template-columns:1fr}
 dl.kv{grid-template-columns:1fr;gap:0}
 dl.kv dd{margin:0 0 4px}
 .panel{padding:var(--portal-sp1)}
}
{{ZU_CSS}}
{{NEN_CSS}}
</style>
</head>
<body>
<!-- portal-shared:header start -->
{{HEADER}}
<!-- portal-shared:header end -->
<div class="portal-page"><div class="portal-wrap">
<p class="portal-area">計画と予算</p>
<h1 class="portal-title">{{TITLE}}</h1>
<p class="portal-lead">総合戦略（第2期）の取り組み40の、令和3〜7年度の施策検証の結果です。</p>
{{KISW}}
<p class="portal-asof">資料の時点：施策検証結果報告書（令和7年度）、{{R7HAKKO}}。{{TENKI}}時点の資料から作成</p>
<!-- portal-shared:siblings start -->
{{SIBLINGS}}
<!-- portal-shared:siblings end -->
</div></div>
<div class="portal-wrap">
<div class="m-app" id="m-app"></div>
<main>
<nav class="ttabs" role="tablist" aria-label="このページの内容">
<button type="button" class="ttab" role="tab" id="tab-matome" aria-controls="tp-matome" aria-selected="true" tabindex="0" data-tab="matome">まとめ</button>
<button type="button" class="ttab" role="tab" id="tab-torikumi" aria-controls="tp-torikumi" aria-selected="false" tabindex="-1" data-tab="torikumi">取り組み</button>
<button type="button" class="ttab" role="tab" id="tab-ichi" aria-controls="tp-ichi" aria-selected="false" tabindex="-1" data-tab="ichi">位置づけと年表</button>
</nav>

<section class="tpanel" role="tabpanel" id="tp-matome" aria-labelledby="tab-matome">
<p class="ichi-mini">総合戦略は、総合計画の取り組みのなかから人口減少、超高齢社会対策に特化した施策を取り出した計画で、毎年、外部委員が検証しています。値は令和7年度の報告書のものです。<button type="button" class="tlink navlink" data-gotab="ichi">位置づけと年表を見る</button></p>
<section class="sec" aria-labelledby="h-kazu">
<h2 id="h-kazu">検証結果の数</h2>
<div id="tblA"></div>
<div id="tblB"></div>
<p class="sub">数は、令和7年度の報告書の<q>４．施策検証結果一覧</q>の表の、各年度の行の検証結果を数えたものです（報告書の一覧表では、取り組みを<q>施策</q>と書いています）。{{COUNTNOTE}}区分の説明は、<a href="{{R7URL}}#page=8" target="_blank" rel="noopener">報告書（令和7年度）8ページ{{NTP}}</a>。</p>
</section>
{{ZU_SECTION}}
</section>

<section class="tpanel" role="tabpanel" id="tp-torikumi" aria-labelledby="tab-torikumi" hidden>
<div class="fslot" data-slot="torikumi">
<div class="sec" id="filters" role="search" aria-label="取り組みの絞り込み">
<div class="filters">
<div class="full" role="group" aria-labelledby="fl-kihon">
<span class="flabel" id="fl-kihon">基本目標</span>
<div class="seg" id="f-kihon"></div>
<p class="kname-sel" id="f-kihon-name" aria-live="polite"></p>
</div>
<div><label class="flabel" for="f-tantou">担当部署</label><select id="f-tantou" aria-describedby="f-tantou-n"></select><p class="sub fnote" id="f-tantou-n">担当部署は令和7年度の報告書の字です。並びは、町のホームページ「窓口案内・各課連絡先」の順です。</p></div>
<div><label class="flabel" for="f-q">検索</label><input type="search" id="f-q" placeholder="取り組みの番号か名前、成果指標の名前で検索"></div>
<label class="chk"><input type="checkbox" id="f-chg"><span>令和3〜7年度の間に検証結果が変わった取り組みだけ</span></label>
<label class="chk"><input type="checkbox" id="f-dif"><span>注のある取り組みだけ</span></label>
</div>
<p class="count" id="count" role="status"></p>
</div>
</div>
<section class="sec" aria-labelledby="h-list">
<h2 id="h-list">取り組みの一覧</h2>
<div class="fstat" data-fstat hidden><span class="fstat-t"></span><button type="button" class="more fclr">絞り込みを解除</button></div>
<p class="sub">検証結果は、令和7年度の報告書の<q>４．施策検証結果一覧</q>の表の、各年度の行の字です。下の小さい字は、量的検証と質的検証の区分です。取り組みの名前を押すと、成果指標と年度ごとの検証が開きます。「注」は、ほかの報告書に別の字が書かれている行です。</p>
<div id="list"></div>
</section>
</section>


<section class="tpanel" role="tabpanel" id="tp-ichi" aria-labelledby="tab-ichi" hidden>
<section class="sec" id="ichi" aria-labelledby="h-ichi">
<h2 id="h-ichi">このページの位置づけ</h2>
<div class="ichi">
<div class="ichi-zu" role="img" aria-labelledby="ichi-zu-t">
<p class="vh" id="ichi-zu-t">第6次日野町総合計画の取り組みのなかから取り出したものが総合戦略で、その毎年の検証の結果がこのページ、という関係の図</p>
<div class="iz-box iz-sogo" aria-hidden="true">
<p class="iz-h">第6次日野町総合計画</p>
<p class="iz-s">町の最上位の計画。基本構想・基本計画・実施計画</p>
<div class="iz-box iz-senryaku">
<p class="iz-h">日野町くらし安心ひとづくり総合戦略（第2期）</p>
<p class="iz-s">総合計画の取り組みのなかから、人口減少、超高齢社会対策に特化した施策を取り出し、重点施策とした計画。取り組み40</p>
<div class="iz-box iz-kensho">
<p class="iz-h">毎年の検証<span class="iz-here">このページ</span></p>
<ol class="iz-steps"><li>担当課の内部検証</li><li>総合計画懇話会の外部検証</li><li>公表</li><li>施策の見直し、総合戦略の改訂に反映</li></ol>
</div>
</div>
</div>
</div>
<dl class="kv ichi-kv">
<dt>総合計画</dt><dd>町のまちづくりの最上位の計画です。基本構想・基本計画・実施計画からなります。</dd>
<dt>総合戦略</dt><dd>まち・ひと・しごと創生法第10条に基づく計画です。総合計画の取り組みのなかから、人口減少、超高齢社会対策に特化した施策を、重点施策として取り組みます。<span class="sub">{{HONPEN6}}</span></dd>
<dt>検証</dt><dd>毎年度、担当課が内部検証をしたあと、外部委員（日野町総合計画懇話会）が検証し、結果を公表します。検証の結果は、施策の見直しと総合戦略の改訂に反映します。対象は総合戦略の取り組み40で、総合計画の全体ではありません。<span class="sub">{{HAJIME}}、{{HONPEN10}}</span></dd>
</dl>
<p class="sub">総合計画そのものの評価（毎年度の事務事業評価と、5年後の基本計画の見直しのときの外部評価。{{SOGO6}}）は、このページでは扱いません。</p>
<p class="ichi-links">関連するページ：<a href="https://kken78.github.io/shiga-hino-plans/plans/senryaku2.html">計画ライブラリ　くらし安心ひとづくり総合戦略</a></p>
</div>
</section>

<section class="sec" id="nenpyo" aria-labelledby="h-nenpyo">
<h2 id="h-nenpyo">年表（令和3〜8年度）</h2>
<p class="sub">総合戦略の策定・改訂と、施策検証結果報告書の発行を、時期の順に並べています。報告書の時期は、表紙の年月です。</p>
{{NENPYO}}
{{NENPYO_TBL}}
<div id="kaitei"></div>
</section>
</section>

<section class="sec chu-sec" aria-labelledby="chu-sum">
<details id="chu"><summary id="chu-sum">成果指標と検証結果の値についての注（<span id="chu-n"></span>件）</summary>
<p>令和7年度の報告書の値について、ほかの報告書や総合戦略に別の値が書かれている所です。取り組みと成果指標の順に並べています。総合戦略の改訂で改めた目標と、報告書に理由が書かれているもののほかは、値が改められた理由は報告書に書かれていません。</p>
<ol class="chul" id="chu-list"></ol>
<dl class="kv sub">
<dt>比べ方</dt><dd>全角と半角、空白、括弧の有無、「%」と「％」、単位の字の有無、末尾の「.0」の有無、3桁ごとのカンマの有無だけが別のものは、同じ値として扱っています。</dd>
<dt>成果指標のつなぎ方</dt><dd>総合戦略の3つの版と報告書5冊の成果指標を、名前の対応の表でつないでいます。名前の字が少し別の成果指標もつないでいます。取り組み4-6 の令和3年3月策定の版の成果指標は、名前と基準値が次の版の成果指標と同じでないため、つないでいません。対応の表は確認の途中です。</dd>
<dt>報告書の字</dt><dd>報告書の一覧表では、取り組みを<q>施策</q>と書いています。施策検証シートの<q>KPI</q>は、このページでは成果指標と書いています。</dd>
</dl>
</details>
</section>
</main>
</div>
<div id="tip" role="tooltip" hidden></div>
<!-- portal-shared:footer start -->
<footer class="portal-foot"><div class="portal-wrap">
<dl>
<dt>このページについて</dt><dd><p>このページは、滋賀県日野町 政策参与の東健二郎が、個人として作成した試作です。日野町の公式のサイトではなく、町の見解を示すものでもありません。</p><p>町が公開している施策検証結果報告書5冊を、表の形に書き写して原典の文字と照合した値から作っています。成果指標は、総合戦略の3つの版と報告書の指標の対応の表でつないでいます（この表は確認の途中です）。</p></dd>
<dt>出典</dt><dd><ul>
{{SRCLI}}
<li><a href="{{PAGEURL}}" target="_blank" rel="noopener">施策検証結果報告書の掲載ページ（町のホームページ）{{NT}}</a></li>
</ul></dd>
<dt>資料の時点</dt><dd><p>施策検証結果報告書は、令和3年度（令和4年11月）から令和7年度（{{R7HAKKO}}）までの5冊です。総合戦略は、令和6年3月改訂版と、その前の2つの版です。</p><p>データを転記した日：{{TENKI}}</p></dd>
<dt>注意</dt><dd><p>内容の正確性を保証するものではありません。最新・正確な情報は日野町の公式ページでご確認ください。</p><p>報告書の数値と文は、生成AIが2回読んで書き写し、報告書の文字と機械で照合したものです。人が原典と見比べたのは、一部の行です。</p></dd>
<dt>データ</dt><dd>{{FOOT_DATA_LINK}}書き写した表は <a href="https://github.com/kken78/hino-town-docs" target="_blank" rel="noopener">hino-town-docs{{NT}}</a>、総合戦略のデータは <a href="https://github.com/kken78/shiga-hino-plans" target="_blank" rel="noopener">shiga-hino-plans{{NT}}</a> にあります（どちらも GitHub）。</dd>
<dt>ソースコード</dt><dd>{{FOOT_SOURCE}}</dd>
<dt>ライセンス</dt><dd>{{FOOT_LICENSE}}</dd>
</dl>
</div></footer>
<!-- portal-shared:footer end -->
<script src="data.js"></script>
<script>
(function(){
"use strict";
var D=window.KENSHO, T=D.torikumi, YS=D.years;
var YJ={r3:"令和3年度",r4:"令和4年度",r5:"令和5年度",r6:"令和6年度",r7:"令和7年度"};
var NEWTAB='<svg class="newtab" viewBox="0 0 16 16" role="img" aria-label="（PDF、新しいタブで開きます）"><path d="M9 2h5v5M14 2L7 9M12 10v4H2V4h4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';
var SVGNS="http://www.w3.org/2000/svg";
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
/* 線と図を描くためだけに、表の字を数に直す。直せない字は null */
function num(s){if(s==null)return null;var t=String(s).normalize("NFKC").replace(/[,\s%]/g,"");return /^-?\d+(\.\d+)?$/.test(t)?parseFloat(t):null;}
function nkey(s){return String(s).normalize("NFKC").toLowerCase().replace(/\s/g,"");}
function tname(t){return t.id+"　"+t.name;}
/* 年度の並び（["r3","r4","r6"]）を「令和3〜4年度、令和6年度」にする */
function yrs(ys){var ix=ys.map(function(y){return +y.slice(1);}).sort(),out=[],i=0;
  while(i<ix.length){var j=i;while(j+1<ix.length&&ix[j+1]===ix[j]+1)j++;
    out.push(i===j?"令和"+ix[i]+"年度":"令和"+ix[i]+"〜"+ix[j]+"年度");i=j+1;}
  return out.join("、");}
function blank(v){return v===""||v==null?"空欄":v;}
var BANJ={r3:"令和3年3月策定の版",r4:"令和4年12月改訂版",r6:"令和6年3月改訂版"};
function rangeTxt(ys){return yrs(ys)+"の報告書";}
/* 注の文：どの資料にいくつと書かれているかだけ */
function noteTip(d){var a=[];
  (d.hist||[]).forEach(function(x){a.push(rangeTxt(x[0])+"では "+blank(x[1])+" と書かれています。");});
  if(d.plan){var g=[],m={};d.plan.forEach(function(p){var k=p[1];if(!(k in m)){m[k]=g.length;g.push([[],k,[]]);}g[m[k]][0].push(BANJ[p[0]]);g[m[k]][2].push(p[2]-D.plan_docs[p[0]].off);});
    a.push("総合戦略の"+g.map(function(x){return x[0].join("・")+"では "+x[1]+"（"+x[2].filter(function(v,i,s){return s.indexOf(v)===i;}).join("・")+"ページ）";}).join("、")+" と書かれています。");}
  (d.kai||[]).forEach(function(k){a.push("総合戦略は、"+k.label+"で "+k.from+" から "+k.to+" に改められています。");});
  (d.reason||[]).slice(0,1).forEach(function(r){a.push(YJ[r.doc]+"の報告書（"+r.page+"ページ）に「"+r.ji+"」と書かれています。");});
  return a.join("");}
function planLink(b,pg,txt){var p=D.plan_docs[b];return '<a href="'+esc(p.url)+'#page='+pg+'" target="_blank" rel="noopener">'+esc(txt||(BANJ[b]||p.label)+" "+(pg-p.off)+"ページ")+NEWTAB+'</a>';}
function repLink(y,pg,txt){return '<a href="'+esc(D.docs[y].url)+'#page='+pg+'" target="_blank" rel="noopener">'+esc(txt||YJ[y]+"の報告書 "+pg+"ページ")+NEWTAB+'</a>';}
/* 注の印。押すか重ねると、ほかの資料に書かれている値が出る */
function dm(tip){return '<button type="button" class="dm" data-tip="'+esc(tip)+'" aria-label="注：'+esc(tip)+'">注</button>';}
function ichTip(n){return n.hist.map(function(x){var p=x[1].split(" ");
  return rangeTxt(x[0])+"では、①〜⑤ "+p.slice(0,5).join("・")+"、合計 "+p[5]+"、"+p[6]+"・"+p[7]+"、検証結果 "+p[8]+" と書かれています。";}).join("");}
var BYID={};T.forEach(function(t,i){t.idx=i;BYID[t.id]=t;
  var nm=[t.name];t.shihyo.forEach(function(s){nm.push(s.name);s.names.forEach(function(h){nm.push(h[1]);});s.bans.forEach(function(b){nm.push(b[1]);});});
  t.plan_only.forEach(function(p){p.bans.forEach(function(b){nm.push(b[1]);});});
  t.search=nkey(nm.join(" "));
  t.chg=YS.some(function(y){return t.pos[y].kekka!==t.pos.r3.kekka;});});

/* 印の説明の欄 */
var tip=document.getElementById("tip"),tipB=null,pin=false;
function showTip(b,p){tipB=b;pin=!!p;tip.textContent=b.getAttribute("data-tip");tip.hidden=false;
  var vw=document.documentElement.clientWidth,r=b.getBoundingClientRect();tip.style.maxWidth=Math.min(360,vw-16)+"px";
  var tw=tip.offsetWidth,left=Math.max(8,Math.min(r.left,vw-tw-8));
  tip.style.left=(left+window.scrollX)+"px";tip.style.top=(r.bottom+window.scrollY+4)+"px";}
function hideTip(){tipB=null;pin=false;tip.hidden=true;tip.classList.remove("tipl");}
/* 図の吹き出し：own（重ねた要素）の下か、r（画面の中の四角）の下に出す。画面の左右の外に出さない */
function showTipAt(own,text,r){tipB=own;pin=false;tip.textContent=text;tip.classList.add("tipl");tip.hidden=false;
  var vw=document.documentElement.clientWidth;tip.style.maxWidth=Math.min(360,vw-16)+"px";
  var tw=tip.offsetWidth,left=Math.max(8,Math.min((r.left+r.right)/2-tw/2,vw-tw-8));
  tip.style.left=(left+window.scrollX)+"px";tip.style.top=(r.bottom+window.scrollY+8)+"px";}
/* 成果指標の図：年度の値（下の表と同じ字） */
function cellTxt(r,c){return (r[c]===""||r[c]==null?"空欄":r[c])+(r.d&&r.d[c]?"（注あり）":"");}
function chTip(s,r){var st=rowState(r),a=[YJ[r.y]];
  if(st)a.push(st+(r.d&&Object.keys(D.colj).some(function(c){return r.d[c];})?"（注あり）":""));
  else a.push("目標 "+cellTxt(r,"mokuhyo")+"　実績 "+cellTxt(r,"jisseki")+"　達成率 "+cellTxt(r,"tasseiritsu")+(r.tani?"　単位 "+r.tani:""));
  if(s.kijun)a.push("基準値 "+s.kijun.ji+"（"+s.kijun.midashi+"）"+(s.kijun.d?"（注あり）":""));
  return a.join("\n");}
function chSet(c,y){var v=c.querySelector("svg");if(!v)return;
  Array.prototype.forEach.call(v.querySelectorAll(".hl"),function(l){l.classList.toggle("on",l.getAttribute("data-y")===y);});
  Array.prototype.forEach.call(v.querySelectorAll(".m1,.m2"),function(m){var on=m.getAttribute("data-y")===y;m.classList.toggle("on",on);});
  /* スマホ（幅768px未満の画面の箱の図）は吹き出しを出さず、下の表のその年度の行を太字にする。画面は動かさない */
  if(c.classList.contains("m-chart")){var tb=c.nextElementSibling;while(tb&&tb.tagName!=="TABLE")tb=tb.nextElementSibling;
    if(tb){tb.classList.toggle("hv",!!y);Array.prototype.forEach.call(tb.querySelectorAll("tbody tr"),function(tr,i){tr.classList.toggle("hov",!!y&&c._hv.s.rows[i]&&c._hv.s.rows[i].y===y);});}
    if(tipB===v)hideTip();c._y=y||null;return;}
  if(!y){if(tipB===v)hideTip();c._y=null;return;}
  c._y=y;var r=c._hv.s.rows.filter(function(x){return x.y===y;})[0],rc=v.getBoundingClientRect(),xs=c._hv.xs.filter(function(x){return x[0]===y;})[0];
  var px=rc.left+xs[1]*rc.width/c._hv.W;
  tipSide(v,chTip(c._hv.s,r),px,rc);}
/* 図の中の上の側に、縦の線の横（右半分の年度なら左、左半分なら右）に出す。下の表を隠さない */
function tipSide(own,text,px,rc){tipB=own;pin=false;tip.textContent=text;tip.classList.add("tipl");tip.hidden=false;
  var vw=document.documentElement.clientWidth;tip.style.maxWidth=Math.min(360,vw-16)+"px";
  var tw=tip.offsetWidth,left=px>rc.left+rc.width/2?px-12-tw:px+12;left=Math.max(8,Math.min(left,vw-tw-8));
  tip.style.left=(left+window.scrollX)+"px";tip.style.top=(rc.top+window.scrollY+2)+"px";}
function chNear(c,e){var v=c.querySelector("svg"),rc=v.getBoundingClientRect(),x=(e.clientX-rc.left)*c._hv.W/rc.width,best=null;
  c._hv.xs.forEach(function(z){var d=Math.abs(z[1]-x);if(!best||d<best[1])best=[z[0],d];});return best?best[0]:null;}
document.addEventListener("pointermove",function(e){var c=e.target.closest&&e.target.closest(".chart");if(!c||!c._hv||e.pointerType!=="mouse"||!e.target.closest("svg"))return;
  var y=chNear(c,e);if(y!==c._y)chSet(c,y);});
document.addEventListener("pointerout",function(e){var c=e.target.closest&&e.target.closest(".chart");if(!c||!c._hv||e.pointerType!=="mouse")return;
  var v=c.querySelector("svg");if(v&&!v.contains(e.relatedTarget)&&document.activeElement!==v)chSet(c,null);});
document.addEventListener("click",function(e){var c=e.target.closest&&e.target.closest(".chart");
  Array.prototype.forEach.call(document.querySelectorAll(".m-chart"),function(m){if(m!==c&&m._y)chSet(m,null);});
  if(!c||!c._hv||!e.target.closest("svg"))return;chSet(c,chNear(c,e));});
document.addEventListener("focusin",function(e){var c=e.target.closest&&e.target.closest(".chart");if(!c||!c._hv||e.target.tagName.toLowerCase()!=="svg")return;
  chSet(c,c._y||c._hv.xs[c._hv.xs.length-1][0]);});
document.addEventListener("focusout",function(e){var c=e.target.closest&&e.target.closest(".chart");if(c&&c._hv)chSet(c,null);});
document.addEventListener("keydown",function(e){var c=e.target.closest&&e.target.closest(".chart");if(!c||!c._hv||e.target.tagName.toLowerCase()!=="svg")return;
  var ys=c._hv.xs.map(function(z){return z[0];}),i=ys.indexOf(c._y),j=null;
  if(e.key==="ArrowRight")j=Math.min(ys.length-1,i+1);else if(e.key==="ArrowLeft")j=Math.max(0,i<0?ys.length-1:i-1);else if(e.key==="Home")j=0;else if(e.key==="End")j=ys.length-1;
  if(j==null)return;e.preventDefault();chSet(c,ys[j]);});
document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest(".dm");
  if(b){e.stopPropagation();if(tipB===b&&pin)hideTip();else showTip(b,true);return;}
  if(tipB&&!tip.contains(e.target))hideTip();},true);
document.addEventListener("pointerover",function(e){var b=e.target.closest&&e.target.closest(".dm");if(b&&e.pointerType==="mouse"&&!(pin&&tipB===b))showTip(b,false);});
document.addEventListener("pointerout",function(e){var b=e.target.closest&&e.target.closest(".dm");if(b&&!pin&&tipB===b&&!b.contains(e.relatedTarget))hideTip();});
document.addEventListener("focusin",function(e){var b=e.target.closest&&e.target.closest(".dm");if(b&&tipB!==b)showTip(b,false);else if(!b&&tipB&&!pin&&!tipB.contains(e.target))hideTip();});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&tipB){var b=tipB;hideTip();if(b.isConnected)b.focus();}});

/* 節1 */
(function(){
  var h='<table class="t st" aria-label="検証結果の数（令和7年度の報告書の一覧の表の、各年度の行）"><thead><tr><th scope="col">検証結果</th>';
  YS.forEach(function(y){h+='<th scope="col" class="n">'+YJ[y]+'</th>';});
  h+='</tr></thead><tbody>';
  D.kubun.forEach(function(k){
    h+='<tr><th scope="row">'+k[0]+' <span class="kname">'+esc(k[1])+'</span></th>';
    YS.forEach(function(y){h+='<td class="n" data-label="'+YJ[y]+'">'+D.count_a[k[0]][y]+'</td>';});
    h+='</tr>';});
  document.getElementById("tblA").innerHTML=h+'</tbody></table>';
  var b='<table class="t st"><caption>令和3年度と令和7年度の組み合わせ</caption><thead><tr><th scope="col">検証結果</th>';
  D.b_cols.forEach(function(c){b+='<th scope="col" class="n">令和7年度 '+c+'</th>';});
  b+='</tr></thead><tbody>';
  D.b_rows.forEach(function(r){b+='<tr><th scope="row">令和3年度 '+r+'</th>';
    D.b_cols.forEach(function(c){b+='<td class="n" data-label="令和7年度 '+c+'">'+D.count_b[r][c]+'</td>';});b+='</tr>';});
  document.getElementById("tblB").innerHTML=b+'</tbody></table>';
})();

/* 絞り込み */
var st={kihon:"",tantou:"",chg:false,dif:false,q:"",sort:"order",ny:"r7",bL:"r6",bR:"r7"}, open={};
var MQ=window.matchMedia("(max-width:767px)");
var fk=document.getElementById("f-kihon"), kn=document.getElementById("f-kihon-name");
var KNO=Object.keys(D.kihon).sort();
fk.innerHTML=['<button type="button" data-k="" aria-pressed="true">すべて</button>'].concat(KNO.map(function(k){return '<button type="button" data-k="'+k+'" aria-pressed="false">'+k+'</button>';})).join("");
fk.addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;st.kihon=b.getAttribute("data-k");syncControls();render();});
var ft=document.getElementById("f-tantou");
ft.innerHTML='<option value="">すべての担当部署</option>'+D.ka.map(function(x){return '<option>'+esc(x)+'</option>';}).join("");
ft.addEventListener("change",function(){st.tantou=ft.value;render();});
var fs={value:"order"};
var fq=document.getElementById("f-q");fq.addEventListener("input",function(){st.q=fq.value;render();});
var fc=document.getElementById("f-chg");fc.addEventListener("change",function(){st.chg=fc.checked;render();});
var fd=document.getElementById("f-dif");fd.addEventListener("change",function(){st.dif=fd.checked;render();});
function syncControls(){
  Array.prototype.forEach.call(fk.querySelectorAll("button"),function(b){b.setAttribute("aria-pressed",b.getAttribute("data-k")===st.kihon?"true":"false");});
  kn.textContent=st.kihon?"基本目標"+st.kihon+"　"+D.kihon[st.kihon]:"";
  ft.value=st.tantou;fq.value=st.q;fc.checked=st.chg;fd.checked=st.dif;}
/* 検索：「2-4」「2-」「2」のような数と「-」だけの字は取り組みの番号、ほかは取り組みの名前と指標の名前 */
function qhit(t,q){if(!q)return true;
  if(/^\d+(-\d*)?$/.test(q)){if(/^\d+-\d+$/.test(q))return t.id===q;return t.id.indexOf(q.replace(/-$/,"")+"-")===0;}
  return t.search.indexOf(q)>=0;}
function match(t){
  if(st.kihon&&t.kihon_no!==st.kihon)return false;
  if(st.tantou&&t.depts.indexOf(st.tantou)<0)return false;
  if(st.chg&&!t.chg)return false;
  if(st.dif&&!t.nchu)return false;
  return qhit(t,nkey(st.q));}
function filtering(){return !!(st.kihon||st.tantou||st.chg||st.dif||nkey(st.q));}
function sortBy(v,mode){
  if(mode==="low")return v.slice().sort(function(a,b){return a.pos.r7.x-b.pos.r7.x||a.idx-b.idx;});
  if(mode==="qlow")return v.slice().sort(function(a,b){return a.pos.r7.q-b.pos.r7.q||a.idx-b.idx;});
  return v;}
function visible(){return sortBy(T.filter(match),st.sort);}

/* 5年の小さな折れ線。pc：一覧の表の5つの列の中央に点を置く（幅370）。m：幅 w いっぱい、年度の字は両端と中央 */
var SPK={x:{lo:0,hi:10,name:"量的検証の点"},q:{lo:0,hi:20,name:"質的検証の点"}};
function spark(t,k,w,mode,cur){
  var c=SPK[k],H=mode==="pc"?52:74,PT=20,PB=mode==="pc"?6:26;
  var xs=YS.map(function(_,i){return mode==="pc"?37+74*i:30+(w-60)*i/4;});
  function Y(v){return H-PB-(H-PT-PB)*(v-c.lo)/(c.hi-c.lo);}
  var lab=c.name+"（令和7年度の報告書）。"+YS.map(function(y){return YJ[y]+" "+t.pos[y][k]+"点";}).join("、");
  var g='<svg xmlns="'+SVGNS+'" width="'+w+'" height="'+H+'" viewBox="0 0 '+w+' '+H+'" role="img" aria-label="'+esc(lab)+'" data-k="'+k+'" data-lo="'+c.lo+'" data-hi="'+c.hi+'" data-pt="'+PT+'" data-pb="'+PB+'">';
  g+='<line x1="'+(xs[0]-14)+'" x2="'+(xs[4]+14)+'" y1="'+Y(c.lo)+'" y2="'+Y(c.lo)+'" stroke="var(--portal-line)" stroke-width="1"/>';
  g+='<polyline points="'+YS.map(function(y,i){return xs[i]+","+Y(t.pos[y][k]);}).join(" ")+'" fill="none" stroke="var(--portal-ai)" stroke-width="2"/>';
  YS.forEach(function(y,i){var v=t.pos[y][k],on=cur===y;
    g+='<circle class="spt" data-y="'+y+'" data-v="'+v+'" cx="'+xs[i]+'" cy="'+Y(v)+'" r="'+(on?5.5:3.5)+'" fill="'+(on?"var(--portal-ai-ink)":"var(--portal-ai)")+'"'+(on?' stroke="var(--portal-card)" stroke-width="1.5"':'')+'/>';
    g+='<text x="'+xs[i]+'" y="'+(Y(v)-8)+'" text-anchor="middle" fill="var(--portal-ink)"'+(on?' font-weight="700"':'')+'>'+v+'</text>';});
  if(mode!=="pc"){[[0,"start",2],[2,"middle",xs[2]],[4,"end",w-2]].forEach(function(a){
    g+='<text x="'+a[2]+'" y="'+(H-6)+'" text-anchor="'+a[1]+'" fill="var(--portal-muted)">'+YJ[YS[a[0]]]+'</text>';});}
  return g+'</svg>';}
function kekkaCell(t,y){return esc(t.pos[y].kekka)+(t.inote[y]?dm(ichTip(t.inote[y])):"");}
function kekkaLine(t){return '<p class="nk">検証結果　'+YS.map(function(y){return '<span class="num">'+YJ[y]+' '+kekkaCell(t,y)+'</span>';}).join("、")+'</p>';}
/* 幅767px以下の線を、枠の幅に合わせて描く */
function spDraw(root,cur){
  var ls=root.querySelectorAll(".sp");if(!ls.length)return;
  var w=Math.floor(ls[0].clientWidth);if(w<=0)return;
  Array.prototype.forEach.call(ls,function(e){e.innerHTML=spark(BYID[e.getAttribute("data-id")],e.getAttribute("data-k"),w,"m",cur);});
  root.setAttribute("data-w",w);}

function rowHtml(t){
  var o=!!open[t.id], h='<tr class="lrow'+(o?' open':'')+'" id="t-'+t.id+'"><th scope="row"><button type="button" class="tbtn" aria-expanded="'+o+'" aria-controls="p-'+t.id+'"><span class="tno">'+esc(t.id)+'</span><span class="tnm">'+esc(t.name)+'</span></button><span class="ltan">'+t.tantou.map(esc).join("、")+'</span></th>';
  YS.forEach(function(y){var p=t.pos[y];h+='<td data-y="'+YJ[y]+'"><span class="lk">'+esc(p.kekka)+'</span>'+(t.inote[y]?dm(ichTip(t.inote[y])):'')+'<span class="lq">量'+esc(p.ryo)+'・質'+esc(p.qk)+'</span></td>';});
  h+='</tr><tr class="prow" id="pr-'+t.id+'"'+(o?'':' hidden')+'><td colspan="6"><div class="panel" id="p-'+t.id+'"'+(o?'':' hidden')+'>'+(o?panelHtml(t):'')+'</div></td></tr>';
  return h;}
function ltHead(cap){return '<table class="lt"><caption class="vh">'+esc(cap)+'</caption><colgroup><col class="lc0">'+YS.map(function(){return '<col class="lcy">';}).join("")+'</colgroup><thead><tr><th scope="col">取り組み</th>'+YS.map(function(y){return '<th scope="col">'+YJ[y]+'</th>';}).join("")+'</tr></thead><tbody>';}
var listEl=document.getElementById("list");
function render(){
  hideTip();
  var v=visible(), h="";
  document.getElementById("count").textContent="40件中 "+v.length+"件を表示";
  fstat(v.length);
  var cur=null;v.forEach(function(t){if(t.kihon_no!==cur){if(cur)h+='</tbody></table>';cur=t.kihon_no;var c='基本目標'+cur+'　'+D.kihon[cur];h+='<h3>'+esc(c)+'</h3>'+ltHead(c);}h+=rowHtml(t);});
  if(cur)h+='</tbody></table>';
  listEl.innerHTML=h;
  v.forEach(function(t){if(open[t.id])drawCharts(t);});
  if(window.__zuSync)window.__zuSync();}

/* 図の節と一覧の節の頭の、絞り込みの状態（幅768px以上で出す） */
function fstat(n){
  var a=[];if(st.kihon)a.push("基本目標"+st.kihon);if(st.tantou)a.push(st.tantou);if(nkey(st.q))a.push("検索「"+st.q.trim()+"」");
  if(st.chg)a.push("検証結果が変わった取り組みだけ");if(st.dif)a.push("注のある取り組みだけ");
  Array.prototype.forEach.call(document.querySelectorAll("[data-fstat]"),function(e){e.hidden=!a.length;
    e.querySelector(".fstat-t").textContent=a.length?"絞り込み："+a.join("、")+"（"+n+"件）":"";});}
function clearFilters(){st.kihon="";st.tantou="";st.chg=false;st.dif=false;st.q="";syncControls();render();}
Array.prototype.forEach.call(document.querySelectorAll("[data-fstat] .fclr"),function(b){b.addEventListener("click",function(){
  var sec=b.closest("section");clearFilters();var h=sec.querySelector("h2");if(h){h.setAttribute("tabindex","-1");h.focus();}});});

/* 開いた中 */
function link(y,t){var p=t.page[y];return '<a href="'+esc(D.docs[y].url)+'#page='+p[0]+'" target="_blank" rel="noopener">'+YJ[y]+'の報告書 '+p[0]+(p.length>1?'〜'+p[p.length-1]:'')+'ページ'+NEWTAB+'</a>';}
function histHtml(h,f){return h.map(function(x){return '<span class="sub">'+yrs(x[0])+'の報告書では「'+esc(f?f(x[1]):x[1])+'」</span>';}).join("");}
function cell(r,c){var v=r[c]===""?'<span class="emp">空欄</span>':esc(r[c]);if(r.d&&r.d[c])v+=dm(noteTip(r.d[c]));return v;}
function banList(bs){return bs.map(function(b){return BANJ[b[0]];}).join("・");}
function indStatus(s){
  var a=[];
  if(s.present[0]!=="r3")a.push(yrs([s.present[0]])+"の報告書から載っています。");
  if(s.names.length)a.push(s.names.map(function(x){return rangeTxt(x[0])+"での名前は「"+esc(x[1])+"」";}).join("。")+"。");
  if(!s.bans.length)a.push("総合戦略のどの版にも無く、報告書にだけある成果指標です。");
  else if(s.bans.length<3)a.push("総合戦略では、"+banList(s.bans)+"に載っています。");
  return a.length?'<p class="sub ist">'+a.join("")+'</p>':"";}
function banVals(s){
  if(!s.bans.length)return "";
  return '<details class="bv"><summary>総合戦略の版の基準値と目標値を表示</summary><table class="t st"><caption class="vh">総合戦略の版の値</caption><thead><tr><th scope="col">版</th><th scope="col">基準値</th><th scope="col">目標値（令和7年度）</th><th scope="col">ページ</th></tr></thead><tbody>'+
    s.bans.map(function(b){return '<tr><th scope="row">'+BANJ[b[0]]+'</th><td data-label="基準値"><q>'+esc(b[2]+"："+b[3])+'</q></td><td data-label="目標値">'+esc(b[4])+'</td><td data-label="ページ">'+planLink(b[0],b[5])+'</td></tr>';}).join("")+'</tbody></table></details>';}
function indHtml(t,s,i){
  var tani=s.rows.some(function(r){return r.tani;});
  var h='<div class="ind"><h5>'+esc(s.name)+'</h5>'+indStatus(s);
  h+='<dl class="kv">';
  if(s.kijun)h+='<dt>基準値<span class="sub">（<q>'+esc(s.kijun.midashi)+'</q>）</span></dt><dd>'+esc(s.kijun.ji)+(s.kijun.d?dm(noteTip(s.kijun.d)):"")+'</dd>';
  h+='<dt>最終の目標値<span class="sub">'+(s.goal.src==="令和7年度の行の目標"?'（令和7年度の行の目標）':'（<q>目標値【R7】</q>）')+'</span></dt><dd>'+esc(blank(s.goal.ji))+(s.goal.d?dm(noteTip(s.goal.d)):"")+'</dd></dl>';
  h+=banVals(s);
  h+='<div class="chart" data-t="'+t.id+'" data-n="'+i+'"></div>';
  h+='<table class="t st"><caption class="sub">令和7年度の報告書の値</caption><thead><tr><th scope="col">年度</th><th scope="col" class="n">目標</th><th scope="col" class="n">実績</th><th scope="col" class="n">達成率</th>'+(tani?'<th scope="col">単位</th>':'')+'</tr></thead><tbody>';
  s.rows.forEach(function(r){
    var stt=rowState(r);
    h+='<tr><th scope="row">'+YJ[r.y]+'</th>'+(stt?'<td colspan="3" class="emp1">'+stt+rowNotes(r)+'</td>':'<td class="n" data-label="目標">'+cell(r,"mokuhyo")+'</td><td class="n" data-label="実績">'+cell(r,"jisseki")+'</td><td class="n" data-label="達成率">'+cell(r,"tasseiritsu")+'</td>')+(tani?'<td'+(r.tani?' data-label="単位"':' class="nou"')+'>'+esc(r.tani||"")+'</td>':'')+'</tr>';});
  return h+'</tbody></table></div>';}
function planOnlyHtml(t){
  if(!t.plan_only.length)return "";
  return t.plan_only.map(function(p){var b0=p.bans[0];
    var h='<div class="ind"><h5>'+esc(b0[1])+'</h5><p class="sub ist">総合戦略の'+banList(p.bans)+'（'+planLink(b0[0],b0[5])+'）にある成果指標です。基準値 <q>'+esc(b0[2]+"："+b0[3])+'</q>、目標値（令和7年度） '+esc(b0[4])+'。';
    if(p.fumei==="kyu")h+='次の版からは、同じ位置の成果指標が「'+esc(t.shihyo.filter(function(s){return s.fumei==="shin";}).map(function(s){return s.name;})[0]||"")+'」になっています。名前も基準値も前の版と同じでなく、同じ成果指標かどうかを総合戦略の字から決められないため、別の成果指標として載せています。';
    else h+='次の版には無く、報告書には載っていません。';
    return h+'</p></div>';}).join("");}
function listHtml(items,tagt){
  if(!items||!items.length)return '<p class="sub">項目はありません</p>';
  var h='<ul>';items.forEach(function(it,i){h+='<li'+(i>=3?' hidden':'')+(i===3?' tabindex="-1"':'')+'>'+esc(it[0])+(it[1]?'<span class="same">（'+tagt+'）</span>':'')+'</li>';});
  h+='</ul>';if(items.length>3)h+='<button type="button" class="more">残り'+(items.length-3)+'項目を表示</button>';
  return h;}
function ktext(s){return s.replace(/\s/g,"");}
function listAll(items){return items&&items.length?'<ul>'+items.map(function(x){return '<li>'+esc(x)+'</li>';}).join("")+'</ul>':'<p class="sub">項目はありません</p>';}
{{NEN_JS}}
function pair(t,ran){
  var L=st.bL,R=st.bR,a=t.bun[L][ran],b=t.bun[R][ran];
  var ka={},kb={};(a||[]).forEach(function(x){ka[ktext(x)]=1;});(b||[]).forEach(function(x){kb[ktext(x)]=1;});
  return {L:a?a.map(function(x){return [x,kb[ktext(x)]?1:0];}):null,R:b?b.map(function(x){return [x,ka[ktext(x)]?1:0];}):null};}
function colsHtml(p){var L=st.bL,R=st.bR;
  return '<div class="cols"><div><p class="colh">'+YJ[L]+'</p>'+listHtml(p.L,YJ[R]+"にも同じ文")+'</div><div><p class="colh">'+YJ[R]+'</p>'+listHtml(p.R,YJ[L]+"と同じ文")+'</div></div>';}
function bunHtml(t){
  var L=st.bL,R=st.bR,h="";
  [L,R].filter(function(y,i,a){return a.indexOf(y)===i;}).forEach(function(y){(t.notes[y]||[]).forEach(function(n){h+='<p class="sub">'+YJ[y]+'｜'+esc(n)+'</p>';});});
  D.ran.forEach(function(r){if(r==="comment"||(!t.bun[L][r]&&!t.bun[R][r]))return;var p=pair(t,r);
    var nR=p.R?p.R.length:0,mR=p.R?p.R.filter(function(x){return x[1];}).length:0;
    h+='<div class="ranh"><h5><q>'+esc(D.ranj[r])+'</q></h5><span class="sub">'+YJ[R]+' '+nR+'項目（うち'+YJ[L]+'と同じ文 '+mR+'項目）</span></div>';
    if(r==="seika"&&(["r3","r4"].indexOf(L)>=0||["r3","r4"].indexOf(R)>=0))h+='<p class="sub">令和3年度と令和4年度の報告書では、この欄の見出しは<q>実施していること</q>です。</p>';
    h+=colsHtml(p);});
  h+='<h5>外部検証のコメント</h5><dl class="kv"><dt>検証結果</dt><dd>'+YJ[L]+' '+esc(t.nen[L].kekka)+'／'+YJ[R]+' '+esc(t.nen[R].kekka)+'</dd></dl>'+colsHtml(pair(t,"comment"));
  return h;}
function yopt(sel){return YS.map(function(y){return '<option value="'+y+'"'+(y===sel?' selected':'')+'>'+YJ[y]+'</option>';}).join("");}
/* 取り組みを開いた中：成果指標・年度ごとの検証・2つの年度の文を、小さい切り替えで1つずつ出す */
var SUBS=[["shihyo","成果指標"],["nen","年度ごとの検証"]];
var subSel={};
function subBody(t,k){
  if(k==="shihyo"){
    var h="";
    var any=t.shihyo.some(function(s){return (s.kijun&&s.kijun.d)||s.goal.d||s.rows.some(function(r){return r.d;});});
    if(any)h+='<p class="sub">「注」は、ほかの報告書や総合戦略に、別の値が書かれている所です。押すか重ねると、どの資料にいくつと書かれているかが出ます。</p>';
    t.shihyo.forEach(function(s,i){h+=indHtml(t,s,i);});
    return h+planOnlyHtml(t);}
  if(k==="nen")return nenHtml(t);
  return '<div class="bunsel" role="group" aria-label="並べる年度"><label>左に並べる年度<select data-side="L">'+yopt(st.bL)+'</select></label><label>右に並べる年度<select data-side="R">'+yopt(st.bR)+'</select></label></div><p class="sub">文は、それぞれの年度の報告書の施策検証シートの字です。</p><div class="bunw">'+bunHtml(t)+'</div>';}
function panelHtml(t){
  var h='<p class="figgo-p"><button type="button" class="more figgo navbtn" data-id="'+t.id+'">まとめのタブの図で、この取り組みを見る</button></p>';
  h+='<dl class="kv"><dt>基本目標</dt><dd>'+t.kihon_no+'　'+esc(D.kihon[t.kihon_no])+'</dd>';
  h+='<dt>取り組みの方向</dt><dd>'+esc(t.houkou)+(t.houkou_h.length?'<span class="sub">（令和7年度の報告書の字）</span>'+histHtml(t.houkou_h):'')+'</dd>';
  h+='<dt>担当部署</dt><dd class="genten">'+t.tantou.map(esc).join("、")+(t.tantou_h.length?'<span class="sub">（令和7年度の報告書の字）</span>'+histHtml(t.tantou_h,function(a){return a.join("、");}):'')+'</dd>';
  h+='<dt>もとの資料</dt><dd class="srcl">'+YS.slice().reverse().map(function(y){return link(y,t);}).join("")+'</dd></dl>';
  var cur=subSel[t.id]||"shihyo";
  h+='<div class="stabs" role="tablist" aria-label="'+esc(t.id)+'の中身">'+SUBS.map(function(s){var on=s[0]===cur;
    return '<button type="button" class="stab" role="tab" id="st-'+t.id+'-'+s[0]+'" aria-controls="sp-'+t.id+'-'+s[0]+'" aria-selected="'+on+'" tabindex="'+(on?0:-1)+'" data-k="'+s[0]+'">'+s[1]+'</button>';}).join("")+'</div>';
  SUBS.forEach(function(s){var on=s[0]===cur;
    h+='<div class="spanel" role="tabpanel" id="sp-'+t.id+'-'+s[0]+'" aria-labelledby="st-'+t.id+'-'+s[0]+'"'+(on?'':' hidden')+'>'+subBody(t,s[0])+'</div>';});
  return h;}
function subSet(id,k,focus){subSel[id]=k;hideTip();var p=document.getElementById("p-"+id);if(!p)return;
  Array.prototype.forEach.call(p.querySelectorAll(".stab"),function(b){var on=b.getAttribute("data-k")===k;b.setAttribute("aria-selected",on?"true":"false");b.tabIndex=on?0:-1;if(on&&focus)b.focus();});
  Array.prototype.forEach.call(p.querySelectorAll(".spanel"),function(e){e.hidden=e.id!=="sp-"+id+"-"+k;});
  if(k==="shihyo")drawCharts(BYID[id]);}
listEl.addEventListener("keydown",function(e){var b=e.target.closest&&e.target.closest(".stab");if(!b)return;
  var bs=Array.prototype.slice.call(b.parentNode.querySelectorAll(".stab")),i=bs.indexOf(b),j=null;
  if(e.key==="ArrowRight")j=(i+1)%bs.length;else if(e.key==="ArrowLeft")j=(i-1+bs.length)%bs.length;else if(e.key==="Home")j=0;else if(e.key==="End")j=bs.length-1;
  if(j==null)return;e.preventDefault();subSet(b.closest(".panel").id.slice(2),bs[j].getAttribute("data-k"),true);});
/* 2つの年度の文の、年度の選択 */
listEl.addEventListener("change",function(e){var s=e.target.closest(".bunsel select");if(!s)return;
  if(s.getAttribute("data-side")==="L")st.bL=s.value;else st.bR=s.value;hideTip();
  Object.keys(open).forEach(function(id){var p=document.getElementById("p-"+id);if(!p)return;
    Array.prototype.forEach.call(p.querySelectorAll(".bunsel select"),function(x){if(x!==s)x.value=x.getAttribute("data-side")==="L"?st.bL:st.bR;});
    var w=p.querySelector(".bunw");if(w)w.innerHTML=bunHtml(BYID[id]);});});

/* 小さな折れ線（令和7年度の報告書の目標と実績）。数値は下の表 */
function niceMax(m){if(m<=0)return 1;var p=Math.pow(10,Math.floor(Math.log10(m)));var fs=[1,1.2,1.5,2,2.5,3,4,5,6,8,10];for(var i=0;i<fs.length;i++)if(fs[i]*p>=m)return fs[i]*p;return 10*p;}
function fmt(v){return v.toLocaleString("ja-JP",{maximumFractionDigits:2});}
function drawCharts(t){Array.prototype.forEach.call(document.querySelectorAll('#p-'+t.id+' .chart'),function(c){drawOne(c,t.shihyo[+c.getAttribute("data-n")]);});}
function drawOne(c,s){
  var ser=[["mokuhyo","目標","1"],["jisseki","実績","2"]].map(function(k){return {col:k[0],lab:k[1],c:k[2],pts:s.rows.map(function(r){return {x:+r.y.slice(1),y:r.y,v:num(r[k[0]]),d:!!(r.d&&r.d[k[0]])};})};});
  var all=[];ser.forEach(function(z){z.pts.forEach(function(p){if(p.v!=null)all.push(p.v);});});
  c.innerHTML="";if(!all.length){c.style.display="none";return;}
  var mx=niceMax(Math.max.apply(null,all)),mn=Math.min(0,Math.min.apply(null,all));
  /* 目盛りの字の長さに合わせて、左の余白を決める */
  var lw=Math.max.apply(null,[mn,(mn+mx)/2,mx].map(function(v){return fmt(v).length;}));
  var W=Math.max(220,Math.min(560,c.clientWidth||560)),H=184,L=Math.max(64,Math.ceil(14+8.8*lw)),R=56,TP=22,B=30;
  var X=function(x){return L+(x-3)*(W-L-R)/4;},Y=function(v){return TP+(mx-v)*(H-TP-B)/(mx-mn);};
  var dl=[];ser.forEach(function(z){z.pts.forEach(function(p){if(p.d&&p.v!=null)dl.push(YJ[p.y]+"の"+z.lab);});});
  var g='<svg xmlns="'+SVGNS+'" width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'" tabindex="0" role="img" aria-label="'+esc(s.name)+'の目標と実績（令和3年度〜令和7年度、令和7年度の報告書の値）。'+(dl.length?'注のある値：'+esc(dl.join("、"))+'。':'')+'数値は下の表を参照">';
  [mn,(mn+mx)/2,mx].forEach(function(v){g+='<line class="gr" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v)+'" y2="'+Y(v)+'"/><text x="'+(L-6)+'" y="'+(Y(v)+5)+'" text-anchor="end">'+fmt(v)+'</text>';});
  g+='<line class="ax" x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(mn)+'" y2="'+Y(mn)+'"/>';
  s.rows.forEach(function(r){var x=X(+r.y.slice(1));g+='<line class="hl" data-y="'+r.y+'" x1="'+x+'" x2="'+x+'" y1="'+TP+'" y2="'+Y(mn)+'"/>';});
  /* 年度の字は、間が狭いときは両端と中央だけ */
  var gap=(W-L-R)/4,xl=gap>=76?[3,4,5,6,7]:gap>=48?[3,5,7]:[3,7];
  xl.forEach(function(x){var a=x===3&&gap<76?"start":x===7&&gap<76?"end":"middle",xx=a==="start"?X(x)-12:a==="end"?X(x)+12:X(x);
    g+='<text class="xl" x="'+xx+'" y="'+(H-8)+'" text-anchor="'+a+'">令和'+x+'年度</text>';});
  var ends=[];
  ser.forEach(function(z){var d="",pen=false,last=null;
    z.pts.forEach(function(p){if(p.v==null){pen=false;return;}d+=(pen?"L":"M")+X(p.x)+" "+Y(p.v)+" ";pen=true;last=p;});
    if(d)g+='<path class="s'+z.c+'" d="'+d+'"/>';
    z.pts.forEach(function(p){if(p.v==null)return;g+=z.c==="1"?'<circle class="m1" data-y="'+p.y+'" cx="'+X(p.x)+'" cy="'+Y(p.v)+'" r="4"/>':'<rect class="m2" data-y="'+p.y+'" x="'+(X(p.x)-4)+'" y="'+(Y(p.v)-4)+'" width="8" height="8"/>';
      /* 注のある値の点：破線の丸で囲む（色だけで示さない） */
      if(p.d)g+='<circle class="dmk" data-y="'+p.y+'" data-c="'+z.col+'" cx="'+X(p.x)+'" cy="'+Y(p.v)+'" r="9"/>';});
    if(last)ends.push({lab:z.lab,x:X(last.x),y:Y(last.v)});});
  /* 終わりの字（目標・実績）が重ならないよう、20px以上離す。上下の端からはみ出さないよう、ずらす */
  if(ends.length===2&&Math.abs(ends[0].y-ends[1].y)<20){var up=ends[0].y<=ends[1].y?0:1,dn=1-up,mid=(ends[0].y+ends[1].y)/2;
    ends[up].y=mid-10;ends[dn].y=mid+10;
    var lo=TP-4,hi=H-B-6;if(ends[up].y<lo){var s1=lo-ends[up].y;ends[up].y+=s1;ends[dn].y+=s1;}if(ends[dn].y>hi){var s2=ends[dn].y-hi;ends[up].y-=s2;ends[dn].y-=s2;}}
  ends.forEach(function(e){g+='<text class="el" x="'+(e.x+12)+'" y="'+(e.y+5)+'">'+e.lab+'</text>';});
  c._hv={s:s,xs:s.rows.map(function(r){return [r.y,X(+r.y.slice(1))];}),W:W};
  c.innerHTML=g+'</svg>'+(dl.length?'<p class="sub chl"><svg width="22" height="22" aria-hidden="true"><circle cx="11" cy="11" r="9" fill="none" stroke="var(--portal-ink)" stroke-width="1.5" stroke-dasharray="3 2"/></svg>破線の丸：注のある値（下の表の「注」）</p>':'');}

function toggle(id,force){var t=BYID[id],p=document.getElementById("p-"+id),pr=document.getElementById("pr-"+id),b=document.querySelector("#t-"+id+" .tbtn");if(!p)return;
  var o=force!=null?force:!open[id];if(o)open[id]=1;else delete open[id];
  b.setAttribute("aria-expanded",o?"true":"false");hideTip();document.getElementById("t-"+id).classList.toggle("open",o);
  if(o){p.innerHTML=panelHtml(t);p.hidden=false;pr.hidden=false;drawCharts(t);}else{p.hidden=true;pr.hidden=true;p.innerHTML="";}}
listEl.addEventListener("click",function(e){
  var fg=e.target.closest(".figgo");
  if(fg){window.__zuShow(fg.getAttribute("data-id"));return;}
  if(nenClick(e))return;
  var m=e.target.closest(".more");
  if(m){var ul=m.previousElementSibling;var hid=ul.querySelectorAll("li[hidden]");Array.prototype.forEach.call(hid,function(li){li.hidden=false;});var f=ul.querySelector("li[tabindex]");m.remove();if(f)f.focus();return;}
  var b=e.target.closest(".tbtn");
  if(b){toggle(b.closest("tr.lrow").id.slice(2));return;}
  var rm=e.target.closest("tr.lrow");
  if(rm&&!e.target.closest("a,button,select,input,summary")){toggle(rm.id.slice(2));}
});

/* ページのタブ（計画ライブラリの計画ページと同じ形：role="tab"、aria-selected、URL の # で開く）。左右の矢印・Home・End で移る */
var TABN=["matome","torikumi","ichi"];
function showTab(n,focus,noHash){
  if(TABN.indexOf(n)<0)n="matome";
  TABN.forEach(function(k){var b=document.getElementById("tab-"+k),p=document.getElementById("tp-"+k),on=k===n;
    b.setAttribute("aria-selected",on?"true":"false");b.tabIndex=on?0:-1;p.hidden=!on;});
  hideTip();
  if(!noHash&&history.replaceState)history.replaceState(null,"","#"+n);
  if(n==="matome"&&window.__zuRedraw)window.__zuRedraw();
  if(n==="torikumi"){Object.keys(open).forEach(function(id){if(document.getElementById("p-"+id))drawCharts(BYID[id]);});}
  if(focus)document.getElementById("tab-"+n).focus();}
var tabList=document.querySelector(".ttabs");
tabList.addEventListener("click",function(e){var b=e.target.closest(".ttab");if(b)showTab(b.getAttribute("data-tab"),false);});
tabList.addEventListener("keydown",function(e){var b=e.target.closest(".ttab");if(!b)return;var i=TABN.indexOf(b.getAttribute("data-tab")),j=null;
  if(e.key==="ArrowRight")j=(i+1)%TABN.length;else if(e.key==="ArrowLeft")j=(i-1+TABN.length)%TABN.length;else if(e.key==="Home")j=0;else if(e.key==="End")j=TABN.length-1;
  if(j==null)return;e.preventDefault();showTab(TABN[j],true);});
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("[data-gotab]");if(!a)return;e.preventDefault();
  var n=a.getAttribute("data-gotab");showTab(n,false);var h=document.querySelector("#tp-"+n+" h2");if(h){h.setAttribute("tabindex","-1");h.focus();}window.scrollTo(0,tabList.getBoundingClientRect().top+window.scrollY);});
window.addEventListener("hashchange",function(){var h=location.hash.slice(1),m=h.match(/^t-(\d+-\d+)$/);if(m)goTo(m[1],false);else if(TABN.indexOf(h)>=0)showTab(h,false,true);});

/* 注の一覧と、総合戦略の改訂で改めた所（幅の狭い画面でも同じ字を使う） */
var CHU_HTML="",CHU_N=0,KAI_HTML="";
var COLN=function(c,y){return c==="kijun"?"基準値":c==="goal"?"最終の目標値":YJ[y]+"の"+D.colj[c];};
function goLink(t){return '<a class="gotorow navlink" href="#t-'+t.id+'" data-goto="'+t.id+'">'+esc(tname(t))+'</a>';}
(function(){
  var h="",n=0;
  T.forEach(function(t){
    t.shihyo.forEach(function(s){
      var its=[];
      if(s.kijun&&s.kijun.d)its.push(["基準値",s.kijun.ji,s.kijun.d]);
      if(s.goal.d)its.push(["最終の目標値",s.goal.ji,s.goal.d]);
      s.rows.forEach(function(r){Object.keys(D.colj).forEach(function(c){if(r.d&&r.d[c])its.push([YJ[r.y]+"の"+D.colj[c],r[c],r.d[c]]);});});
      its.forEach(function(x){n++;h+='<li>'+goLink(t)+'　成果指標<q>'+esc(s.name)+'</q>の'+x[0]+'（令和7年度の報告書：'+esc(blank(x[1]))+'）。'+esc(noteTip(x[2]))+'</li>';});});
    YS.forEach(function(y){if(t.inote[y]){n++;var p=t.pos[y];h+='<li>'+goLink(t)+'　一覧表の'+YJ[y]+'の行（令和7年度の報告書：①〜⑤ '+p.v.slice(0,5).join("・")+'、合計 '+p.v[5]+'、検証結果 '+esc(p.kekka)+'）。'+esc(ichTip(t.inote[y]))+'</li>';}});});
  document.getElementById("chu-list").innerHTML=h;
  document.getElementById("chu-n").textContent=n;
  /* 年表のタブ：改訂で改めた所と、報告書で測定しないとされた・新しく載った成果指標 */
  function sname(x){var t=BYID[x.id];return x.n!=null?t.shihyo[x.n].name:"";}
  var k="";
  var EVNO={r4:3,r6:5};
  D.kaitei.forEach(function(K){
    k+='<details class="kai"><summary><h3>'+esc(K.label)+'で改めた成果指標（'+K.rows.length+'件）</h3></summary><p class="sub">年表の'+EVNO[K.ban]+'。前の版（'+(K.ban==="r4"?BANJ.r3:BANJ.r4)+'）と比べて、取り組みの成果指標の名前・基準値・目標値（令和7年度）が改められた所です。'+(K.ban==="r6"?'新旧対照表（令和6年3月改正分）に載っています。':'この改訂の新旧対照表は、町のホームページに載っていません。')+'</p>';
    k+='<table class="t st dt"><colgroup><col style="width:24%"><col style="width:22%"><col><col style="width:26%"></colgroup><thead><tr><th scope="col">取り組み</th><th scope="col">成果指標</th><th scope="col">改めた所</th><th scope="col">総合戦略のページ</th></tr></thead><tbody>';
    K.rows.forEach(function(r){var t=BYID[r.id];
      var it=r.items.map(function(i){
        if(i.what==="add")return '<span>この版から載った成果指標<q>'+esc(i.name)+'</q>（基準値 <q>'+esc(i.kijun)+'</q>、目標値 '+esc(i.goal)+'）</span>';
        if(i.what==="del")return '<span>この版から無くなった成果指標<q>'+esc(i.name)+'</q>（前の版の基準値 <q>'+esc(i.kijun)+'</q>、目標値 '+esc(i.goal)+'）</span>';
        if(i.what==="name")return '<span>名前：<q>'+esc(i.from)+'</q>から<q>'+esc(i.to)+'</q>へ</span>';
        return '<span>'+esc(i.label)+'：<q>'+esc(i.from)+'</q> から <q>'+esc(i.to)+'</q> へ</span>';}).join("");
      var nm=r.n!=null?esc(sname(r)):'<span class="sub">報告書に載っていない成果指標</span>';
      k+='<tr><th scope="row">'+goLink(t)+'</th><td class="wide" data-label="成果指標">'+nm+'</td><td class="vals" data-label="改めた所">'+it+'</td><td class="vals" data-label="総合戦略のページ">'+r.pages.map(function(p){return '<span>'+planLink(p[0],p[1])+'</span>';}).join("")+(r.taisho?'<span>'+planLink("taisho",r.taisho,"新旧対照表 "+r.taisho+"ページ")+'</span>':'')+'</td></tr>';});
    k+='</tbody></table></details>';});
  k+='<details class="kai"><summary><h3>令和5年度の報告書から、測定しないとされた成果指標と、新しく載った成果指標（'+D.hokoku.length+'件）</h3></summary><p class="sub">年表の6。報告書の成果指標の表の字です。</p>';
  k+='<table class="t st dt"><colgroup><col style="width:24%"><col style="width:22%"><col></colgroup><thead><tr><th scope="col">取り組み</th><th scope="col">成果指標</th><th scope="col">報告書の字</th></tr></thead><tbody>';
  D.hokoku.forEach(function(x){var t=BYID[x.id],c;
    if(x.what==="sokutei"){var r=x.reason[0];c='<span>'+YJ[x.y]+'の報告書から<q>測定しない</q>と書かれています。</span><span><q>'+esc(r.ji)+'</q></span><span class="sub">'+repLink(r.doc,r.page,YJ[r.doc]+"の報告書 "+r.page+"ページ")+'</span>';}
    else c='<span>'+YJ[x.y]+'の報告書から載っています。'+(x.bans.length?'総合戦略では'+x.bans.map(function(b){return BANJ[b];}).join("・")+'に載っています。':'総合戦略のどの版にも載っていません。')+'</span><span class="sub">'+repLink(x.y,x.page)+'</span>';
    k+='<tr><th scope="row">'+goLink(t)+'</th><td class="wide" data-label="成果指標">'+esc(sname(x))+'</td><td class="vals" data-label="報告書の字">'+c+'</td></tr>';});
  k+='</tbody></table></details>';
  document.getElementById("kaitei").innerHTML=k;
  CHU_HTML=h;CHU_N=n;KAI_HTML=k;
})();
function goTo(id,focus){
  if(!BYID[id])return;
  showTab("torikumi",false,true);
  if(visible().indexOf(BYID[id])<0)clearFilters();
  if(!open[id])toggle(id,true);
  var r=document.getElementById("t-"+id);r.scrollIntoView();window.scrollBy(0,-60);if(focus)r.querySelector(".tbtn").focus({preventScroll:true});}
Array.prototype.forEach.call(document.querySelectorAll("#chu,#kaitei"),function(el){el.addEventListener("click",function(e){var a=e.target.closest("a[data-goto]");if(!a)return;e.preventDefault();goTo(a.getAttribute("data-goto"),true);history.replaceState(null,"","#t-"+a.getAttribute("data-goto"));});});
var rz0,lastVW=document.documentElement.clientWidth;window.addEventListener("resize",function(){clearTimeout(rz0);rz0=setTimeout(function(){
  var vw=document.documentElement.clientWidth;if(vw===lastVW)return;lastVW=vw;hideTip();
  Object.keys(open).forEach(function(id){if(document.getElementById("p-"+id))drawCharts(BYID[id]);});
  },150);});
function onMQ0(){}
if(MQ.addEventListener)MQ.addEventListener("change",onMQ0);else MQ.addListener(onMQ0);
{{ZU_JS}}
syncControls();render();
var hm=location.hash.match(/^#t-(\d+-\d+)$/)||location.hash.match(/^#m=t&id=(\d+-\d+)/);
if(hm&&!MQ.matches)goTo(hm[1],false);else if(/^#m=ichi/.test(location.hash))showTab("ichi",false,true);else showTab(location.hash.slice(1)||"matome",false,true);
window.__goTo=goTo;
{{M_JS}}
})();
</script>
</body>
</html>
'''

# ---- 図「量的検証と質的検証」の部品（index.html に差し込む） ----

ZU_SECTION = r'''
<section class="sec" aria-labelledby="h-zu" id="zu">
<h2 id="h-zu">量的検証と質的検証（令和3〜7年度）</h2>
<div class="fstat" data-fstat hidden><span class="fstat-t"></span><button type="button" class="more fclr">絞り込みを解除</button></div>
<div class="zctl">
<div class="zrow">
<div class="seg" role="group" aria-label="年度" id="zyears"><button type="button" data-y="r3" aria-pressed="false">令和3年度</button><button type="button" data-y="r4" aria-pressed="false">令和4年度</button><button type="button" data-y="r5" aria-pressed="false">令和5年度</button><button type="button" data-y="r6" aria-pressed="false">令和6年度</button><button type="button" data-y="r7" aria-pressed="true">令和7年度</button></div>
</div>
<div class="zrow zw">
<div class="seg"><button type="button" id="zplay">令和3年度から令和7年度までの動きを再生</button></div>
<div class="seg" role="group" aria-label="量的検証の点の範囲"><button type="button" id="zall" aria-pressed="true">全体</button><button type="button" id="zzoom" aria-pressed="false">量的検証の点7〜10点を拡大</button></div>
</div>
</div>
<div class="zw">
<div class="zmain">
<div class="zfigc">
<p class="sub">横は量的検証の点（①）、縦は質的検証の点（②〜⑤の点を足したもの）です。値は、令和7年度の報告書の「４．施策検証結果一覧」の表の、各年度の行の字です。</p>
<div class="zbox" id="figbox"><svg id="fig" role="group" aria-labelledby="zfig-t" aria-describedby="zdesc"></svg></div>
<p class="vh" id="zfig-t">量的検証と質的検証の図</p>
<p class="vh" id="zdesc"></p>
<div class="legend" aria-hidden="true">
<span><svg width="18" height="18"><circle cx="9" cy="9" r="7" fill="var(--portal-ai)" fill-opacity=".85"/></svg>丸：取り組み</span>
<span><svg width="26" height="26"><circle cx="13" cy="13" r="12" fill="var(--portal-ai)"/><text x="13" y="18" text-anchor="middle" fill="var(--portal-card)" font-size="14" font-weight="700">3</text></svg>数字：同じ位置の取り組みの数</span>
<span id="zleg-k" hidden><svg width="26" height="18"><rect x="2" y="2" width="22" height="14" fill="var(--portal-ai)" fill-opacity=".1" stroke="var(--portal-ai-ink)" stroke-width="2.5"/></svg>四角：選んだ区分の範囲（範囲の外の丸は薄く）</span>
<span><svg width="56" height="18"><path d="M4 14 L52 6" fill="none" stroke="var(--portal-ai-ink)" stroke-width="1.5"/><circle cx="4" cy="14" r="3.5" fill="var(--portal-ai-ink)"/><circle cx="52" cy="6" r="3.5" fill="var(--portal-ai-ink)"/><polygon points="34,9 22.9,15.7 21.3,6.3" fill="var(--portal-ai-ink)"/></svg>線と矢じり：選んだ取り組みの令和3〜7年度の動き</span>
</div>
</div>
<div class="zsel" id="zsel" aria-live="polite"></div>
</div>
<ul class="sub znotes">
<li>令和7年度の報告書には、令和3〜6年度の「KPIの達成度」（％）が載っていないため、横は量的検証の点（①。KPIの達成度を報告書の決まりで点にしたもの）にしています。</li>
<li>区切りの線は、報告書（令和7年度）の「２．検証方法」の区分の境目です（量的検証は量S 10〜9点、量A 8〜7点、量B 6〜5点、量C 4〜3点、量D 2〜0点。質的検証は質S 20〜17点、質A 16〜13点、質B 12〜9点、質C 8〜5点、質D 4〜1点）。</li>
<li>質的検証の点は、②〜⑤の点を、この図のために足したものです。</li>
<li>同じ位置の取り組みは、1つの丸にまとめ、丸の中に件数を書いています。絞り込んでいるときは、丸の大きさと数字は、絞り込みに当てはまる取り組みの数です。</li>
<li>令和7年度の報告書の一覧の表の{{ICHN}}つの行（{{ICHTXT}}）には、注があります。図の位置は令和7年度の報告書の値です。取り組みを選ぶと、右の欄に「注」が出ます。</li>
</ul>
</div>
<div class="zn">
<h3 id="h-n1">区分ごとの取り組みの数</h3>
<div id="n-tbl"></div>
<p class="sub">点と区分は、令和7年度の報告書の「４．施策検証結果一覧」の表の、選んだ年度の行の字です。</p>
<details class="hanid" id="n-hanid"><summary>区分の範囲を表示</summary><dl class="hani sub" id="n-hani"></dl></details>
<div class="nhead"><h3 id="h-n2">取り組みごとの点（令和3〜7年度）</h3>
<p class="nsel" role="status"><span id="n-sel-t"></span> <button type="button" class="more" id="n-all" hidden>すべて表示</button></p></div>
<div class="lsort"><label class="flabel" for="n-sort">並び順</label><select id="n-sort">
<option value="order">報告書の順</option>
<option value="low">令和7年度の量的検証の点が低い順</option>
<option value="qlow">令和7年度の質的検証の点が低い順</option>
</select></div>
<p class="sub nqnote">量的検証の点は①（0〜10点）、質的検証の点は②〜⑤の点の和（②〜⑤は各1〜5点）です。大きい点は、上で選んだ年度です。</p>
<div id="n-list"></div>
<p><button type="button" class="more" id="n-more" hidden></button></p>
</div>
</section>
'''

ZU_CSS = r'''
/* 図 */
.zctl{margin:0 0 var(--portal-sp2)}
.zrow{display:flex;flex-wrap:wrap;gap:var(--portal-sp1) var(--portal-sp2);align-items:center;margin:0 0 var(--portal-sp1)}
.zmain{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--portal-sp2)}
@media (min-width:768px){.zmain{grid-template-columns:minmax(0,1fr) 280px}.zsel{align-self:start}}
@media (min-width:960px){.zmain{grid-template-columns:minmax(0,1fr) 330px}}
.zbox{position:relative;padding:0;margin:0}
#fig{display:block;touch-action:manipulation;-webkit-tap-highlight-color:transparent;max-width:100%}
#fig text{font-family:var(--portal-font);font-size:14px}
#fig .yrlab{font-size:18px;font-weight:700;fill:var(--portal-muted)}
#fig .pt{cursor:pointer}
#fig .pt:focus,#fig .outbtn:focus{outline:none;box-shadow:none}
#fig .hit{fill:transparent;stroke:none}
#fig .pt:focus-visible .hit,#fig .outbtn:focus-visible rect{stroke:#000;stroke-width:3}
#fig .dot{fill:var(--portal-ai);fill-opacity:.85;stroke:var(--portal-card);stroke-width:1.5}
#fig .cnt{fill:var(--portal-card);font-weight:700}
#fig .dim{opacity:.22}
#fig .harr{fill:var(--portal-ai-ink);stroke:var(--portal-card);stroke-width:1}
#fig .zreg{fill:var(--portal-ai);fill-opacity:.1;stroke:var(--portal-ai-ink);stroke-width:2.5}
#fig .axon{font-weight:700;fill:var(--portal-ink)}
#fig .lab{fill:var(--portal-ai-ink);font-weight:700;stroke:var(--portal-card);stroke-width:5px;stroke-linejoin:round;paint-order:stroke}
#fig .laby{font-weight:400}
#fig .lead{stroke:var(--portal-muted);stroke-width:1}
#fig .outbtn{cursor:pointer}
#fig .outbtn rect{fill:var(--portal-card);stroke:var(--portal-ai);stroke-width:1}
#fig .outbtn text{fill:var(--portal-ai)}
.pop-t{font-weight:700;margin:var(--portal-sp1) 0 4px}
.popl{list-style:none;margin:0 0 var(--portal-sp1);padding:0}
.popl li{margin:0 0 4px}
.popi{display:block;width:100%;text-align:left;background:var(--portal-card);border:1px solid var(--portal-line);border-radius:4px;padding:4px var(--portal-sp1);min-height:40px;color:var(--portal-ai);cursor:pointer;line-height:1.5}
.popi:hover{background:var(--portal-bg)}
.popi[aria-current="true"]{border:2px solid var(--portal-ai-ink);font-weight:700}
.popi .sub{display:block}
.zsel #pop-x{margin:0}
.legend{font-size:var(--portal-fs-sub);color:var(--portal-muted);display:flex;flex-wrap:wrap;gap:4px var(--portal-sp3);margin:var(--portal-sp1) 0 0;align-items:center}
.legend span{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.legend span[hidden]{display:none}
.legend svg{flex:none}
.zsel{background:var(--portal-bg);border-left:4px solid var(--portal-ai);padding:var(--portal-sp1) var(--portal-sp2) var(--portal-sp2)}
.zsel h3{font-size:var(--portal-fs-h1);margin:var(--portal-sp1) 0 4px}
.zsel .meta{font-size:var(--portal-fs-sub);margin:0 0 var(--portal-sp1)}
.zsel .meta p{margin:0}
.zsel table{width:100%;border-collapse:collapse;font-size:var(--portal-fs-sub);margin:0 0 var(--portal-sp1)}
.zsel caption{text-align:left;font-weight:700;padding:var(--portal-sp1) 0 4px}
.zsel th,.zsel td{border-bottom:1px solid var(--portal-line);padding:4px 4px;text-align:left;vertical-align:top}
.zsel tbody th{white-space:nowrap}
.zsel .t2 tbody th{white-space:normal}
.zsel thead th{color:var(--portal-muted);font-weight:400}
.zsel td{white-space:nowrap}
.zsel tbody th{font-weight:400}
.zsel tr.cur th,.zsel tr.cur td{font-weight:700}
.zsel tr.cur th{border-left:4px solid var(--portal-ai-ink)}
.zsel .note{font-size:var(--portal-fs-sub);color:var(--portal-muted);margin:0 0 var(--portal-sp1)}
.zsel .empty{font-size:var(--portal-fs-sub);color:var(--portal-muted);margin:var(--portal-sp1) 0 0}
.zsel .btns{display:flex;flex-wrap:wrap;gap:var(--portal-sp1)}
.zsel .btns .more{margin:0}
.znotes{margin:var(--portal-sp2) 0 0;padding-left:1.2em}
.fnote{margin:4px 0 0}
.figgo-p{margin:0 0 var(--portal-sp1)}
.figgo-n{display:none}
@media (max-width:767px){.figgo-w{display:none}.figgo-n{display:inline}}
/* 幅で見せ方を替える：768px 以上は図（.zw）、767px 以下は表と線（.zn） */
@media (max-width:767px){.zw{display:none!important}}
@media (min-width:768px){.zn{display:none!important}}
/* 区分ごとの取り組みの数 */
.zn h3{margin-top:var(--portal-sp2)}
table.nt{border-collapse:collapse;margin:0 0 var(--portal-sp1);table-layout:fixed;width:100%;max-width:340px}
.nt caption{text-align:left;font-size:var(--portal-fs-sub);color:var(--portal-muted);padding:0 0 4px}
.nt th,.nt td{border:1px solid var(--portal-line);text-align:center;padding:0;height:48px}
.nt thead th{font-weight:700;font-size:var(--portal-fs-sub)}
.nt tbody th{font-weight:700;font-size:var(--portal-fs-sub)}
.nt td.corner{border:0}
.ncell{display:block;width:100%;min-width:44px;min-height:46px;margin:0;padding:0;background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);border-radius:0;font-weight:700;cursor:pointer;text-decoration:none}
.ncell[aria-pressed="true"]{border:4px solid var(--portal-ai-ink);color:var(--portal-ai-ink);background:var(--portal-bg)}
details.hanid{margin:0 0 var(--portal-sp1)}
details.hanid summary{cursor:pointer;color:var(--portal-ink);min-height:40px;display:list-item;padding:8px 0 0}
details.hanid dl.hani{margin:var(--portal-sp1) 0 0}
dl.hani{display:grid;grid-template-columns:auto 1fr;gap:0 var(--portal-sp2);margin:0 0 var(--portal-sp1)}
dl.hani dt{margin:0;font-weight:700;color:var(--portal-ink)}
dl.hani dd{margin:0}
/* 取り組みごとの点 */
.nhead{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 var(--portal-sp2);margin:var(--portal-sp3) 0 var(--portal-sp1)}
.nhead h3{margin:0}
.nsel{margin:0;font-weight:700}
.nsel .more{margin:0 0 0 4px}
.ncard{border-top:1px solid var(--portal-line);padding:var(--portal-sp2) 0}
.ncard h4{border:0;margin:0 0 var(--portal-sp1);padding:0;font-size:var(--portal-fs)}
.ncard h4 a{font-weight:700}
'''

ZU_JS = r'''
/* 図：量的検証と質的検証 */
(function(){
var NS="http://www.w3.org/2000/svg";
var svg=document.getElementById("fig"),box=document.getElementById("figbox"),selBox=document.getElementById("zsel");
var RM=window.matchMedia("(prefers-reduced-motion: reduce)");
var HEAD=["①ＫＰＩ","②施策 取り組み状況","③施策 今後の取り組み","④基本目標等 取り組み状況","⑤基本目標等 今後の取り組み"];
var F={year:"r7",zoom:false,xlo:-0.5,sel:null,anim:null,zt:false,pop:null,play:null,cell:null,pl:null,playId:0,spd:1};
var XHI=10.5,YLO=-0.5,YHI=20.5,ZLO=6.5;
/* 区分の境目：報告書の区分の範囲（D.ryo_hani・D.shitsu_hani）の、隣りあう区分の点の間 */
function bounds(h){var a=h.map(function(r){return [r[1],r[2],r[0]];}).sort(function(p,q){return p[0]-q[0];}),b=[];
  for(var i=1;i<a.length;i++)b.push((a[i-1][1]+a[i][0])/2);return {b:b,a:a};}
var RB=bounds(D.ryo_hani),QB=bounds(D.shitsu_hani);
var W,H,X0,X1,Y0,Y1;
function geom(){
  W=Math.max(260,Math.floor(box.clientWidth));H=W<560?520:560;
  X0=48;X1=W-16;Y0=34;Y1=H-62;
  svg.setAttribute("viewBox","0 0 "+W+" "+H);svg.setAttribute("width",W);svg.setAttribute("height",H);}
function sx(v){return X0+(X1-X0)*(v-F.xlo)/(XHI-F.xlo);}
function sy(q){return Y1-(Y1-Y0)*(q-YLO)/(YHI-YLO);}
/* 丸の大きさ：上下の点の間（1点）を超えない */
function rmax(){return Math.min(18,0.46*(Y1-Y0)/(YHI-YLO));}
function rad(n){return n<2?7:Math.min(rmax(),12+(n-2)*1.2);}
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function tx(p,a,s){var e=el("text",a,p);e.textContent=s;return e;}
function pq(p){return "量的検証の点"+p.x+"・質的検証の点"+p.q;}

/* 同じ位置の取り組みを1つの丸にまとめる */
var GR={};
function groups(y){if(GR[y])return GR[y];var m={},a=[];
  T.forEach(function(t){var p=t.pos[y];var k=p.x+"|"+p.q;
    if(!m[k]){m[k]={key:y+"|"+k,x:p.x,q:p.q,its:[]};a.push(m[k]);}m[k].its.push(t);});
  a.sort(function(p,q){return p.x-q.x||q.q-p.q;});
  return GR[y]=a;}
function inRange(g){return !(F.zoom&&!F.zt&&g.x<ZLO);}
function shownGroups(){return groups(F.year).filter(inRange);}
/* 選んだ区分（量・質の組）。領域は、区分の境目の線と図の枠で囲まれた四角。図の範囲の外なら null */
function inSel(p){return !!F.cell&&p.ryo===F.cell[0]&&p.qk===F.cell[1];}
function cellRect(c){
  var i=RB.a.map(function(r){return r[2];}).indexOf(c[0]),j=QB.a.map(function(r){return r[2];}).indexOf(c[1]);if(i<0||j<0)return null;
  var a=i?RB.b[i-1]:F.xlo,b=i<RB.b.length?RB.b[i]:XHI,qa=j?QB.b[j-1]:YLO,qb=j<QB.b.length?QB.b[j]:YHI;
  a=Math.max(a,F.xlo);if(b<=a+.001)return null;
  return [sx(a),sy(qb),sx(b)-sx(a),sy(qa)-sy(qb)];}
function cellIts(c,y){return T.filter(function(t){return t.pos[y].ryo===c[0]&&t.pos[y].qk===c[1];});}
function groupOf(id,y){var g=null;groups(y||F.year).forEach(function(x){if(x.its.some(function(t){return t.id===id;}))g=x;});return g;}

/* 目立たせる（ページの頭の絞り込みの欄と同じ判定） */
function emph(t){return match(t);}
function anyE(){return filtering();}
/* 番号を出すのは検索のときと「検証結果が変わった取り組みだけ」のときで、当てはまる取り組みが LABMAX 件以下のとき（多いときは濃さだけ） */
var LABMAX=10;
function showLab(){return !!(st.chg||nkey(st.q))&&T.filter(emph).length<=LABMAX;}
/* 丸の大きさ：絞り込んでいるときは、当てはまる件数に合わせる。0件の丸は薄い小さい丸 */
function setR(gs,ae){gs.forEach(function(g){var m=g.its.filter(emph).length;g.m=m;g.r=rad(g.its.length);g.re=ae?(m?rad(m):4):g.r;});}

function gLabel(g,m,ae){
  var n=g.its.length,s=YJ[F.year]+"　"+pq(g)+"　";
  if(n===1)return s+g.its[0].id+"　"+g.its[0].name+(ae&&!m?"（絞り込みに当てはまりません）":"");
  return s+n+"件"+(ae?"（うち絞り込みに当てはまる取り組み "+m+"件）":"")+"：" +g.its.map(function(t){return t.id;}).join("、");}

/* 描く */
function draw(){
  var ae=document.activeElement,fk=ae&&svg.contains(ae)?ae.getAttribute("data-key"):null;
  geom();svg.textContent="";if(tipB&&!tipB.isConnected)hideTip();
  var pb=document.getElementById("zplay"),pt0=F.sel?"選んだ取り組みの令和3年度から令和7年度までの動きを再生":"令和3年度から令和7年度までの動きを再生";if(pb.textContent!==pt0)pb.textContent=pt0;
  var defs=el("defs",{},svg),cp=el("clipPath",{id:"figclip"},defs);
  el("rect",{x:X0-20,y:0,width:W-X0+20,height:Y1+20},cp);
  var bg=el("g",{"aria-hidden":"true"},svg);
  el("rect",{x:X0,y:Y0,width:X1-X0,height:Y1-Y0,fill:"none",stroke:"var(--portal-line)"},bg);
  RB.b.forEach(function(v){if(v>F.xlo+.01)el("line",{"class":"rb","data-v":v,x1:sx(v),x2:sx(v),y1:Y0,y2:Y1,stroke:"var(--portal-muted)","stroke-dasharray":"4 4"},bg);});
  QB.b.forEach(function(v){el("line",{"class":"qb","data-v":v,x1:X0,x2:X1,y1:sy(v),y2:sy(v),stroke:"var(--portal-muted)","stroke-dasharray":"4 4"},bg);});
  RB.a.forEach(function(r,i){var a=Math.max(i?RB.b[i-1]:F.xlo,F.xlo),b=i<RB.b.length?RB.b[i]:XHI;if(b-a<=0||sx(b)-sx(a)<24)return;
    tx(bg,{"class":"axr"+(F.cell&&F.cell[0]===r[2]?" axon":""),"data-r":r[2],x:(sx(a)+sx(b))/2,y:Y0-10,"text-anchor":"middle",fill:"var(--portal-muted)"},"量"+r[2]);});
  QB.a.forEach(function(r,i){var a=i?QB.b[i-1]:YLO,b=i<QB.b.length?QB.b[i]:YHI;
    tx(bg,{"class":"axq"+(F.cell&&F.cell[1]===r[2]?" axon":""),"data-q":r[2],x:X0+6,y:(sy(a)+sy(b))/2+5,fill:"var(--portal-muted)"},"質"+r[2]);});
  for(var v=Math.ceil(F.xlo);v<=10;v++){el("line",{"class":"xt","data-v":v,x1:sx(v),x2:sx(v),y1:Y1,y2:Y1+5,stroke:"var(--portal-muted)"},bg);
    tx(bg,{x:sx(v),y:Y1+22,"text-anchor":"middle",fill:"var(--portal-muted)"},v);}
  for(var q=0;q<=20;q++){el("line",{"class":"yt","data-q":q,x1:X0-5,x2:X0,y1:sy(q),y2:sy(q),stroke:"var(--portal-muted)"},bg);
    tx(bg,{x:X0-8,y:sy(q)+5,"text-anchor":"end",fill:"var(--portal-muted)"},q);}
  tx(bg,{x:(X0+X1)/2,y:H-10,"text-anchor":"middle",fill:"var(--portal-ink)"},"量的検証の点（①）");
  tx(bg,{"class":"yrlab",x:X1-8,y:Y0+24,"text-anchor":"end"},YJ[F.anim?F.anim.to:F.year]);
  if(F.cell){var rc=cellRect(F.cell);if(rc)el("rect",{"class":"zreg","data-r":F.cell[0],"data-q":F.cell[1],x:rc[0],y:rc[1],width:rc[2],height:rc[3]},el("g",{"aria-hidden":"true","pointer-events":"none","clip-path":"url(#figclip)"},svg));}
  var leg=document.getElementById("zleg-k");if(leg)leg.hidden=!F.cell;
  var gp=el("g",{"clip-path":"url(#figclip)"},svg);
  var gn=el("g",{"aria-hidden":"true","pointer-events":"none","clip-path":"url(#figclip)"},svg);
  var gl=el("g",{"aria-hidden":"true","pointer-events":"none","clip-path":"url(#figclip)"},svg);
  var ae2=anyE();
  if(F.anim){
    var A=F.anim;
    T.forEach(function(t){var p=t.pos[A.from],r=t.pos[A.to];
      var dim=(F.sel&&t.id!==F.sel)||(ae2&&!emph(t))||(!F.sel&&F.cell&&!inSel(r));
      el("circle",{"class":"dot"+(dim?" dim":""),cx:sx(p.x+(r.x-p.x)*A.e),cy:sy(p.q+(r.q-p.q)*A.e),r:7},gp);});
    if(F.sel){PLACED=[];OBST=[];var ts=BYID[F.sel],pf=ts.pos[A.from],pt2=ts.pos[A.to];selTrail(gl,null,{x:pf.x+(pt2.x-pf.x)*A.e,q:pf.q+(pt2.q-pf.q)*A.e});}
  }else{
    var fin=!F.zt,selG=null,nums=[];
    setR(groups(F.year),ae2);
    shownGroups().forEach(function(g){
      var n=g.its.length,m=g.m,hs=!!F.sel&&g.its.some(function(t){return t.id===F.sel;});
      if(hs)selG=g;
      var dim=(F.sel&&!hs)||(ae2&&m===0&&!hs)||(!F.sel&&F.cell&&!g.its.some(function(t){return inSel(t.pos[F.year]);}));
      var cx=sx(g.x),cy=sy(g.q);
      var a={"class":"pt"+(dim?" dim":""),"data-key":g.key,"data-rq":g.its[0].pos[F.year].ryo+g.its[0].pos[F.year].qk,"data-ids":g.its.map(function(t){return t.id;}).join(" "),"data-n":n};
      if(fin){a.tabindex="0";a.role="button";a["aria-label"]=gLabel(g,m,ae2);
        if(n>1){a["aria-controls"]="zsel";}else a["aria-pressed"]=hs?"true":"false";}
      var e=el("g",a,gp);
      el("circle",{"class":"hit",cx:cx,cy:cy,r:Math.max(g.re+4,10)},e);
      el("circle",{"class":"dot",cx:cx,cy:cy,r:g.re},e);
      if((ae2?m:n)>1)nums.push([cx,cy,ae2?m:n,dim]);
    });
    nums.forEach(function(z){tx(gn,{"class":"cnt"+(z[3]?" dim":""),x:z[0],y:z[1]+5,"text-anchor":"middle"},z[2]);});
    if(fin)overlay(gl,selG);
    if(F.zoom&&fin)outBtn();
  }
  if(fk){var f=svg.querySelector('[data-key="'+fk+'"]');if(f)f.focus({preventScroll:true});}
  desc();
}
/* 札：ほかの札と丸に重ならない所を探す（右・左・上・下、次に上下と左右にずらした所）。
   どこも重なるときは、重なりのいちばん小さい所（札どうしの重なりを重く数える） */
var PLACED=[],OBST=[];
function ovA(a,b){var w=Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x),h=Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y);return w>0&&h>0?w*h:0;}
function lab(g,x,y,s,r,cls){
  var e=tx(g,{"class":"lab"+(cls?" "+cls:""),x:0,y:0},s),bb=e.getBBox(),w=bb.width+4,h=bb.height,by=bb.y,G=3;
  var C=[[x+r+G,y-h/2],[x-r-G-w,y-h/2],[x-w/2,y-r-G-h],[x-w/2,y+r+G]];
  [1,-1,2,-2].forEach(function(k){C.push([x+r+G,y-h/2+k*h]);C.push([x-r-G-w,y-h/2+k*h]);});
  [1,-1].forEach(function(k){C.push([x-w/2+k*w/2,y-r-G-h]);C.push([x-w/2+k*w/2,y+r+G]);});
  /* 近くが込み合うときの、少し離れた所（斜めと、上下に字1つ分） */
  [[1,-1],[1,1],[-1,-1],[-1,1]].forEach(function(d){C.push([d[0]>0?x+r+G:x-r-G-w,d[1]>0?y+r+G:y-r-G-h]);});
  [1.6,2.4].forEach(function(f){C.push([x-w/2,y-r-G-h*f]);C.push([x-w/2,y+r+G+h*(f-1)]);C.push([x+r+G+h*(f-1),y-h/2]);C.push([x-r-G-w-h*(f-1),y-h/2]);});
  var best=null;
  for(var i=0;i<C.length;i++){var b={x:C[i][0],y:C[i][1],w:w,h:h};
    if(b.x<X0-20||b.x+b.w>W-2||b.y<0||b.y+b.h>Y1+16)continue;
    var c=0;PLACED.forEach(function(p){c+=40*ovA(b,p);});OBST.forEach(function(o){c+=o.k*ovA(b,o);});
    if(!best||c<best.c)best={b:b,c:c};if(c===0)break;}
  if(!best)best={b:{x:x+r+G,y:y-h/2,w:w,h:h}};
  e.setAttribute("x",best.b.x+2);e.setAttribute("y",best.b.y-by);
  /* 離れた所に置いた字は、印から細い線で結ぶ */
  var B=best.b,nx=Math.max(B.x,Math.min(x,B.x+B.w)),ny=Math.max(B.y,Math.min(y,B.y+B.h)),dd=Math.hypot(nx-x,ny-y);
  if(cls&&cls!=="labid"&&dd>r+G+6){var ln=el("line",{"class":"lead",x1:x+(nx-x)*r/dd,y1:y+(ny-y)*r/dd,x2:nx,y2:ny});g.insertBefore(ln,g.firstChild);}
  PLACED.push(best.b);}
/* 選んだ取り組みの道すじ。F.pl（選んだ取り組みの再生）のときは、令和3年度から F.pl.upto の年度まで。
   mv は動いている途中の位置（年度のあいだ）。線の途中に、進む向きの矢じりを付ける */
function arrowHead(gl,a,b){var dx=b[0]-a[0],dy=b[1]-a[1],L=Math.sqrt(dx*dx+dy*dy);if(L<24)return;
  var ux=dx/L,uy=dy/L,mx=(a[0]+b[0])/2,my=(a[1]+b[1])/2,s=6;
  el("polygon",{"class":"harr",points:(mx+ux*s)+","+(my+uy*s)+" "+(mx-ux*s-uy*s*.8)+","+(my-uy*s+ux*s*.8)+" "+(mx-ux*s+uy*s*.8)+","+(my-uy*s-ux*s*.8)},gl);}
function selTrail(gl,selG,mv){
  var t=BYID[F.sel],lim=F.pl?F.pl.upto:YS.length-1,ys=YS.slice(0,lim+1),curY=mv?null:F.year,cur=mv||t.pos[F.year];
  var P=ys.map(function(y){return [sx(t.pos[y].x),sy(t.pos[y].q)];});if(mv)P.push([sx(mv.x),sy(mv.q)]);
  var d="";P.forEach(function(p,i){d+=(i?"L":"M")+p[0]+" "+p[1]+" ";});
  el("path",{"class":"hist","data-n":ys.length,"data-ys":ys.join(" "),d:d,fill:"none",stroke:"var(--portal-ai-ink)","stroke-width":2},gl);
  for(var i=1;i<P.length;i++)arrowHead(gl,P[i-1],P[i]);
  var at={},order=[];ys.forEach(function(y){var k=t.pos[y].x+"|"+t.pos[y].q;if(!at[k]){at[k]=[];order.push(k);}at[k].push(y);});
  order.forEach(function(k){if(curY&&at[k].indexOf(curY)>=0)return;var p=t.pos[at[k][0]];
    el("circle",{"class":"hdot","data-ys":at[k].join(" "),cx:sx(p.x),cy:sy(p.q),r:5,fill:"var(--portal-card)",stroke:"var(--portal-ai-ink)","stroke-width":2.5},gl);});
  var r;
  if(!mv&&selG&&selG.its.length>1){r=selG.re+5;el("circle",{"class":"hcur",cx:sx(cur.x),cy:sy(cur.q),r:r,fill:"none",stroke:"var(--portal-ai-ink)","stroke-width":3},gl);}
  else{r=8;el("circle",{"class":"hcur",cx:sx(cur.x),cy:sy(cur.q),r:r,fill:"var(--portal-ai-ink)",stroke:"var(--portal-ai-ink)","stroke-width":2.5},gl);}
  /* 字の障り：道すじの線（6px ごとの点）、通った位置の印、いまの丸 */
  for(var q=1;q<P.length;q++){var a=P[q-1],b=P[q],n=Math.max(1,Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/6));
    for(var m=0;m<=n;m++){var px=a[0]+(b[0]-a[0])*m/n,py=a[1]+(b[1]-a[1])*m/n;OBST.push({x:px-3,y:py-3,w:6,h:6,k:4});}}
  order.forEach(function(k){var p=t.pos[at[k][0]];OBST.push({x:sx(p.x)-6,y:sy(p.q)-6,w:12,h:12,k:6});});
  OBST.push({x:sx(cur.x)-r,y:sy(cur.q)-r,w:2*r,h:2*r,k:6});
  /* 番号は、いまの丸の横に1か所だけ */
  if(inRange({x:cur.x}))lab(gl,sx(cur.x),sy(cur.q),t.id,r,"labid");
  order.forEach(function(k){var ys2=at[k],p=t.pos[ys2[0]];if(!inRange({x:p.x}))return;
    var c=!!curY&&ys2.indexOf(curY)>=0;lab(gl,sx(p.x),sy(p.q),yrs(ys2),c?r:6,c?"labc":"laby");});}
function overlay(gl,selG){
  PLACED=[];OBST=[];
  shownGroups().forEach(function(g){var cx=sx(g.x),cy=sy(g.q),re=g.re||g.r;OBST.push({x:cx-re,y:cy-re,w:2*re,h:2*re,k:g.its.some(emph)?3:1});});
  if(F.sel)selTrail(gl,selG,null);
  if(showLab()){
    shownGroups().forEach(function(g){var ms=g.its.filter(emph);if(!ms.length)return;
      if(F.sel&&ms.length===1&&ms[0].id===F.sel)return;
      lab(gl,sx(g.x),sy(g.q),ms.map(function(t){return t.id;}).join("・"),g.re);});
  }
}
function outItems(){return T.filter(function(t){return t.pos[F.year].x<ZLO;});}
function outBtn(){
  var o=outItems();if(!o.length)return;
  var ae=anyE(),m=o.filter(emph).length,s="量的検証の点6点以下 "+o.length+"件"+(ae?"（うち "+m+"件）":"");
  var g=el("g",{"class":"outbtn",tabindex:"0",role:"button","aria-controls":"zsel","data-key":"out","aria-label":"量的検証の点6点以下の取り組み "+o.length+"件"+(ae?"（うち絞り込みに当てはまる取り組み "+m+"件）":"")},svg);
  var w=s.length*14+8;
  el("rect",{x:X0-2,y:Y1+30,width:w,height:26,rx:4},g);
  tx(g,{x:X0+6,y:Y1+48},s);
}
function desc(){
  var gs=groups(F.year),big=gs.slice().sort(function(a,b){return b.its.length-a.its.length;})[0];
  var s=YJ[F.year]+"の位置。横は量的検証の点（"+(F.zoom?"7〜10点を拡大":"0〜10点")+"）、縦は質的検証の点（0〜20点）。40の取り組みを"+gs.length+"の丸にまとめています。いちばん多いのは、"+pq(big)+"の"+big.its.length+"件です。";
  if(F.zoom)s+="量的検証の点6点以下の取り組みは"+outItems().length+"件で、図の外です。";
  if(F.sel)s+="選んでいる取り組み："+F.sel+"　"+BYID[F.sel].name+"。令和3〜7年度の位置を線でつないでいます。";
  else if(F.cell)s+="選んだ区分："+cellHead()+"。図にその区分の範囲を示しています。";
  document.getElementById("zdesc").textContent=s;}

/* 動き */
var raf=null;
function tween(dur,step,done){
  if(raf){cancelAnimationFrame(raf.id);var d0=raf.done;raf=null;d0();}
  dur*=F.spd;if(RM.matches||!dur){step(1);done();return;}
  var t0=performance.now(),me={done:done};raf=me;
  function f(now){var p=Math.min(1,(now-t0)/dur),e=p<.5?2*p*p:1-Math.pow(-2*p+2,2)/2;step(e);
    if(p<1)me.id=requestAnimationFrame(f);else{raf=null;done();}}
  me.id=requestAnimationFrame(f);}
function setYear(y,anim,then){
  if(F.year===y&&!F.anim){syncBtns();if(then)then();return;}
  closePop(false);
  var from=F.year;F.year=y;syncBtns();nYear();
  if(!anim||RM.matches||MQ.matches){F.anim=null;draw();panel();if(then)then();return;}
  F.anim={from:from,to:y,e:0};if(F.sel)panel();
  tween(700,function(e){if(F.anim){F.anim.e=e;draw();}},function(){F.anim=null;draw();panel();if(then)then();});}
function stopPlay(){if(F.play){clearTimeout(F.play);F.play=null;}F.playId++;if(F.pl){F.pl=null;if(!F.anim)draw();}}
/* 何も選んでいないとき：全部の丸を令和3年度から順に動かす。
   取り組みを選んでいるとき：その取り組みの道すじを令和3年度から伸ばしていく（ほかの丸は薄いまま年度に合わせて動く）。
   動きを減らす設定のときは、選んでいなければ令和7年度へ、選んでいれば年度ごとに動かさずに切り替える */
function played(y){if(window.__zu&&window.__zu.onStep)window.__zu.onStep(y);}
function play(){
  stopPlay();var id=F.playId,sel=!!F.sel;
  if(RM.matches&&!sel){setYear("r7",false);return;}
  if(sel)F.pl={upto:0};
  setYear("r3",false);if(sel){draw();panel();}played("r3");var i=1;
  function next(){if(id!==F.playId)return;
    if(i>=YS.length){F.play=null;if(F.pl){F.pl=null;draw();}played("end");return;}
    F.play=setTimeout(function(){if(id!==F.playId)return;var y=YS[i];if(F.pl)F.pl.upto=i-1;
      setYear(y,!RM.matches,function(){if(id!==F.playId)return;if(F.pl){F.pl.upto=i;draw();}played(y);i++;next();});},(sel&&RM.matches?1200:450)*F.spd);}
  next();}
function setZoom(z,anim){
  if(F.zoom===z)return;closePop(false);stopPlay();
  F.zoom=z;syncBtns();var a=F.xlo,b=z?ZLO:-0.5;
  if(!anim||RM.matches){F.xlo=b;draw();return;}
  F.zt=true;
  tween(500,function(e){F.xlo=a+(b-a)*e;draw();},function(){F.xlo=b;F.zt=false;draw();});}
function syncBtns(){
  Array.prototype.forEach.call(document.querySelectorAll("#zyears button"),function(b){b.setAttribute("aria-pressed",b.getAttribute("data-y")===F.year?"true":"false");});
  document.getElementById("zall").setAttribute("aria-pressed",F.zoom?"false":"true");
  document.getElementById("zzoom").setAttribute("aria-pressed",F.zoom?"true":"false");}

/* 開く一覧：図を覆わないよう、選んだ取り組みの欄の場所に出す */
function openPop(its,title,g,keep){
  if(!keep)its=its.slice().sort(function(a,b){return a.idx-b.idx;});
  F.pop={key:g?g.key:"out",its:its,title:title};
  draw();panel();
  var b=selBox.querySelector(".popi");if(b)b.focus({preventScroll:true});
  var r=selBox.getBoundingClientRect();if(r.top<0||r.top>window.innerHeight-80){selBox.scrollIntoView({block:"nearest"});return;}
  /* 一覧の下が画面の外なら、押した丸が画面に残る範囲で、一覧の下まで見えるように送る */
  if(r.bottom>window.innerHeight){var lim=r.top-8,o=svg.querySelector('[data-key="'+F.pop.key+'"]');
    if(o)lim=Math.min(lim,o.getBoundingClientRect().top-8);
    var d=Math.min(r.bottom-window.innerHeight+8,lim);if(d>0)window.scrollBy(0,d);}}
function closePop(ret){
  if(!F.pop)return;var k=F.pop.key;F.pop=null;panel();
  var e=svg.querySelector('[data-key="'+k+'"]');if(e&&e.hasAttribute("aria-expanded"))e.setAttribute("aria-expanded","false");
  if(ret&&e)e.focus();}
function popHtml(){
  var h='<p class="pop-t" id="pop-t">'+esc(F.pop.title)+'</p><ul class="popl" aria-labelledby="pop-t">';
  F.pop.its.forEach(function(t){var p=t.pos[F.year];
    h+='<li><button type="button" class="popi" data-id="'+t.id+'"'+(F.sel===t.id?' aria-current="true"':'')+'>'+esc(t.id+"　"+t.name)+'<span class="sub">'+pq(p)+(anyE()&&!emph(t)?'・絞り込みに当てはまりません':'')+'</span></button></li>';});
  return h+'</ul><button type="button" class="more" id="pop-x">閉じる</button>';}
selBox.addEventListener("click",function(e){
  if(!F.pop)return;
  if(e.target.closest("#pop-x")){closePop(true);return;}
  var b=e.target.closest(".popi");if(!b)return;
  var k=F.pop.key;select(b.getAttribute("data-id"),true,k);});
selBox.addEventListener("keydown",function(e){
  if(!F.pop)return;
  if(e.key==="Escape"){e.preventDefault();closePop(true);return;}
  var bs=Array.prototype.slice.call(selBox.querySelectorAll("button")),i=bs.indexOf(document.activeElement);if(i<0)return;
  var j=null;if(e.key==="ArrowDown")j=(i+1)%bs.length;else if(e.key==="ArrowUp")j=(i-1+bs.length)%bs.length;
  else if(e.key==="Home")j=0;else if(e.key==="End")j=bs.length-1;
  if(j!=null){e.preventDefault();bs[j].focus();}});
document.addEventListener("keydown",function(e){if(e.key!=="Escape"||MQ.matches||!F.cell||F.pop||F.sel)return;
  var a=document.activeElement,zu=document.getElementById("zu");if(!(zu.contains(a)||a===document.body))return;
  e.preventDefault();var c0=F.cell;setCell(null,selBox.contains(a)||a===document.body?{r:c0[0],q:c0[1]}:null);});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&F.pop&&!selBox.contains(document.activeElement)&&svg.contains(document.activeElement))closePop(true);});

/* 選ぶ */
function select(id,keep,retKey){
  stopPlay();F.sel=(!keep&&F.sel===id)?null:id;
  closePop(false);draw();panel();
  var g=F.sel?groupOf(F.sel):null,e=null;
  if(g&&inRange(g))e=svg.querySelector('[data-key="'+g.key+'"]');
  if(!e&&retKey)e=svg.querySelector('[data-key="'+retKey+'"]');
  if(e)e.focus({preventScroll:true});}
function groupTitle(g){return pq(g)+"の取り組み（"+g.its.length+"件）";}
function activate(g){if(g.its.length===1)select(g.its[0].id,false);else openPop(g.its,groupTitle(g),g);}
function openOut(){var o=outItems();openPop(o,"量的検証の点6点以下の取り組み（"+o.length+"件）",null);}
function pt(e){var r=svg.getBoundingClientRect();return [(e.clientX-r.left)*W/r.width,(e.clientY-r.top)*H/r.height];}
function near(p,lim){var c=[];if(F.anim||F.zt)return c;
  shownGroups().forEach(function(g){var d=Math.sqrt(Math.pow(sx(g.x)-p[0],2)+Math.pow(sy(g.q)-p[1],2))-(g.re||g.r);if(d<=lim)c.push([d,g]);});
  c.sort(function(a,b){return a[0]-b[0];});return c;}
svg.addEventListener("click",function(e){
  if(F.anim||F.zt)return;
  if(e.target.closest&&e.target.closest(".outbtn")){openOut();return;}
  var c=near(pt(e),12);
  if(!c.length){closePop(false);return;}
  /* 押した所が、数字の入った丸（2件以上をまとめた丸）の押せる範囲の中なら、その丸の取り組みだけを出す */
  var inn=c.map(function(z){var re=z[1].re||z[1].r;return [z[0]+re,z[1],Math.max(re+4,10)];}).filter(function(z){return z[0]<=z[2];});
  inn.sort(function(a,b){return a[0]-b[0];});
  if(inn.length&&inn[0][1].its.length>1){activate(inn[0][1]);return;}
  /* 近くの丸をまとめるのは、1件の丸どうしが近いときだけ */
  var s1=c.filter(function(z){return z[1].its.length===1;});
  if(!s1.length){activate(c[0][1]);return;}
  if(s1.length===1){activate(s1[0][1]);return;}
  var its=[];s1.forEach(function(z){its=its.concat(z[1].its);});
  openPop(its,"押した所の近くの取り組み（"+its.length+"件。押した所に近い丸の順）",s1[0][1],true);});
svg.addEventListener("keydown",function(e){
  if(e.key!=="Enter"&&e.key!==" ")return;var t=e.target;
  if(t.classList&&t.classList.contains("outbtn")){e.preventDefault();openOut();return;}
  var k=t.getAttribute&&t.getAttribute("data-key");if(!k)return;e.preventDefault();
  var g=shownGroups().filter(function(x){return x.key===k;})[0];if(g)activate(g);});
/* 丸に重ねる・焦点を当てると、吹き出しで点と区分を出す（再生と拡大の動きの間は出さない） */
function hovText(g){var p=g.its[0].pos[F.year],v="量的検証 "+p.x+"点（量"+p.ryo+"）　質的検証 "+p.q+"点（質"+p.qk+"）";
  if(g.its.length===1)return g.its[0].id+"　"+g.its[0].name+"\n"+YJ[F.year]+"　"+v+"　検証結果 "+p.kekka;
  var a=[YJ[F.year]+"　同じ位置に"+g.its.length+"件",v];
  g.its.slice(0,5).forEach(function(t){a.push(t.id+"　"+t.name+"（検証結果 "+t.pos[F.year].kekka+"）");});
  if(g.its.length>5)a.push("ほか"+(g.its.length-5)+"件");
  return a.join("\n");}
function hovShow(g){if(!g||F.anim||F.zt){hovHide();return;}
  var e=svg.querySelector('[data-key="'+g.key+'"]');if(!e)return;if(tipB===e)return;
  var rc=svg.getBoundingClientRect(),k=rc.width/W,re=g.re||g.r,cx=rc.left+sx(g.x)*k,cy=rc.top+sy(g.q)*k;
  showTipAt(e,hovText(g),{left:cx,right:cx,bottom:cy+re*k});}
function hovHide(){if(tipB&&!pin&&(svg.contains(tipB)||!tipB.isConnected))hideTip();}
svg.addEventListener("pointermove",function(e){if(e.pointerType!=="mouse")return;var c=near(pt(e),4);if(c.length)hovShow(c[0][1]);else hovHide();});
svg.addEventListener("pointerleave",hovHide);
svg.addEventListener("focusin",function(e){var k=e.target.getAttribute&&e.target.getAttribute("data-key");
  var g=shownGroups().filter(function(x){return x.key===k;})[0];if(g&&e.target.matches(":focus-visible"))hovShow(g);});
svg.addEventListener("focusout",function(){hovHide();});

/* 何も選んでいないときの右の欄：その年度の区分ごとの取り組みの数（図と同じ年度） */
var ZEMPTY="grid";
function emptyPanel(){var y=F.year,h='<h3>'+YJ[y]+'</h3>';
  if(ZEMPTY==="list"){
    D.kubun.forEach(function(k){var its=T.filter(function(t){return t.pos[y].kekka===k[0];});if(!its.length)return;
      h+='<p class="zl-h">'+k[0]+'　'+esc(k[1])+'（'+its.length+'件）</p><ul class="zl">'+its.map(function(t){return '<li><button type="button" class="zl-b" data-id="'+t.id+'">'+esc(tname(t))+'</button></li>';}).join("")+'</ul>';});
    return h+'<p class="note">図の丸を選ぶと、ここに令和3〜7年度の値が出ます。</p>';}
  var R=["D","C","B","A","S"],Q=["S","A","B","C","D"],C=F.cell;
  h+='<table class="zg"><caption>量的検証と質的検証の区分ごとの取り組みの数</caption><thead><tr><td></td>'+R.map(function(r){return '<th scope="col"'+(C&&C[0]===r?' class="on"':'')+'>量'+r+'</th>';}).join("")+'</tr></thead><tbody>';
  Q.forEach(function(q){h+='<tr><th scope="row"'+(C&&C[1]===q?' class="on"':'')+'>質'+q+'</th>';R.forEach(function(r){var n=cellIts([r,q],y).length,on=!!C&&C[0]===r&&C[1]===q;
    h+='<td'+(on?' class="on"':'')+'>'+(n?'<button type="button" class="zg-b" data-r="'+r+'" data-q="'+q+'" aria-pressed="'+(on?"true":"false")+'" aria-label="量'+r+'・質'+q+' '+n+'件">'+n+'</button>':'<span class="vh">量'+r+'・質'+q+' 0件'+(on?'（選んでいます）':'')+'</span>')+'</td>';});h+='</tr>';});
  h+='</tbody></table>';
  if(C){var its=cellIts(C,y);
    h+='<p class="zc-h" id="zc-h">'+cellHead()+'</p>';
    if(its.length)h+='<ul class="zl" aria-labelledby="zc-h">'+its.map(function(t){return '<li><button type="button" class="zl-b" data-id="'+t.id+'">'+esc(tname(t))+'</button></li>';}).join("")+'</ul>';
    else h+='<p class="zc-0">この年度は0件です。</p>';
    if(F.zoom&&!cellRect(C))h+='<p class="sub">この区分は、量的検証の点7〜10点を拡大している図の範囲の外です。</p>';
    h+='<button type="button" class="more" id="zcx">選択を外す</button>';}
  h+='<p class="note">'+(C?'取り組みの名前か図の丸を押すと、ここに令和3〜7年度の値が出ます。':'数を押すと、その区分の取り組みが出て、図にその区分の範囲を示します。もう一度押すと外れます。図の丸を選ぶと、ここに令和3〜7年度の値が出ます。')+'区分は、令和7年度の報告書の一覧表の'+YJ[y]+'の行の字です。</p>';
  return h;}
function cellHead(){return "量"+F.cell[0]+"・質"+F.cell[1]+"（"+cellIts(F.cell,F.year).length+"件）";}
function setCell(c,focus){
  stopPlay();F.cell=c;closePop(false);draw();panel();
  if(focus){var f=c&&selBox.querySelector('.zg-b[data-r="'+c[0]+'"][data-q="'+c[1]+'"]');
    if(!f&&focus.r)f=selBox.querySelector('.zg-b[data-r="'+focus.r+'"][data-q="'+focus.q+'"]');
    if(f)f.focus({preventScroll:true});}}
selBox.addEventListener("click",function(e){
  var g=e.target.closest(".zg-b");if(g){var r=g.getAttribute("data-r"),q=g.getAttribute("data-q");
    setCell(F.cell&&F.cell[0]===r&&F.cell[1]===q?null:[r,q],{r:r,q:q});return;}
  if(e.target.closest("#zcx")){var c0=F.cell;setCell(null,{r:c0[0],q:c0[1]});return;}
  var z=e.target.closest(".zl-b");if(z){select(z.getAttribute("data-id"),true);}});
/* 選んだ取り組みの欄 */
function panel(){
  if(tipB&&selBox.contains(tipB))hideTip();
  if(F.pop){selBox.innerHTML=popHtml();return;}
  if(!F.sel){selBox.innerHTML=emptyPanel();return;}
  var t=BYID[F.sel],y=F.year,p=t.pos[y];
  var h='<h3>'+esc(tname(t))+'</h3><div class="meta"><p>基本目標'+t.kihon_no+'：'+esc(D.kihon[t.kihon_no])+'</p><p>担当部署：<span class="genten">'+t.tantou.map(esc).join("、")+'</span></p></div>';
  h+='<table><caption>令和3〜7年度の位置</caption><thead><tr><th scope="col">年度</th><th scope="col">量的検証の点</th><th scope="col">質的検証の点</th><th scope="col">検証結果</th></tr></thead><tbody>';
  YS.forEach(function(z){var q=t.pos[z],c=z===y;
    h+='<tr'+(c?' class="cur"':'')+'><th scope="row">'+YJ[z]+(c?'<span class="vh">（図の年度）</span>':'')+'</th><td>'+q.x+' 量'+q.ryo+'</td><td>'+q.q+' 質'+q.qk+'</td><td>'+kekkaCell(t,z)+'</td></tr>';});
  h+='</tbody></table><p class="note">太字の行は、図に出している年度です。値は、令和7年度の報告書の「４．施策検証結果一覧」の表の字です。'+(Object.keys(t.inote).length?'「注」は、ほかの報告書に別の字が書かれている行です。':'')+'</p>';
  h+='<table class="t2"><caption>'+YJ[y]+'の点の内訳</caption><tbody>';
  function row(l,v){h+='<tr><th scope="row">'+l+'</th><td>'+esc(v)+(arguments[2]||"")+'</td></tr>';}
  for(var n=0;n<5;n++)row(HEAD[n],String(p.v[n]));
  row("合計",String(p.v[5]));
  row("質的検証の点（②〜⑤の和。この図のために足した数）",p.q+"　質"+p.qk);
  row("検証結果",p.kekka,t.inote[y]?dm(ichTip(t.inote[y])):"");
  if(y==="r7")row("<q>KPIの達成度</q>（施策検証シートの字）",t.tasseido7);
  h+='</tbody></table>';
  h+='<div class="btns"><button type="button" class="more navbtn" id="zgolist">取り組みのタブで、この取り組みを開く</button><button type="button" class="more" id="zclr">選択を解除</button></div>';
  selBox.innerHTML=h;
  document.getElementById("zgolist").addEventListener("click",function(){goTo(F.sel,true);});
  document.getElementById("zclr").addEventListener("click",function(){var g=groupOf(F.sel);stopPlay();F.sel=null;draw();panel();var e=g&&svg.querySelector('[data-key="'+g.key+'"]');if(e)e.focus();});}

/* 幅768px未満：区分ごとの取り組みの数と、取り組みごとの点の線 */
var N={cell:null,sort:"order",more:false},NSHOW=10;
var RYO=["D","C","B","A","S"],QKS=["S","A","B","C","D"];
var nTbl=document.getElementById("n-tbl"),nList=document.getElementById("n-list"),nMore=document.getElementById("n-more"),nAll=document.getElementById("n-all");
var nSort=document.getElementById("n-sort");
document.getElementById("n-hani").innerHTML=D.hani.map(function(h){return '<dt>'+esc(h[0])+'</dt><dd>'+esc(h[1])+'</dd>';}).join("");
function yj(){return YJ[F.year];}
function inCell(t,c,y){var p=t.pos[y||F.year];return p.ryo===c.r&&p.qk===c.q;}
function cellCount(c){return T.filter(function(t){return emph(t)&&inCell(t,c);}).length;}
function cellName(c){return "量"+c.r+"・質"+c.q;}
function nItems(){return sortBy(T.filter(function(t){return emph(t)&&(!N.cell||inCell(t,N.cell));}),N.sort);}
function nTable(){
  var h='<table class="nt" aria-labelledby="h-n1"><caption>'+yj()+'</caption><thead><tr><td class="corner"></td>';
  RYO.forEach(function(r){h+='<th scope="col">量'+r+'</th>';});
  h+='</tr></thead><tbody>';
  QKS.forEach(function(q){h+='<tr><th scope="row">質'+q+'</th>';
    RYO.forEach(function(r){var c={r:r,q:q},n=cellCount(c),on=N.cell&&N.cell.r===r&&N.cell.q===q;
      h+='<td>'+(n?'<button type="button" class="ncell" data-r="'+r+'" data-q="'+q+'" aria-pressed="'+(on?"true":"false")+'" aria-label="'+cellName(c)+'（'+yj()+'）'+n+'件">'+n+'</button>':'<span class="vh">'+cellName(c)+' 0件</span>')+'</td>';});
    h+='</tr>';});
  nTbl.innerHTML=h+'</tbody></table>';}
function nCard(t){
  var h='<div class="ncard" id="n-'+t.id+'"><h4><a href="#t-'+t.id+'" data-goto="'+t.id+'">'+esc(t.id+"　"+t.name)+'</a></h4>';
  h+='<div class="y5m"><p class="nl">量的検証の点（①）</p><div class="sp" data-k="x" data-id="'+t.id+'"></div><p class="nl">質的検証の点（②〜⑤の和）</p><div class="sp" data-k="q" data-id="'+t.id+'"></div>'+kekkaLine(t)+'</div>';
  return h+'</div>';}
function nRender(){
  if(!MQ.matches)return;
  if(N.cell&&!cellCount(N.cell))N.cell=null;
  nTable();
  var v=nItems(),sh=N.more?v:v.slice(0,NSHOW);
  document.getElementById("n-sel-t").textContent=N.cell?cellName(N.cell)+"（"+yj()+"）"+v.length+"件":"";
  nAll.hidden=!N.cell;
  nList.innerHTML=sh.map(nCard).join("")||'<p class="sub">絞り込みに当てはまる取り組みはありません。</p>';
  var rest=v.length-sh.length;nMore.hidden=rest<=0;nMore.textContent="残り"+rest+"件を表示";
  spDraw(nList,F.year);}
function nYear(){if(MQ.matches)nRender();}
nTbl.addEventListener("click",function(e){var b=e.target.closest(".ncell");if(!b)return;
  var r=b.getAttribute("data-r"),q=b.getAttribute("data-q");
  N.cell=(N.cell&&N.cell.r===r&&N.cell.q===q)?null:{r:r,q:q};N.more=false;nRender();
  var f=nTbl.querySelector('.ncell[data-r="'+r+'"][data-q="'+q+'"]');if(f)f.focus();});
nAll.addEventListener("click",function(){var c=N.cell;N.cell=null;N.more=false;nRender();
  var f=c&&nTbl.querySelector('.ncell[data-r="'+c.r+'"][data-q="'+c.q+'"]');if(f)f.focus();});
nSort.addEventListener("change",function(){N.sort=nSort.value;N.more=false;nRender();});
nMore.addEventListener("click",function(){N.more=true;nRender();var c=nList.querySelectorAll(".ncard")[NSHOW];if(c)c.querySelector("a").focus();});
nList.addEventListener("click",function(e){var a=e.target.closest("a[data-goto]");if(!a)return;e.preventDefault();
  var id=a.getAttribute("data-goto");goTo(id,true);history.replaceState(null,"","#t-"+id);});

/* 操作 */
document.getElementById("zyears").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;stopPlay();setYear(b.getAttribute("data-y"),true);});
document.getElementById("zplay").addEventListener("click",play);
document.getElementById("zall").addEventListener("click",function(){setZoom(false,true);});
document.getElementById("zzoom").addEventListener("click",function(){setZoom(true,true);});
var lastW=0,rz;
window.addEventListener("resize",function(){clearTimeout(rz);rz=setTimeout(function(){
  if(MQ.matches){var w=nList.querySelector(".sp");if(w&&Math.floor(w.clientWidth)!==+nList.getAttribute("data-w"))spDraw(nList,F.year);return;}
  var w2=Math.floor(box.clientWidth);if(w2!==lastW){lastW=w2;draw();}},150);});
/* 幅が768pxをまたいだとき */
function onMQ(){if(MQ.matches){nRender();}else{lastW=Math.floor(box.clientWidth);draw();panel();}}
if(MQ.addEventListener)MQ.addEventListener("change",onMQ);else MQ.addListener(onMQ);
window.__zuRedraw=function(){if(MQ.matches){nRender();return;}lastW=Math.floor(box.clientWidth);if(!F.anim&&!F.zt)draw();panel();};
window.__zuSync=function(){if(!F.anim&&!F.zt)draw();if(F.pop)panel();nRender();};
window.__zuShow=function(id){
  if(!BYID[id])return;
  showTab("matome",false);
  if(MQ.matches){
    N.cell=null;var v=nItems();if(v.indexOf(BYID[id])>=NSHOW)N.more=true;nRender();
    var c=document.getElementById("n-"+id);if(c){c.scrollIntoView();c.querySelector("a").focus({preventScroll:true});}
    return;}
  if(F.zoom&&BYID[id].pos[F.year].x<ZLO)setZoom(false,false);
  stopPlay();F.sel=id;F.pop=null;draw();panel();
  document.getElementById("zu").scrollIntoView();
  var g=groupOf(id),e=g&&svg.querySelector('[data-key="'+g.key+'"]');if(e)e.focus({preventScroll:true});};
window.__zu={play:play,stopPlay:stopPlay,F:F,groups:groups,sx:sx,sy:sy,N:N,MQ:MQ,rad:rad,setYear:setYear,setZoom:setZoom,setCell:setCell,cellRect:cellRect,RB:RB,QB:QB,geo:function(){return {X0:X0,X1:X1,Y0:Y0,Y1:Y1};}};
syncBtns();panel();lastW=Math.floor(box.clientWidth);draw();nRender();
})();
'''

# ---- 位置づけ・年表・年度ごとの検証の部品（index.html に差し込む） ----

NEN_CSS = r'''
/* 別の画面（タブ）へ移るリンクの右向きの印 */
.navlink::after{content:"";display:inline-block;width:7px;height:7px;margin:0 4px 1px 6px;border-top:2px solid currentColor;border-right:2px solid currentColor;transform:rotate(45deg)}
/* 年度ごとの検証の数の表と文（2026-12-08） */
.nen-t thead th{padding:0}
.nen-yh{display:block;width:100%;text-align:left;background:var(--portal-card);border:0;border-bottom:3px solid transparent;padding:6px var(--portal-sp1);font:inherit;font-weight:700;color:var(--portal-ai);cursor:pointer;min-height:44px}
.nen-yh .sub{display:block;font-weight:400}
.nen-ys{display:block;font-size:var(--portal-fs-sub);font-weight:400;text-decoration:underline}
.nen-yh[aria-pressed="true"]{border-bottom-color:var(--portal-ai);color:var(--portal-ink);background:#E3EAF5}
.nen-yh[aria-pressed="true"] .nen-ys{text-decoration:none;font-weight:700}
.nen-t td.cur{background:#F2F6FB}
.pts{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:2px;margin:4px 0}
.pt1{display:flex;flex-direction:column;align-items:center;border:1px solid var(--portal-line);border-radius:3px;background:var(--portal-card);line-height:1.3;padding:1px 0;font-weight:700}
.ptm{font-size:var(--portal-fs-sub);font-weight:400;color:var(--portal-muted)}
.ptg{margin:0 0 4px;font-size:var(--portal-fs-sub)}
.emp1{margin:0;color:var(--portal-muted);font-size:var(--portal-fs-sub)}
.nb-top{font-size:var(--portal-fs-h3);margin:var(--portal-sp3) 0 var(--portal-sp1)}
.nb-top:focus{outline:none}
.nb-yseg{display:flex;flex-wrap:wrap;gap:var(--portal-sp1);margin:0 0 var(--portal-sp2)}
.nb-yseg .nen-y{min-height:40px;background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);border-radius:4px;padding:4px var(--portal-sp2);font:inherit;cursor:pointer}
.nb-yseg .nen-y[aria-pressed="true"]{background:var(--portal-ai);color:var(--portal-card);font-weight:700}
.nb{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:var(--portal-sp3);align-items:start}
.nb.nb1{grid-template-columns:minmax(0,42em)}
.nb-l,.nb-r{max-width:40em;background:var(--portal-card);border:1px solid var(--portal-line);border-radius:6px;padding:var(--portal-sp2)}
.nb-l{background:var(--portal-bg)}
.nb-h{font-size:var(--portal-fs-h1);margin:0 0 var(--portal-sp1);min-height:3em}
.nb-sp{height:calc(1.4em + var(--portal-sp2))}
.nb-d{font-size:var(--portal-fs);font-weight:700;margin:var(--portal-sp2) 0 var(--portal-sp1);padding-top:var(--portal-sp1);border-top:2px solid var(--portal-line)}
.nb-r .nb-h+.nb-d,.nb-r .nb-h+p+.nb-d{margin-top:0;padding-top:0;border-top:0}
.nb-s{font-weight:700;font-size:var(--portal-fs-sub);margin:var(--portal-sp1) 0 4px;color:var(--portal-muted)}
.nb ul{margin:0;padding-left:1.2em}
.nb li{margin:0 0 var(--portal-sp1);padding:0 0 var(--portal-sp1);border-bottom:1px solid var(--portal-line)}
.nb li:last-child{border-bottom:0}
.nb li::marker{color:var(--portal-ai)}
.nb-hoka{margin-top:var(--portal-sp2)}
.zsel h3{margin-top:0}
table.zg{border-collapse:collapse;width:100%;table-layout:fixed;margin:0 0 var(--portal-sp1)}
.zg caption{text-align:left;font-size:var(--portal-fs-sub);color:var(--portal-muted);padding:0 0 4px}
.zg th,.zg td{border:1px solid var(--portal-line);text-align:center;padding:0;height:40px;font-size:var(--portal-fs-sub);background:var(--portal-card)}
.zg thead td{border:0;background:none}
.zg th{font-weight:400}
.zg th.on{font-weight:700;background:var(--portal-bg);color:var(--portal-ink);box-shadow:inset 0 0 0 2px var(--portal-ai-ink)}
.zg td.on{background:var(--portal-bg);box-shadow:inset 0 0 0 3px var(--portal-ai-ink)}
.zg-b[aria-pressed="true"]{background:var(--portal-bg);border:3px solid var(--portal-ai-ink);color:var(--portal-ink)}
.zc-h{font-weight:700;margin:var(--portal-sp1) 0 4px}
.zc-0{margin:0 0 var(--portal-sp1)}
#zcx{margin:var(--portal-sp1) 0 0}
.zg-b{width:100%;min-height:38px;background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);font:inherit;font-weight:700;cursor:pointer;text-decoration:none}
.zl-h{font-weight:700;margin:var(--portal-sp1) 0 4px}
ul.zl{list-style:none;margin:0;padding:0}
.zl-b{display:block;width:100%;text-align:left;background:none;border:0;border-bottom:1px solid var(--portal-line);padding:4px 0;font:inherit;font-size:var(--portal-fs-sub);color:var(--portal-ai);cursor:pointer}
/* 年度ごとの検証：左の見出しの列と、同じ幅の5列 */
.nen-t col.nen-c0{width:9.5em}
.nen-t .nen-l{background:var(--portal-bg);font-weight:700;vertical-align:top}
.nen-t .nen-l .sub{display:block;font-weight:400}
.nen-t .nen-in{display:block}
.nen-t .nen-l2{font-weight:400;font-size:var(--portal-fs-sub);color:var(--portal-muted)}
.emp{font-weight:400;color:var(--portal-muted);font-size:var(--portal-fs-sub)}
.m-bv1{display:block;color:var(--portal-muted)}
.m-bv .emp{font-weight:400;color:var(--portal-muted);font-size:var(--portal-fs-sub)}
.nen-t dl.nv{margin:0}
.nen-t dl.nv>div{display:grid;grid-template-columns:auto 1fr;gap:4px;border-bottom:1px solid var(--portal-line);padding:2px 0;align-items:baseline}
.nen-t dl.nv dt{white-space:nowrap}
.nen-t dl.nv dd.emp{font-weight:400;color:var(--portal-muted);font-size:var(--portal-fs-sub)}
.nen-rq{font-size:var(--portal-fs-sub);font-weight:400;margin-left:var(--portal-sp1)}
.nen-t dl.nv>div:last-child{border-bottom:0}
.nen-t dl.nv dt{font-weight:400;color:var(--portal-muted);font-size:var(--portal-fs-sub);margin:0}
.nen-t dl.nv dd{margin:0;font-weight:700;text-align:right}
/* 幅の狭い画面の作り（PC とは別） */
.m-app{display:none}
@media (max-width:767px){
 main{display:none}
 .m-app{display:block;padding:0 0 var(--portal-sp3)}
 .m-h{font-size:var(--portal-fs-h3);line-height:1.4;margin:var(--portal-sp1) 0 var(--portal-sp1)}
 .m-h:focus{outline:none}
 .m-h:focus-visible{outline:none}
 .m-hs{display:block;font-size:var(--portal-fs);font-weight:400;margin:4px 0 0}
 .m-h3{font-size:var(--portal-fs-h1);margin:var(--portal-sp3) 0 var(--portal-sp1)}
 .m-h4{font-size:var(--portal-fs);font-weight:700;margin:var(--portal-sp1) 0 4px}
 .m-lead{margin:0 0 var(--portal-sp2)}
 .m-yseg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--portal-sp1);margin:0 0 var(--portal-sp2)}
 .m-yb{min-height:44px;background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);border-radius:4px;font:inherit;cursor:pointer;padding:2px 4px}
 .m-yb[aria-pressed="true"]{background:var(--portal-ai);color:var(--portal-card);font-weight:700}
 .m-cnt{display:flex;flex-wrap:wrap;gap:var(--portal-sp2);margin:0 0 4px}
 .m-cb{background:var(--portal-card);border:1px solid var(--portal-line);border-radius:6px;padding:var(--portal-sp1) var(--portal-sp2);min-width:7em}
 .m-ck{font-weight:700;font-size:var(--portal-fs-h1);margin-right:var(--portal-sp1)}
 .m-cn{font-size:var(--portal-fs-num);font-weight:800;line-height:1.2}
 .m-cl{display:block;font-size:var(--portal-fs-sub);color:var(--portal-muted)}
 .m-zero{margin:var(--portal-sp1) 0 4px;font-weight:700}
 .m-fold{display:block;width:100%;text-align:left;min-height:44px;background:var(--portal-card);border:1px solid var(--portal-line);border-radius:4px;padding:var(--portal-sp1) var(--portal-sp2) var(--portal-sp1) 34px;margin:var(--portal-sp1) 0 0;font:inherit;font-weight:700;color:var(--portal-ai);cursor:pointer;position:relative}
 .m-fold::before{content:"";position:absolute;left:14px;top:50%;width:8px;height:8px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:translateY(-70%) rotate(45deg)}
 .m-fold[aria-expanded="false"]::before{transform:translateY(-50%) rotate(-45deg)}
 #m-grid,#m-chu{padding:var(--portal-sp1) 0}
 .m-grid{border-collapse:collapse;width:100%;table-layout:fixed;margin:0 0 var(--portal-sp1)}
 .m-grid th,.m-grid td{border:1px solid var(--portal-line);text-align:center;padding:0;height:48px;font-size:var(--portal-fs-sub)}
 .m-gc{width:100%;min-height:46px;background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);font:inherit;font-weight:700;cursor:pointer;text-decoration:none}
 .m-gc[aria-pressed="true"]{border:4px solid var(--portal-ai-ink);background:var(--portal-bg);color:var(--portal-ink)}
 .m-grid th{font-weight:400}
 .m-grid th.on{font-weight:700;background:var(--portal-bg);color:var(--portal-ink);box-shadow:inset 0 0 0 2px var(--portal-ai-ink)}
 .m-grid td.on{background:var(--portal-bg);box-shadow:inset 0 0 0 4px var(--portal-ai-ink)}
 .m-gx{display:block;min-height:44px;margin:var(--portal-sp1) 0 0;background:var(--portal-card);border:1px solid var(--portal-ai);border-radius:4px;padding:4px var(--portal-sp2);font:inherit;color:var(--portal-ai);cursor:pointer}
 #m-q{width:100%;min-height:44px;border:1px solid var(--portal-muted);border-radius:4px;padding:4px var(--portal-sp1);font:inherit}
 .m-list{list-style:none;margin:var(--portal-sp1) 0 0;padding:0}
 .m-list li{margin:0}
 .m-row{display:flex;align-items:center;gap:var(--portal-sp1);min-height:48px;padding:var(--portal-sp1) 4px;border-bottom:1px solid var(--portal-line);color:var(--portal-ai);text-decoration:none}
 .m-rn{flex:1;min-width:0;text-decoration:underline;font-weight:700}
 .m-rd,.m-rs{display:block;font-size:var(--portal-fs-sub);color:var(--portal-muted);font-weight:400;text-decoration:none}
 .m-rs{color:var(--portal-ink)}
 .m-rk{flex:none;font-weight:700;font-size:var(--portal-fs-h1);color:var(--portal-ink);min-width:1.6em;text-align:center}
 .m-rc{flex:none;color:var(--portal-muted)}
 .m-back{min-height:44px;background:none;border:0;padding:0 0 0 18px;font:inherit;color:var(--portal-ai);text-decoration:underline;cursor:pointer;position:relative}
 .m-back::before{content:"";position:absolute;left:2px;top:50%;width:8px;height:8px;border-left:2px solid currentColor;border-bottom:2px solid currentColor;transform:translateY(-50%) rotate(45deg)}
 .m-dept{margin:0 0 var(--portal-sp1);color:var(--portal-muted);font-size:var(--portal-fs-sub)}
 .m-ynav{display:flex;align-items:center;justify-content:space-between;gap:var(--portal-sp1);margin:var(--portal-sp1) 0;padding:4px 0}
 .m-ynav button{min-height:44px;min-width:6.5em;background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);border-radius:4px;font:inherit;cursor:pointer}
 .m-ynav button:disabled{opacity:.4;cursor:default}
 .m-yn{margin:0;font-weight:700;font-size:var(--portal-fs-h1)}
 .m-res{background:var(--portal-card);border:1px solid var(--portal-line);border-radius:6px;padding:var(--portal-sp1) var(--portal-sp2)}
 .m-res p{margin:0 0 4px}
 .m-rl{margin-right:var(--portal-sp1)}
 .m-rv{font-size:var(--portal-fs-num);font-weight:800;margin-right:var(--portal-sp1)}
 .m-rq{margin-left:var(--portal-sp1);font-weight:700}
 .m-box{background:var(--portal-card);border:1px solid var(--portal-line);border-radius:6px;margin:0 0 var(--portal-sp1)}
 .m-bx{display:block;width:100%;text-align:left;background:none;border:0;padding:var(--portal-sp1) var(--portal-sp2) var(--portal-sp1) 34px;min-height:44px;font:inherit;color:var(--portal-ink);cursor:pointer;position:relative}
 .m-bx::before{content:"";position:absolute;left:14px;top:1.1em;width:8px;height:8px;border-right:2px solid var(--portal-ai);border-bottom:2px solid var(--portal-ai);transform:rotate(-45deg)}
 .m-bx[aria-expanded="true"]::before{transform:rotate(45deg)}
 .m-bn{display:block;font-weight:700;color:var(--portal-ink)}
 .m-bv{display:block}
 .m-bnote{margin:0;padding:0 var(--portal-sp2) var(--portal-sp1) 34px;font-size:var(--portal-fs-sub)}
 .m-bd{padding:0 var(--portal-sp2) var(--portal-sp2)}
 .m-5 th,.m-5 td{text-align:right;font-size:var(--portal-fs-sub);padding:4px}
 .m-5 th:first-child{text-align:left}
 .m-5 tr.cur th,.m-5 tr.cur td{font-weight:700}
 .m-5.hv tbody th,.m-5.hv tr.cur td{font-weight:400}
 .m-5.hv tr.hov th,.m-5.hv tr.hov td{font-weight:700}
 .m-5.hv tr.hov th{box-shadow:inset 4px 0 0 var(--portal-ai-ink)}
 .m-dan .m-danb{padding:var(--portal-sp1) 0 0}
 .m-danb ul{padding-left:1.2em;margin:0}
 .m-danb li{margin:0 0 var(--portal-sp1)}
 .m-nen{list-style:none;padding:0;margin:0}
 .m-nen li{border-bottom:1px solid var(--portal-line);padding:var(--portal-sp1) 0}
 .m-nen p{margin:0}
 .m-nt{font-weight:700}
}
/* 取り組みの一覧の表（中に開く表に当たらないよう、子の結合子で書く） */
table.lt{border-collapse:collapse;table-layout:fixed;width:100%;margin:0 0 var(--portal-sp2)}
table.lt>colgroup>col.lc0{width:40%}
table.lt>thead>tr>th{font-size:var(--portal-fs-sub);color:var(--portal-muted);font-weight:400;text-align:center;border-bottom:1px solid var(--portal-ink);padding:2px 4px}
table.lt>thead>tr>th:first-child{text-align:left}
table.lt>tbody>tr.lrow>th,table.lt>tbody>tr.lrow>td{border-bottom:1px solid var(--portal-line);padding:6px 4px;vertical-align:top;cursor:pointer}
table.lt>tbody>tr.lrow>th{text-align:left;font-weight:400}
table.lt>tbody>tr.lrow>td{text-align:center;white-space:nowrap}
table.lt>tbody>tr.lrow:hover{background:var(--portal-card)}
.lrow .tbtn{font-size:var(--portal-fs);padding-left:20px}
.lrow .ltan{display:block;margin:0 0 0 20px;font-size:var(--portal-fs-sub);color:var(--portal-muted)}
.lrow .lk{font-weight:700}
.lrow .lq{display:block;font-size:var(--portal-fs-sub);color:var(--portal-muted);letter-spacing:0}
.lrow .dm{margin-left:2px}
table.lt>tbody>tr.prow>td{padding:0 0 var(--portal-sp2)}
table.lt>tbody>tr.prow[hidden]{display:none}
@media (max-width:767px){
 table.lt,table.lt>tbody,table.lt>tbody>tr,table.lt>tbody>tr>th,table.lt>tbody>tr>td{display:block;width:100%}
 table.lt>thead,table.lt>colgroup{display:none}
 table.lt>tbody>tr.lrow{border-bottom:1px solid var(--portal-line);padding:6px 0}
 table.lt>tbody>tr.lrow>th,table.lt>tbody>tr.lrow>td{border:0;padding:0}
 table.lt>tbody>tr.lrow>td{display:inline-block;width:auto;margin:2px 10px 0 0;text-align:left}
 table.lt>tbody>tr.lrow>td::before{content:attr(data-y) " ";color:var(--portal-muted);font-size:var(--portal-fs-sub)}
 .lrow .lq{display:none}
 table.lt>tbody>tr.prow[hidden]{display:none}
}
/* 注の一覧 */
.chu-sec summary{cursor:pointer;font-weight:700;font-size:var(--portal-fs-h1);color:var(--portal-ink);min-height:44px}
.chul{padding-left:1.6em;margin:var(--portal-sp1) 0 var(--portal-sp2)}
.chul li{margin:0 0 var(--portal-sp1);overflow-wrap:anywhere}
details.kai{margin:var(--portal-sp2) 0;border-top:1px solid var(--portal-line);padding-top:var(--portal-sp1)}
details.kai>summary{cursor:pointer;color:var(--portal-ai);min-height:44px;display:list-item}
details.kai>summary h3{display:inline;font-size:var(--portal-fs-h1);color:var(--portal-ink);margin:0}
/* ページのタブ */
.ttabs{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 var(--portal-sp3);border-bottom:1px solid var(--portal-line);position:sticky;top:0;background:var(--portal-bg);z-index:5}
.ttab{appearance:none;border:0;background:none;cursor:pointer;font:inherit;font-size:var(--portal-fs);font-weight:700;color:var(--portal-muted);padding:10px var(--portal-sp2) 12px;border-radius:8px 8px 0 0;position:relative;min-height:44px}
.ttab:hover{color:var(--portal-ai)}
.ttab[aria-selected="true"]{color:var(--portal-ink)}
.ttab[aria-selected="true"]::after{content:"";position:absolute;left:10px;right:10px;bottom:-1px;height:3px;background:var(--portal-shu);border-radius:3px 3px 0 0}
.tpanel[hidden]{display:none}
.ichi-mini{margin:0 0 var(--portal-sp2)}
.tlink{background:none;border:0;padding:0;margin:0 0 0 4px;font:inherit;color:var(--portal-ai);text-decoration:underline;cursor:pointer}
@media (max-width:767px){.ttabs{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin:0 0 var(--portal-sp2)}.ttab{white-space:nowrap;padding:8px 10px 10px}}
@media print{.ttabs{position:static}}
/* 取り組みを開いた中の切り替え */
.srcl a{display:inline-block;margin:0 var(--portal-sp2) 0 0}
.stabs{display:flex;flex-wrap:wrap;gap:var(--portal-sp1);margin:var(--portal-sp2) 0 var(--portal-sp2);padding:0 0 var(--portal-sp1);border-bottom:1px solid var(--portal-line)}
.stab{background:var(--portal-card);color:var(--portal-ai);border:1px solid var(--portal-ai);border-radius:4px;padding:4px var(--portal-sp2);min-height:40px;cursor:pointer;font:inherit}
.stab[aria-selected="true"]{background:var(--portal-ai);color:var(--portal-card);font-weight:700}
.bunsel{display:flex;flex-wrap:wrap;gap:var(--portal-sp1) var(--portal-sp3);margin:var(--portal-sp1) 0;padding:var(--portal-sp1) var(--portal-sp2);background:var(--portal-card);border:1px solid var(--portal-line);border-radius:4px}
.bunsel label{display:flex;flex-direction:column;min-width:10em}
.bunsel select{width:auto}
/* 位置づけの図 */
.ichi-zu{margin:0 0 var(--portal-sp2);max-width:760px}
.iz-box{border:1px solid var(--portal-muted);border-radius:6px;padding:var(--portal-sp1) var(--portal-sp2) var(--portal-sp2);background:var(--portal-card)}
.iz-sogo{background:var(--portal-bg)}
.iz-senryaku{margin:var(--portal-sp1) 0 0 var(--portal-sp2);border:2px solid var(--portal-muted)}
.iz-kensho{margin:var(--portal-sp1) 0 0 var(--portal-sp2);border:3px solid var(--portal-ai)}
.iz-h{font-weight:700;margin:0}
.iz-s{font-size:var(--portal-fs-sub);margin:0 0 4px}
.iz-here{display:inline-block;margin-left:var(--portal-sp1);font-size:var(--portal-fs-sub);border:1px solid var(--portal-ink);border-radius:3px;padding:0 6px;line-height:1.6;vertical-align:1px}
.iz-steps{display:flex;flex-wrap:wrap;gap:4px 0;list-style:none;margin:4px 0 0;padding:0;counter-reset:st}
.iz-steps li{counter-increment:st;font-size:var(--portal-fs-sub);border:1px solid var(--portal-line);border-radius:4px;padding:2px 8px;margin:0 8px 0 0;position:relative;background:var(--portal-card)}
.iz-steps li::before{content:counter(st) ". "}

.ichi-kv{max-width:860px}
.ichi-links{margin:var(--portal-sp1) 0 0}
@media (max-width:767px){.iz-senryaku,.iz-kensho{margin-left:var(--portal-sp1)}.iz-box{padding:var(--portal-sp1)}}
/* 年表 */
.nenpyo{margin:var(--portal-sp2) 0 var(--portal-sp1)}
.np-in{position:relative;margin-left:5.5em}
.np-axis{position:relative;height:2em}
.np-yr{position:absolute;top:0;text-align:center;font-size:var(--portal-fs-sub);white-space:nowrap;color:var(--portal-muted);line-height:1.4}
.np-br{display:none}
.np-lane{position:relative;height:42px;border-top:1px solid var(--portal-line)}
.np-rep{border-bottom:1px solid var(--portal-line)}
.np-lab{position:absolute;left:-5.5em;width:5em;top:10px;font-size:var(--portal-fs-sub);font-weight:700}
.np-band{position:absolute;top:17px;height:8px;background:var(--portal-ai)}
.np-ext{background:repeating-linear-gradient(45deg,var(--portal-ai) 0 2px,var(--portal-card) 2px 5px);border:1px solid var(--portal-ai)}
.np-pt{position:absolute;top:7px;transform:translateX(-50%);width:28px;height:28px;border-radius:50%;font-size:var(--portal-fs-sub);font-weight:700;text-align:center;line-height:26px;z-index:1}
.np-plan .np-pt{background:var(--portal-ink);color:var(--portal-card);border:1px solid var(--portal-card)}
.np-rep .np-pt{background:var(--portal-card);color:var(--portal-ink);border:2px solid var(--portal-ink);border-radius:4px}
.np-ticks{position:absolute;left:0;right:0;top:0;bottom:0;pointer-events:none}
.np-tick{position:absolute;top:0;bottom:0;border-left:1px dashed var(--portal-line)}
.np-key{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:var(--portal-sp1) 0 var(--portal-sp2)}
.np-k1,.np-k2{display:inline-block;width:28px;height:8px;background:var(--portal-ai)}
.np-k2{background:repeating-linear-gradient(45deg,var(--portal-ai) 0 2px,var(--portal-card) 2px 5px);border:1px solid var(--portal-ai)}
.nptbl th.nw{white-space:nowrap}
@media (max-width:767px){.np-in{margin-left:4.5em}.np-lab{left:-4.5em;width:4.2em}.np-br{display:block}.np-axis{height:3em}.np-pt{width:24px;height:24px;line-height:22px;top:9px}}
/* 成果指標 */
.ist{margin:0 0 4px}
.chart .dmk{fill:none;stroke:var(--portal-ink);stroke-width:1.5;stroke-dasharray:3 2}
.chl{display:flex;align-items:center;gap:6px;margin:0 0 var(--portal-sp1)}
details.bv{margin:0 0 var(--portal-sp1)}
details.bv summary{cursor:pointer;color:var(--portal-ink);font-weight:700;min-height:44px;display:flex;align-items:center}
/* 年度ごとの検証 */
.nen-ctl,.nen-cury{display:none}
.nen-scroll{overflow-x:auto;margin:0 0 var(--portal-sp2);background:var(--portal-card)}
.nen-t{border-collapse:collapse;table-layout:fixed;width:100%;min-width:760px}
.nen-t th,.nen-t td{border:1px solid var(--portal-line);padding:6px var(--portal-sp1);vertical-align:top;text-align:left;overflow-wrap:anywhere}
.nen-t thead th{font-weight:700;background:var(--portal-card)}
.nen-t thead th .sub{display:block;font-weight:400}
.nen-t .nen-h th{background:var(--portal-bg);font-weight:700;padding:4px var(--portal-sp1)}
.nen-t .nen-h.kongo-prev th{border-top:2px solid var(--portal-ink)}
.nen-t ul{margin:0;padding-left:1.1em}
.nen-t li{margin:0 0 4px}
.nen-t p{margin:0 0 4px}
.nen-t .more{min-height:36px;margin:4px 0 0}
.nen-t dl{margin:0}
.nen-t dt{font-weight:700;margin:4px 0 0}
.nen-t dd{margin:0}
.nen-t details summary{cursor:pointer;color:var(--portal-ink)}
.nen-t h6{font-size:var(--portal-fs);margin:var(--portal-sp1) 0 2px}
.nen-kek{font-weight:700}
.nen-t tr.nen-closed{display:none!important}
.nen-fold{display:block;width:100%;text-align:left;background:none;border:0;padding:4px 0 4px 22px;margin:0;font:inherit;font-weight:700;color:var(--portal-ai);cursor:pointer;position:relative;min-height:32px;text-decoration:underline}
.nen-fold::before{content:"";position:absolute;left:4px;top:.75em;width:7px;height:7px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg)}
.nen-fold[aria-expanded="true"]::before{transform:rotate(45deg);top:.6em}
@media (max-width:767px){
 .nen-ctl{display:block;margin:0 0 var(--portal-sp1)}
 .nen-ctl .seg{margin:0 0 var(--portal-sp1)}
 .nen-ctl button:disabled{opacity:.45;cursor:default}
 .nen-cury{display:block;font-weight:700;margin:0 0 4px}
 .nen-scroll{overflow:visible;background:none}
 .nen-t,.nen-t tbody,.nen-t tr,.nen-t th,.nen-t td{display:block;width:100%;min-width:0}
 .nen-t thead{display:none}
 .nen-t td{display:none;border-top:0;background:var(--portal-card)}
 .nen-t td.cur{display:block}
}
/* ---- 見え方の直し（2026-12-08）：その場で開く所は「＋」「−」、別の画面へ移る所は右向きの山形 ---- */
.tbtn,.nen-fold,.m-fold,.m-bx{padding-left:36px!important;position:relative}
.tbtn::before,.nen-fold::before,.m-fold::before,.m-bx::before{content:"＋";position:absolute;left:6px;top:50%;transform:translateY(-50%);width:22px;height:22px;border:1.5px solid var(--portal-ai);border-radius:3px;display:flex;align-items:center;justify-content:center;font-size:var(--portal-fs-sub);font-weight:700;line-height:1;color:var(--portal-ai);background:var(--portal-card);box-sizing:border-box}
.tbtn[aria-expanded="true"]::before,.nen-fold[aria-expanded="true"]::before,.m-fold[aria-expanded="true"]::before,.m-bx[aria-expanded="true"]::before{content:"−";transform:translateY(-50%)}
.tbtn::before,.m-bx::before{top:4px;transform:none}
.tbtn[aria-expanded="true"]::before,.m-bx[aria-expanded="true"]::before{transform:none}
.m-fold[aria-expanded="false"]::before,.nen-fold[aria-expanded="false"]::before{transform:translateY(-50%)}
.nen-fold{text-decoration:none;color:var(--portal-ink)}

details.kai>summary,.chu-sec summary,details.bv>summary,details.hanid>summary,.nen-t details>summary{list-style:none;position:relative;padding-left:36px;display:block}
details.kai>summary::-webkit-details-marker,.chu-sec summary::-webkit-details-marker,details.bv>summary::-webkit-details-marker,details.hanid>summary::-webkit-details-marker,.nen-t details>summary::-webkit-details-marker{display:none}
details.kai>summary::before,.chu-sec summary::before,details.bv>summary::before,details.hanid>summary::before,.nen-t details>summary::before{content:"＋";position:absolute;left:6px;top:50%;transform:translateY(-50%);width:22px;height:22px;border:1.5px solid var(--portal-ai);border-radius:3px;display:flex;align-items:center;justify-content:center;font-size:var(--portal-fs-sub);font-weight:700;line-height:1;color:var(--portal-ai);background:var(--portal-card);box-sizing:border-box}
details.kai[open]>summary::before,.chu-sec details[open]>summary::before,details.bv[open]>summary::before,details.hanid[open]>summary::before,.nen-t details[open]>summary::before{content:"−"}
details.kai>summary{min-height:44px;display:flex;align-items:center}
.navbtn{position:relative;padding-right:32px!important}
.navbtn::after{content:"";position:absolute;right:12px;top:50%;width:8px;height:8px;border-top:2px solid currentColor;border-right:2px solid currentColor;transform:translateY(-50%) rotate(45deg)}
/* 取り組みの一覧の行（PC）：名前を押すとその場で開く */
.lrow .tbtn{color:var(--portal-ink);text-decoration:none;font-weight:700;display:flex;gap:var(--portal-sp1);align-items:flex-start;min-height:30px}

.lrow .tno{flex:none;width:3.2em;color:var(--portal-muted)}
.lrow .tnm{flex:1}
.lrow .ltan{margin-left:calc(36px + 3.2em + var(--portal-sp1))}
table.lt>tbody>tr.lrow>th,table.lt>tbody>tr.lrow>td{padding:10px 4px}
table.lt>tbody>tr.lrow.open>th,table.lt>tbody>tr.lrow.open>td{background:var(--portal-card);border-bottom-color:transparent}
table.lt>tbody>tr.lrow.open>th{box-shadow:inset 4px 0 0 var(--portal-ai)}
/* 項目（箇条書き）の区切り */
.nen-t li,.m-danb li,.cols li,.chul li{margin:0 0 var(--portal-sp1);padding:0 0 var(--portal-sp1);border-bottom:1px solid var(--portal-line)}
.nen-t li:last-child,.m-danb li:last-child,.cols li:last-child,.chul li:last-child{border-bottom:0;padding-bottom:0}
.nen-t li::marker,.m-danb li::marker,.cols li::marker{color:var(--portal-ai)}
.same{font-size:var(--portal-fs-sub);color:var(--portal-muted);margin-left:4px}
/* 成果指標の箱（PC） */
.ind{background:var(--portal-card);border:1px solid var(--portal-line);border-radius:6px;padding:var(--portal-sp2);margin:0 0 var(--portal-sp2)}
.ind h5{font-size:var(--portal-fs-h1);margin:0 0 var(--portal-sp1)}
.nen-t dt{font-weight:700;margin:var(--portal-sp1) 0 2px}
.nen-t dd.nv{margin:0 0 var(--portal-sp1);padding:0 0 var(--portal-sp1);border-bottom:1px solid var(--portal-line)}
.nen-t dd.nv>span{display:flex;justify-content:space-between;gap:var(--portal-sp1)}
.nl2{color:var(--portal-muted);font-size:var(--portal-fs-sub)}
@media (max-width:767px){
 /* 2つめ以降の画面：上の見出しを短く（見本） */
 body.m-sub .portal-page .portal-lead,body.m-sub .portal-page .portal-asof,body.m-sub .portal-page .portal-siblings,body.m-sub .portal-page .portal-area{display:none}
 body.m-sub .portal-page .portal-title{font-size:var(--portal-fs-h1)}
 body.m-sub .portal-page{padding-bottom:var(--portal-sp1)}
 .m-h{font-size:var(--portal-fs-h2);margin:var(--portal-sp2) 0 var(--portal-sp1)}
 .m-h3{font-size:var(--portal-fs-h3);margin:var(--portal-sp4) 0 var(--portal-sp1);padding-top:var(--portal-sp2);border-top:2px solid var(--portal-line)}
 .m-crumb ol{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;align-items:center}
 .m-crumb li{display:flex;align-items:center}
 .m-crumb li+li::before{content:"／";color:var(--portal-muted);margin:0 6px}
 .m-cb2{min-height:44px;background:none;border:0;padding:0;font:inherit;color:var(--portal-ai);text-decoration:underline;cursor:pointer}
 .m-crumb [aria-current]{font-weight:700}
 .m-back{display:inline-flex;align-items:center;min-height:44px;background:var(--portal-card);border:1px solid var(--portal-ai);border-radius:4px;padding:4px var(--portal-sp2) 4px 30px;text-decoration:none;margin:4px 0 0}
 .m-back::before{left:12px}
 /* 別の画面へ移る行：行の全体が押せる箱、右端に右向きの山形 */
 .m-list li{margin:0 0 var(--portal-sp1)}
 .m-row{background:var(--portal-card);border:1px solid var(--portal-line);border-radius:6px;padding:var(--portal-sp1) 36px var(--portal-sp1) var(--portal-sp2);position:relative;color:var(--portal-ink);text-decoration:none}
 .m-row::after{content:"";position:absolute;right:16px;top:50%;width:9px;height:9px;border-top:2px solid var(--portal-ai);border-right:2px solid var(--portal-ai);transform:translateY(-50%) rotate(45deg)}
 .m-row:hover{border-color:var(--portal-ai)}
 .m-rn{text-decoration:none;font-weight:700;color:var(--portal-ink)}
 .m-no{flex:none;width:3em;font-weight:700;color:var(--portal-muted)}
 /* 成果指標の箱（スマホ） */
 .m-box{margin:0 0 var(--portal-sp2)}
 .m-bn{font-size:var(--portal-fs);font-weight:700;color:var(--portal-ink);text-decoration:none;margin:0 0 var(--portal-sp1)}
 .m-bv{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--portal-sp1)}
 .m-bv>span{display:flex;flex-direction:column;font-weight:700}
 .m-bl{font-size:var(--portal-fs-sub);color:var(--portal-muted);font-weight:400}
 .m-bu{display:block;font-size:var(--portal-fs-sub);color:var(--portal-muted);margin-top:4px}
 .m-fold{color:var(--portal-ink)}
}
'''

M_JS = r'''
/* 幅の狭い画面：PC とは別の作り。1枚ずつ送る3段（初めの画面、基本目標、取り組み）と、位置づけと年表。
   段と取り組みと年度は URL の # に持つ（#m=home&y=r7、#m=k&k=3&y=r7、#m=t&id=3-6&y=r5、#m=ichi）。ブラウザの「戻る」で前の段に戻る */
(function(){
var app=document.getElementById("m-app");if(!app)return;
var M={m:"home",y:"r7",k:"",id:"",q:"",cell:null,boxes:{},dans:{},bun:false,grid:false,chu:false};
var KUB=["S","A","B","C","D"];
function parse(h){var o={};String(h||"").replace(/^#/,"").split("&").forEach(function(kv){var p=kv.split("=");if(p[0])o[p[0]]=decodeURIComponent(p[1]||"");});return o;}
function hashOf(o){var a=["m="+o.m];if(o.k)a.push("k="+o.k);if(o.id)a.push("id="+o.id);if(o.y)a.push("y="+o.y);return "#"+a.join("&");}
function fromHash(){var h=location.hash,o=parse(h),y=YS.indexOf(o.y)>=0?o.y:"r7";
  var tm=h.match(/^#t-(\d+-\d+)$/);
  if(tm&&BYID[tm[1]])return {m:"t",id:tm[1],y:"r7"};
  if(h==="#ichi")return {m:"ichi",y:"r7"};
  if(o.m==="t"&&BYID[o.id])return {m:"t",id:o.id,k:BYID[o.id].kihon_no,y:y};
  if(o.m==="k"&&D.kihon[o.k])return {m:"k",k:o.k,y:y};
  if(o.m==="ichi")return {m:"ichi",y:y};
  return {m:"home",y:y};}
function go(o,replace){var h=hashOf(o);if(replace)history.replaceState({m:1},"",h);else history.pushState({m:1},"",h);show(o,true);}
function back(o){/* 前の段がその画面なら、ブラウザの「戻る」と同じにする */
  if(history.state&&history.state.m&&history.state.from===hashOf(o)){history.back();return;}go(o);}
function kekka(t,y){return t.pos[y].kekka;}
function yseg(cls){return '<div class="m-yseg" role="group" aria-label="年度">'+YS.map(function(y){return '<button type="button" class="'+cls+'" data-y="'+y+'" aria-pressed="'+(y===M.y?"true":"false")+'">'+YJ[y]+'</button>';}).join("")+'</div>';}
function trow(t,y){return '<li><a class="m-row" href="'+hashOf({m:"t",id:t.id,y:y})+'" data-mt="'+t.id+'"><span class="m-no">'+esc(t.id)+'</span><span class="m-rn">'+esc(t.name)+'<span class="m-rd">'+t.tantou.map(esc).join("、")+'</span></span><span class="m-rk" aria-label="'+YJ[y]+'の検証結果 '+esc(kekka(t,y))+'">'+esc(kekka(t,y))+'</span></a></li>';}
/* 初めの画面 */
function home(){var y=M.y,c={};KUB.forEach(function(k){c[k]=0;});T.forEach(function(t){c[kekka(t,y)]++;});
  var h='<h2 class="m-h" tabindex="-1">'+YJ[y]+'の検証結果</h2>';
  h+='<p class="m-lead">総合戦略は、総合計画の取り組みのなかから人口減少、超高齢社会対策に特化した施策を取り出した計画で、取り組み40を毎年検証しています。</p>';
  h+=yseg("m-yb");
  var nz=KUB.filter(function(k){return c[k];}),z=KUB.filter(function(k){return !c[k];});
  h+='<div class="m-cnt">'+nz.map(function(k){var nm=D.kubun.filter(function(x){return x[0]===k;})[0][1];return '<div class="m-cb"><span class="m-ck">'+k+'</span><span class="m-cn">'+c[k]+'</span><span class="m-cl">'+esc(nm)+'</span></div>';}).join("")+'</div>';
  if(z.length)h+='<p class="m-zero">'+z.join("、")+' は 0</p>';
  h+='<p class="sub">令和7年度の報告書の一覧表の、'+YJ[y]+'の行の検証結果を数えたものです。</p>';
  var kw=document.querySelector(".portal-page .kisw");if(kw)h+='<nav class="m-kisw" aria-label="総合戦略の期">'+kw.outerHTML+'</nav>';
  h+='<button type="button" class="m-fold" id="m-grid-b" aria-expanded="'+(M.grid?"true":"false")+'" aria-controls="m-grid">量と質の区分ごとの数を見る</button><div id="m-grid"'+(M.grid?'':' hidden')+'>'+grid()+'</div>';
  h+='<h3 class="m-h3">取り組みを探す</h3><label class="vh" for="m-q">取り組みの名前か担当部署</label><input type="search" id="m-q" placeholder="取り組みの名前か担当部署" value="'+esc(M.q)+'"><ul class="m-list" id="m-qres" aria-live="polite">'+qres()+'</ul>';
  h+='<h3 class="m-h3">基本目標から選ぶ</h3><ul class="m-list">';
  Object.keys(D.kihon).sort().forEach(function(k){var n=T.filter(function(t){return t.kihon_no===k;}).length;
    h+='<li><a class="m-row" href="'+hashOf({m:"k",k:k,y:y})+'" data-mk="'+k+'"><span class="m-rn">基本目標'+k+'<span class="m-rs">'+esc(D.kihon[k])+'</span></span><span class="m-rc">'+n+'件</span></a></li>';});
  h+='<li><a class="m-row" href="#m=ichi" data-mi="1"><span class="m-rn">位置づけと年表</span></a></li></ul>';
  h+='<button type="button" class="m-fold" id="m-chu-b" aria-expanded="'+(M.chu?"true":"false")+'" aria-controls="m-chu">値についての注（'+CHU_N+'件）</button><div id="m-chu"'+(M.chu?'':' hidden')+'><p>令和7年度の報告書の値について、ほかの報告書や総合戦略に別の値が書かれている所です。総合戦略の改訂で改めた目標と、報告書に理由が書かれているもののほかは、値が改められた理由は報告書に書かれていません。</p><ol class="chul">'+CHU_HTML+'</ol></div>';
  return h;}
function grid(){var y=M.y,R=["D","C","B","A","S"],Q=["S","A","B","C","D"];
  var C=M.cell;
  var h='<table class="m-grid"><caption class="vh">'+YJ[y]+'の量と質の区分ごとの取り組みの数</caption><thead><tr><td></td>'+R.map(function(r){return '<th scope="col"'+(C&&C[0]===r?' class="on"':'')+'>量'+r+'</th>';}).join("")+'</tr></thead><tbody>';
  Q.forEach(function(q){h+='<tr><th scope="row"'+(C&&C[1]===q?' class="on"':'')+'>質'+q+'</th>';R.forEach(function(r){var n=T.filter(function(t){return t.pos[y].ryo===r&&t.pos[y].qk===q;}).length,on=!!C&&C[0]===r&&C[1]===q;
    h+='<td'+(on?' class="on"':'')+'>'+(n?'<button type="button" class="m-gc" data-r="'+r+'" data-q="'+q+'" aria-pressed="'+(on?"true":"false")+'" aria-label="量'+r+'・質'+q+' '+n+'件">'+n+'</button>':'<span class="vh">量'+r+'・質'+q+' 0件'+(on?'（選んでいます）':'')+'</span>')+'</td>';});h+='</tr>';});
  h+='</tbody></table>';
  if(C){var its=T.filter(function(t){return t.pos[y].ryo===C[0]&&t.pos[y].qk===C[1];});
    h+='<p class="m-h4" id="m-gh">量'+C[0]+'・質'+C[1]+'（'+its.length+'件）</p><p class="sub">'+YJ[y]+'の行の区分です。</p>'+(its.length?'<ul class="m-list" aria-labelledby="m-gh">'+its.map(function(t){return trow(t,y);}).join("")+'</ul>':'<p>この年度は0件です。</p>')+'<button type="button" class="m-gx">選択を外す</button>';}
  return h;}
function qres(){var q=nkey(M.q);if(!q)return "";
  var r=T.filter(function(t){return nkey(t.id+" "+t.name+" "+t.tantou.join(" ")).indexOf(q)>=0;});
  return r.length?r.map(function(t){return trow(t,M.y);}).join(""):'<li class="sub">当てはまる取り組みはありません</li>';}
/* いまの位置の道筋（それぞれ押して戻れる）と、戻るボタン */
function crumbs(a,backTo,backLabel){
  var h='<nav class="m-crumb" aria-label="いまの位置"><ol>'+a.map(function(c,i){var last=i===a.length-1;
    return '<li>'+(last?'<span aria-current="page">'+esc(c[0])+'</span>':'<button type="button" class="m-cb2" data-back="'+c[1]+'">'+esc(c[0])+'</button>')+'</li>';}).join("")+'</ol></nav>';
  return h+'<button type="button" class="m-back" data-back="'+backTo+'">'+esc(backLabel)+'</button>';}
/* 基本目標の画面 */
function kihon(){var k=M.k,y=M.y;
  var h=crumbs([["総合戦略の検証","home"],["基本目標"+k,""]],"home","初めの画面に戻る");
  h+='<h2 class="m-h" tabindex="-1">基本目標'+k+'<span class="m-hs">'+esc(D.kihon[k])+'</span></h2>';
  h+=yseg("m-yb")+'<p class="sub">右の字は、'+YJ[y]+'の検証結果です。</p><ul class="m-list">'+T.filter(function(t){return t.kihon_no===k;}).map(function(t){return trow(t,y);}).join("")+'</ul>';
  return h;}
/* 取り組みの画面 */
function pv(v){return v===""||v==null?'<span class="emp">空欄</span>':esc(v);}
function toriku(){var t=BYID[M.id],y=M.y,p=t.pos[y],i=YS.indexOf(y);
  var h=crumbs([["総合戦略の検証","home"],["基本目標"+t.kihon_no,"k"],[t.id,""]],"k","基本目標"+t.kihon_no+"に戻る");
  h+='<h2 class="m-h" tabindex="-1">'+esc(tname(t))+'</h2><p class="m-dept">'+t.tantou.map(esc).join("、")+'</p>';
  h+='<div class="m-ynav"><button type="button" class="m-yp"'+(i>0?'':' disabled')+' aria-label="前の年度'+(i>0?'（'+YJ[YS[i-1]]+'）':'')+'">前の年度</button><p class="m-yn" aria-live="polite">'+YJ[y]+'</p><button type="button" class="m-yx"'+(i<YS.length-1?'':' disabled')+' aria-label="次の年度'+(i<YS.length-1?'（'+YJ[YS[i+1]]+'）':'')+'">次の年度</button></div>';
  h+='<div class="m-res"><p><span class="m-rl">検証結果</span><span class="m-rv">'+esc(p.kekka)+'</span>'+(t.inote[y]?dm(ichTip(t.inote[y])):'')+'<span class="m-rq">量'+esc(p.ryo)+'・質'+esc(p.qk)+'</span></p>';
  h+='<p class="m-pts">①〜⑤ '+p.v.slice(0,5).join("・")+'、合計 '+p.v[5]+'</p><p class="sub">令和7年度の報告書の一覧表の、'+YJ[y]+'の行の字です。</p></div>';
  h+='<h3 class="m-h3">成果指標</h3>';
  t.shihyo.forEach(function(s,n){var r=s.rows.filter(function(x){return x.y===y;})[0],u=(s.rows.filter(function(x){return x.tani;})[0]||{}).tani||"",o=!!M.boxes[t.id+"|"+n];
    h+='<div class="m-box"><button type="button" class="m-bx" data-n="'+n+'" aria-expanded="'+o+'" aria-controls="m-bx-'+n+'"><span class="m-bn">'+esc(s.name)+'</span>'+(rowState(r)?'<span class="m-bv1">'+rowState(r)+'</span>':'<span class="m-bv"><span><span class="m-bl">目標</span>'+pv(r.mokuhyo)+'</span><span><span class="m-bl">実績</span>'+pv(r.jisseki)+'</span><span><span class="m-bl">達成率</span>'+pv(r.tasseiritsu)+'</span></span>')+(u&&!rowState(r)?'<span class="m-bu">単位：'+esc(u)+'</span>':'')+'</button>';
    var nt=Object.keys(D.colj).filter(function(c){return r.d&&r.d[c];});
    if(nt.length)h+='<p class="m-bnote">'+nt.map(function(c){return D.colj[c]+dm(noteTip(r.d[c]));}).join("　")+'</p>';
    h+='<div class="m-bd" id="m-bx-'+n+'"'+(o?'':' hidden')+'>';
    if(o){h+='<dl class="kv">'+(s.kijun?'<dt>基準値</dt><dd>'+esc(s.kijun.ji)+'（<q>'+esc(s.kijun.midashi)+'</q>）'+(s.kijun.d?dm(noteTip(s.kijun.d)):'')+'</dd>':'')+'<dt>最終の目標値</dt><dd>'+pv(s.goal.ji)+(s.goal.d?dm(noteTip(s.goal.d)):'')+'</dd></dl>';
      h+='<div class="chart m-chart" data-n="'+n+'"></div><table class="t m-5"><caption class="vh">'+esc(s.name)+'の令和3〜7年度の値（令和7年度の報告書）</caption><thead><tr><th scope="col">年度</th><th scope="col">目標</th><th scope="col">実績</th><th scope="col">達成率</th></tr></thead><tbody>'+
        s.rows.map(function(x){var stt=rowState(x);return '<tr'+(x.y===y?' class="cur"':'')+'><th scope="row">'+YJ[x.y]+'</th>'+(stt?'<td colspan="3" class="emp1">'+stt+rowNotes(x)+'</td>':'<td>'+cell(x,"mokuhyo")+'</td><td>'+cell(x,"jisseki")+'</td><td>'+cell(x,"tasseiritsu")+'</td>')+'</tr>';}).join("")+'</tbody></table>';}
    h+='</div></div>';});
  if(t.plan_only.length)h+=planOnlyHtml(t);
  h+='<h3 class="m-h3">'+YJ[y]+'の報告書の文</h3>';
  var pr=YS[i-1];
  var DANS=[];
  if(pr)DANS.push(["kp","前の年度（"+YJ[pr]+"）の報告書の今後の取り組み",function(){return listHtml((t.bun[pr].kongo||[]).map(function(x){return [x,0];}),"");}]);
  DANS.push(["jokyo","取り組み状況",function(){return nenList(t,y,"jokyo");}]);
  DANS.push(["seika",(y==="r3"||y==="r4")?"実施していること":"実施したことの成果や効果",function(){return nenList(t,y,"seika");}]);
  DANS.push(["dek","実施できていないこと・実施が困難なこと",function(){return t.matome[y]?'<p class="sub">原典では、見出し<q>'+esc(t.matome[y].join("」「"))+'</q>の下に、まとめて書かれています。</p>'+nenList(t,y,"dekiteinai"):'<h4 class="m-h4">実施できていないこと</h4>'+nenList(t,y,"dekiteinai")+'<h4 class="m-h4">実施が困難なこと</h4>'+nenList(t,y,"konnan");}]);
  DANS.push(["kongo","今後の取り組み",function(){return nenList(t,y,"kongo");}]);
  DANS.push(["hoka","このほかの欄",function(){return '<h4 class="m-h4">基本目標、基本的方向を踏まえて</h4>'+nenList(t,y,"fumaete")+'<h4 class="m-h4">今後の課題</h4>'+nenList(t,y,"kadai")+'<h4 class="m-h4">外部検証のコメント</h4>'+nenList(t,y,"comment");}]);
  (t.notes[y]||[]).forEach(function(x){h+='<p class="sub">'+esc(x)+'</p>';});
  DANS.forEach(function(d){var o=!!M.dans[d[0]];
    h+='<div class="m-dan"><button type="button" class="m-fold" data-dan="'+d[0]+'" aria-expanded="'+o+'" aria-controls="m-dan-'+d[0]+'">'+esc(d[1])+'</button><div class="m-danb" id="m-dan-'+d[0]+'"'+(o?'':' hidden')+'>'+(o?d[2]():'')+'</div></div>';});
  h+='<p class="sub">「前の年度と同じ文」は、前の年度の報告書の同じ欄に、同じ字の項目がある所です。</p>';
  h+='<h3 class="m-h3">もとの資料</h3><p>'+link(y,t)+'</p>';
  M.dfn=DANS;
  return h;}
/* 位置づけと年表 */
function ichi(){var h=crumbs([["総合戦略の検証","home"],["位置づけと年表",""]],"home","初めの画面に戻る")+'<h2 class="m-h" tabindex="-1">位置づけと年表</h2>';
  var kv=document.querySelector("#tp-ichi .ichi-kv"),sub=document.querySelector("#tp-ichi .ichi-kv + p.sub"),ln=document.querySelector("#tp-ichi .ichi-links");
  h+='<h3 class="m-h3">このページの位置づけ</h3>'+(kv?kv.outerHTML:"")+(sub?sub.outerHTML:"")+(ln?ln.outerHTML:"");
  h+='<h3 class="m-h3">年表（令和3〜8年度）</h3><ol class="m-nen">';
  Array.prototype.forEach.call(document.querySelectorAll("#tp-ichi .nptbl tbody tr"),function(tr){var c=tr.children;
    h+='<li><p class="m-nt">'+c[1].innerHTML+'</p><p>'+c[2].innerHTML+'</p><p class="sub">'+c[3].innerHTML+'</p></li>';});
  h+='</ol>'+KAI_HTML;
  return h;}
function render(focus){
  if(M.m==="t"&&!BYID[M.id])M.m="home";
  app.innerHTML=M.m==="k"?kihon():M.m==="t"?toriku():M.m==="ichi"?ichi():home();
  app.setAttribute("data-m",M.m);document.body.classList.toggle("m-sub",M.m!=="home");
  Array.prototype.forEach.call(app.querySelectorAll(".m-chart"),function(c){var t=BYID[M.id];drawOne(c,t.shihyo[+c.getAttribute("data-n")]);});
  if(focus){var h=app.querySelector(".m-h");if(h)h.focus({preventScroll:true});window.scrollTo(0,app.getBoundingClientRect().top+window.scrollY-8);}}
function show(o,focus){hideTip();var ch=o.m!==M.m||o.id!==M.id;M.m=o.m;M.y=o.y||M.y;M.k=o.k||(o.id&&BYID[o.id]?BYID[o.id].kihon_no:M.k);M.id=o.id||"";
  if(ch){M.boxes={};M.dans={};}render(focus);}
function setYear(y){M.y=y;var o={m:M.m,k:M.k,id:M.id,y:y};history.replaceState(history.state,"",hashOf(o));render(false);}
app.addEventListener("click",function(e){
  var a=e.target.closest("a[data-mt],a[data-mk],a[data-mi],a[data-goto]");
  if(a){e.preventDefault();var cur=hashOf({m:M.m,k:M.k,id:M.id,y:M.y}),o;
    if(a.hasAttribute("data-mt"))o={m:"t",id:a.getAttribute("data-mt"),y:M.y};
    else if(a.hasAttribute("data-goto"))o={m:"t",id:a.getAttribute("data-goto"),y:M.y};
    else if(a.hasAttribute("data-mk"))o={m:"k",k:a.getAttribute("data-mk"),y:M.y};
    else o={m:"ichi",y:M.y};
    if(o.m==="t")o.k=BYID[o.id].kihon_no;
    history.pushState({m:1,from:cur},"",hashOf(o));show(o,true);return;}
  var b=e.target.closest("button");if(!b||b.classList.contains("dm"))return;
  if(b.classList.contains("m-yb")){setYear(b.getAttribute("data-y"));var f=app.querySelector('.m-yb[data-y="'+M.y+'"]');if(f)f.focus();return;}
  if(b.classList.contains("m-yp")||b.classList.contains("m-yx")){var i=YS.indexOf(M.y)+(b.classList.contains("m-yp")?-1:1);if(i<0||i>=YS.length)return;
    var cls=b.classList.contains("m-yp")?".m-yp":".m-yx";M.dans={};setYear(YS[i]);var f2=app.querySelector(cls);if(f2&&f2.disabled)f2=app.querySelector(cls===".m-yp"?".m-yx":".m-yp");if(f2)f2.focus();return;}
  if(b.hasAttribute("data-back")){var w=b.getAttribute("data-back");back(w==="k"?{m:"k",k:M.k,y:M.y}:{m:"home",y:M.y});return;}
  if(b.id==="m-grid-b"){M.grid=!M.grid;b.setAttribute("aria-expanded",M.grid);document.getElementById("m-grid").hidden=!M.grid;return;}
  if(b.id==="m-chu-b"){M.chu=!M.chu;b.setAttribute("aria-expanded",M.chu);document.getElementById("m-chu").hidden=!M.chu;return;}
  if(b.classList.contains("m-gc")||b.classList.contains("m-gx")){var x=b.classList.contains("m-gx"),r=x?M.cell[0]:b.getAttribute("data-r"),q=x?M.cell[1]:b.getAttribute("data-q");M.cell=x||(M.cell&&M.cell[0]===r&&M.cell[1]===q)?null:[r,q];
    document.getElementById("m-grid").innerHTML=grid();var g=document.querySelector('.m-gc[data-r="'+r+'"][data-q="'+q+'"]')||document.getElementById("m-grid-b");if(g)g.focus();return;}
  if(b.classList.contains("m-bx")){var n=b.getAttribute("data-n");M.boxes[M.id+"|"+n]=!M.boxes[M.id+"|"+n];render(false);var g2=app.querySelector('.m-bx[data-n="'+n+'"]');if(g2)g2.focus();return;}
  if(b.hasAttribute("data-dan")){var k=b.getAttribute("data-dan"),o2=!M.dans[k];M.dans[k]=o2;b.setAttribute("aria-expanded",o2);var d=document.getElementById("m-dan-"+k);
    d.hidden=!o2;if(o2){var fn=M.dfn.filter(function(x){return x[0]===k;})[0];d.innerHTML=fn[2]();}return;}
  if(b.classList.contains("more")){var ul=b.previousElementSibling;Array.prototype.forEach.call(ul.querySelectorAll("li[hidden]"),function(li){li.hidden=false;});var f3=ul.querySelector("li[tabindex]");b.remove();if(f3)f3.focus();return;}
});
app.addEventListener("input",function(e){if(e.target.id!=="m-q")return;M.q=e.target.value;document.getElementById("m-qres").innerHTML=qres();});
function sync(){if(!MQ.matches)return;var o=fromHash();show(o,false);}
window.addEventListener("popstate",function(){if(MQ.matches)show(fromHash(),true);});
window.addEventListener("hashchange",function(){if(MQ.matches){var o=fromHash();if(hashOf({m:M.m,k:M.k,id:M.id,y:M.y})!==hashOf(o))show(o,true);}});
function onMQm(){if(MQ.matches)sync();else document.body.classList.remove("m-sub");}
if(MQ.addEventListener)MQ.addEventListener("change",onMQm);else MQ.addListener(onMQm);
window.__m={M:M,go:go,show:show};
sync();
})();
'''

NEN_JS = r'''
/* 年度ごとの検証：令和3〜7年度を左から並べる。前の年度の「今後の取り組み」を、次の年度の「取り組み状況」のすぐ上に置く */
function prevY(y){var i=YS.indexOf(y);return i>0?YS[i-1]:null;}
function nextY(y){var i=YS.indexOf(y);return i<YS.length-1?YS[i+1]:null;}
function withSame(t,y,ran,items){var p=prevY(y),prev={};
  if(p)(t.bun[p][ran]||[]).forEach(function(x){prev[ktext(x)]=1;});
  return (items||[]).map(function(x){return [x,p&&prev[ktext(x)]?1:0];});}
var SAME="前の年度と同じ文";
function nenList(t,y,ran){return listHtml(withSame(t,y,ran,t.bun[y][ran]),SAME);}
/* 年度ごとの検証（PC）：上に数の表（5列）、下に文（年度を1つ選び、前の年度の今後の取り組みと2列で読む） */
function rowState(r){var v=[r.mokuhyo,r.jisseki,r.tasseiritsu];
  if(v.every(function(x){return x===""||x==null;}))return "この年度は値がありません";
  if(/測定しない/.test(r.mokuhyo||"")&&!r.jisseki&&!r.tasseiritsu)return "測定しない";
  return null;}
function rowNotes(r){return r.d?Object.keys(D.colj).filter(function(c){return r.d[c];}).map(function(c){return dm(noteTip(r.d[c]));}).join(""):"";}
function ptsHtml(v){return '<div class="pts" role="img" aria-label="①から⑤の点 '+v.slice(0,5).join("、")+'、合計 '+v[5]+'">'+["①","②","③","④","⑤"].map(function(m,i){return '<span class="pt1"><span class="ptm">'+m+'</span>'+v[i]+'</span>';}).join("")+'</div><p class="ptg">合計 '+v[5]+'</p>';}
var NEN_ROWS=[
 {k:"kekka",l:"検証結果と点<span class=\"sub\">その年度の報告書の字</span>",f:function(t,y){var n=t.nen[y];
   var h='<p class="nen-kek">'+esc(n.kekka)+'<span class="nen-rq">'+esc(n.ryo)+'・'+esc(n.shitsu)+'</span></p>'+ptsHtml(n.v);
   return h+'<p class="sub">'+link(y,t)+'</p>';}},
 {k:"tasseido",l:'<q>KPIの達成度</q>',f:function(t,y){var x=t.nen[y].tasseido;
   return x?'<p>'+esc(x)+'</p>':(y==="r3"?'<p class="sub">この年度のシートには、この欄がありません。</p>':'<p class="sub">空欄</p>');}},
 {k:"shihyo"}
];
function nenShihyoRows(t,cur){var h="";
  t.shihyo.forEach(function(s,n){
    var u=(s.rows.filter(function(x){return x.tani;})[0]||{}).tani||"",nm={};
    s.names.forEach(function(x){x[0].forEach(function(y){nm[y]=x[1];});});
    h+='<tr class="nen-ind"><th scope="row" class="nen-l"><span class="nen-in">'+esc(s.name)+'</span>'+(u?'<span class="sub">単位：'+esc(u)+'</span>':'')+'</th>';
    YS.forEach(function(y){var c;
      if(s.present.indexOf(y)<0)c='<p class="sub">この年度の報告書には載っていません。</p>';
      else if(!s.byrep[y])c='<p class="sub">この年度の報告書には、この年度の行がありません。</p>';
      else{var r=s.byrep[y],py=prevY(y),stt=rowState(r);c=(nm[y]&&!(py&&nm[py]===nm[y])?'<p class="sub">名前：<q>'+esc(nm[y])+'</q></p>':'');
        c+=stt?'<p class="emp1">'+stt+'</p>':'<dl class="nv">'+[["目標",r.mokuhyo],["実績",r.jisseki],["達成率",r.tasseiritsu]].map(function(x){return '<div><dt>'+x[0]+'</dt><dd'+(x[1]===""?' class="emp"':'')+'>'+esc(blank(x[1]))+'</dd></div>';}).join("")+'</dl>';
        c+=(r.tani&&r.tani!==u?'<p class="sub">単位：'+esc(r.tani)+'</p>':'');}
      h+='<td class="'+(y===cur?"cur":"")+'">'+c+'</td>';});
    h+='</tr>';});
  if(!t.shihyo.length)h+='<tr><th scope="row" class="nen-l">成果指標</th><td colspan="5" class="sub">成果指標はありません。</td></tr>';
  return h;}
function nenBun(t,y){
  var p=prevY(y),h='<div class="nb-yseg" role="group" aria-label="文を読む年度">'+YS.map(function(z){return '<button type="button" class="nen-y" data-y="'+z+'" aria-pressed="'+(z===y?"true":"false")+'">'+YJ[z]+'</button>';}).join("")+'</div>';
  var R='<h5 class="nb-h">この年度（'+YJ[y]+'）の報告書</h5>';
  (t.notes[y]||[]).forEach(function(x){R+='<p class="sub">'+esc(x)+'</p>';});
  R+='<h6 class="nb-d"><q>取り組み状況</q></h6>'+nenList(t,y,"jokyo");
  R+='<h6 class="nb-d"><q>'+((y==="r3"||y==="r4")?'実施していること':'実施したことの成果や効果')+'</q></h6>'+nenList(t,y,"seika");
  R+='<h6 class="nb-d"><q>実施できていないこと</q>・<q>実施が困難なこと</q></h6>';
  if(t.matome[y])R+='<p class="sub">原典では、見出し<q>'+esc(t.matome[y].join("」「"))+'</q>の下に、まとめて書かれています。</p>'+nenList(t,y,"dekiteinai");
  else R+='<p class="nb-s">実施できていないこと</p>'+nenList(t,y,"dekiteinai")+'<p class="nb-s">実施が困難なこと</p>'+nenList(t,y,"konnan");
  R+='<h6 class="nb-d"><q>今後の取り組み</q></h6>'+nenList(t,y,"kongo");
  R+='<details class="bv nb-hoka"><summary>このほかの欄（<q>基本目標、基本的方向を踏まえて</q>、<q>今後の課題</q>、外部検証のコメント）</summary><p class="nb-s">基本目標、基本的方向を踏まえて</p>'+nenList(t,y,"fumaete")+'<p class="nb-s">今後の課題</p>'+nenList(t,y,"kadai")+'<p class="nb-s">外部検証のコメント</p>'+nenList(t,y,"comment")+'</details>';
  if(!p)return h+'<div class="nb nb1"><div class="nb-r">'+R+'</div></div><p class="sub">令和2年度の報告書（第1期の総合戦略）は、このページでは扱っていません。</p>';
  var L='<h5 class="nb-h">前の年度（'+YJ[p]+'）の報告書の<q>今後の取り組み</q></h5><div class="nb-sp" aria-hidden="true"></div>'+listAll(t.bun[p].kongo);
  return h+'<p class="sub">左と右の項目が対応しているかどうかは、示していません。</p><div class="nb"><div class="nb-l">'+L+'</div><div class="nb-r">'+R+'</div></div>';}
function nenHtml(t){
  var cur=st.ny,h='<div class="nen" data-id="'+t.id+'">';
  h+='<div class="nen-scroll" role="region" aria-label="'+esc(t.id)+'の年度ごとの数" tabindex="0"><table class="nen-t"><caption class="vh">'+esc(tname(t))+'の年度ごとの検証結果と成果指標</caption><colgroup><col class="nen-c0">'+YS.map(function(){return '<col class="nen-cy">';}).join("")+'</colgroup><thead><tr><td aria-hidden="true"></td>';
  YS.forEach(function(y){h+='<th scope="col" class="'+(y===cur?"cur":"")+'"><button type="button" class="nen-y nen-yh" data-y="'+y+'" aria-pressed="'+(y===cur?"true":"false")+'">'+YJ[y]+'<span class="sub">報告書 '+esc(D.docs[y].hakko)+'</span><span class="nen-ys">'+(y===cur?'下の文はこの年度':'この年度の文を読む')+'</span></button></th>';});
  h+='</tr></thead><tbody>';
  NEN_ROWS.forEach(function(r){
    if(r.k==="shihyo"){h+='<tr class="nen-h shihyo"><th colspan="6" scope="colgroup">成果指標（その年度の報告書の、その年度の行）</th></tr>'+nenShihyoRows(t,cur);return;}
    h+='<tr class="nen-1 '+r.k+'"><th scope="row" class="nen-l">'+r.l+'</th>';
    YS.forEach(function(y){h+='<td class="'+(y===cur?"cur":"")+'">'+r.f(t,y)+'</td>';});
    h+='</tr>';});
  h+='</tbody></table></div><p class="sub">表の字は、それぞれの年度の報告書の、施策検証シートと一覧表の字です。年度の見出しを押すと、下の文がその年度に替わります。</p>';
  h+='<h5 class="nb-top" id="nbt-'+t.id+'" tabindex="-1">'+YJ[cur]+'の報告書の文</h5>'+nenBun(t,cur);
  return h+'<p class="sub">「（'+SAME+'）」は、前の年度の報告書の同じ欄に、同じ字の項目がある所です。</p></div>';}
function nenSet(y,focusSel){st.ny=y;hideTip();
  Object.keys(open).forEach(function(id){var p=document.getElementById("p-"+id);if(!p)return;var e=p.querySelector(".nen");if(e)e.outerHTML=nenHtml(BYID[id]);});
  if(focusSel){var f=document.querySelector(focusSel);if(f)f.focus();}}
var nenOpen={};
function nenClick(e){
  var sb=e.target.closest(".stab");
  if(sb){subSet(sb.closest(".panel").id.slice(2),sb.getAttribute("data-k"),false);return true;}
  var b=e.target.closest(".nen-y");if(!b)return false;
  var id=b.closest(".nen").getAttribute("data-id"),y=b.getAttribute("data-y"),head=b.classList.contains("nen-yh");
  nenSet(y,head?'#p-'+id+' .nen-yh[data-y="'+y+'"]':'#p-'+id+' .nb-yseg .nen-y[data-y="'+y+'"]');
  return true;}
'''


if __name__ == '__main__':
    sys.exit(main())
