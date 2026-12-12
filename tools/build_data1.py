"""総合戦略（第1期。平成27〜令和2年度）の検証のページのデータを、材料から作る（標準ライブラリだけ）。tools/build.py から読む。

材料は inputs-dai1ki.lock.json（hino-town-docs の data/struct/senryaku1-*.tsv と台帳、資料の台帳、原典の文字のある3冊の文字、
原典の誤りの記録、shiga-hino-plans の原典の台帳）。表の形は hino-town-docs の DOCS_SCHEMA.md 13.18。
第2期（build_data.py）のデータと同じ形にして、同じ画面の部品で描けるようにする。第1期にだけある物（施策内容、一覧表の
検証委員からのコメント、平成28年度の報告書の再コメントと担当課からのコメント、KPI の見直し）は、足した項目に持つ。

値は原典の字のまま持つ。計算した値は持たない（質的検証の点 ②〜⑤ の和だけは、第2期と同じく図の縦の位置のために持つ）。
見本の段（2026-12-13）：検収の台帳で ✓ でない行があっても止めない（数を log に出す）。第2期の画面・data.js・kensho.json は変えない。
"""
import collections
import json
import re

import build_data as B
from build_data import BuildError, nsp, keyf

TD, SP = 'hino-town-docs', 'shiga-hino-plans'
LOCK = 'inputs-dai1ki.lock.json'
YEARS = ['h27', 'h28', 'h29', 'h30', 'r1', 'r2']
YJ = {'h27': '平成27年度', 'h28': '平成28年度', 'h29': '平成29年度', 'h30': '平成30年度', 'r1': '令和元年度', 'r2': '令和2年度'}
NENDO = {'H27': 'h27', 'H28': 'h28', 'H29': 'h29', 'H30': 'h30', 'H31': 'r1', 'R1': 'r1', 'R2': 'r2'}
BASE = 'r2'
RAN = ['jokyo', 'kongo', 'n4', 'seika', 'dekiteinai', 'konnan', 'n5', 'fumaete', 'kadai', 'comment']
RANJ = {'jokyo': '取り組み状況', 'kongo': '今後の取り組み', 'seika': '実施していること', 'n4': '④の欄の、見出しの前の項目',
        'dekiteinai': '実施できていないこと', 'konnan': '実施が困難なこと', 'n5': '⑤の欄の、見出しの前の項目',
        'fumaete': '基本目標、基本的方向を踏まえて', 'kadai': '今後の課題', 'comment': '外部検証のコメント'}
SAI = [('sai_sagatta', '【評価が下がったことに対しての懇話会からの再コメント】'),
       ('sai_hikui', '【評価が低いままのことに対しての懇話会からの再コメント】'),
       ('tantouka', '【担当課からのコメント】')]
KUBUN = B.KUBUN
COLJ = B.COLJ
TCOLS = B.TCOLS
# 区分の境目（報告書（令和2年度）の「２．検証方法」5〜7ページ）。下で原典の文字にあることを確かめる
RYO_HANI = [('S', 9, 10), ('A', 7, 8), ('B', 5, 6), ('C', 3, 4), ('D', 0, 2)]
SHITSU_HANI = [('S', 17, 20), ('A', 13, 16), ('B', 9, 12), ('C', 5, 8), ('D', 1, 4)]
KEKKA_HANI = [('S', 25, 30), ('A', 19, 24), ('B', 13, 18), ('C', 7, 12), ('D', 1, 6)]
# 担当部署の並び：第2期と同じ表（建制順）。第1期にだけある名前は、案として次の位置に置く（依頼者の確認の前）
#   介護支援課：長寿福祉課の位置（子ども支援課のあと）　関係課：いちばん後ろ
KA_ORDER = B.KA_ORDER[:B.KA_ORDER.index('長寿福祉課')] + ['介護支援課', '福祉課'] + B.KA_ORDER[B.KA_ORDER.index('長寿福祉課'):] + ['関係課']
EXPECT = {'torikumi': 50, 'shihyo': 66, 'ichiran_r2': 300}
KAITEI_URL_ID = 'senryaku1'


def docy(doc):
    m = re.fullmatch(r'hyoka-(h2[7-9]|h30|r[12])-senryaku-kensho(-\d)?', doc)
    return m.group(1) if m else None


def num_ji(x):
    """一覧表の点の字（「8.5」）を数にする。整数のときは int（図の位置のため）"""
    v = float(x)
    return int(v) if v == int(v) else v


def not_written(note):
    """「<列> は2人の読みが違う（…）。書いていない」の列"""
    out = set()
    for m in re.finditer(r'([a-z_・]+) は2人の読みが違う（[^）]*）。書いていない', note):
        out.update(m.group(1).split('・'))
    if '全角と半角か、空白か、「・」で違う' in note and '書いていない' in note:
        out.add('line')
    return out


def build(inp):
    log = []
    S = lambda f: inp.tsv(TD, 'data/struct/' + f)
    SHEET, KPI, BUN, TANTOU, ICHIRAN, ICOM, MINA = (S(f'senryaku1-{x}.tsv') for x in
                                                   ('sheet', 'kpi', 'bun', 'tantou', 'ichiran', 'ichiran-comment', 'minaoshi'))
    AUDIT = inp.tsv(TD, 'data/struct/audit/senryaku1.tsv')
    SOURCES = {r['id']: r for r in inp.tsv(TD, 'data/sources.tsv')}
    ISSUES_R2 = inp.tsv(TD, 'data/struct/issues/hyoka-r2-senryaku-kensho.tsv')
    TEXT = {d: inp.get(TD, f'data/text/{d}.txt') for d in ('hyoka-h27-senryaku-kensho', 'hyoka-h30-senryaku-kensho', 'hyoka-r2-senryaku-kensho')}
    PSRC = [r for r in inp.tsv(SP, 'data/sources_index.tsv') if r['id'] == KAITEI_URL_ID]

    # ---- 1. 検収の台帳：7つの表の全部の行が台帳にある（✓ でない行は数える。見本の段では止めない）
    akey = collections.defaultdict(dict)
    for a in AUDIT:
        akey[a['table']][a['row']] = a['checked']
    rowkey = {
        'senryaku1-sheet': (SHEET, lambda r: f"{r['doc']}/{r['page']}"),
        'senryaku1-kpi': (KPI, lambda r: f"{r['doc']}/{r['page']}/{r['shihyo_n']}/{r['shu']}/{r['nendo']}"),
        'senryaku1-bun': (BUN, lambda r: f"{r['doc']}/{r['page']}/{r['ran']}/{r['n']}"),
        'senryaku1-tantou': (TANTOU, lambda r: f"{r['doc']}/{r['page']}/{r['n']}"),
        'senryaku1-ichiran': (ICHIRAN, lambda r: f"{r['doc']}/{r['kihon_no']}-{r['no']}/{r['nendo']}"),
        'senryaku1-ichiran-comment': (ICOM, lambda r: f"{r['doc']}/{r['kihon_no']}-{r['no']}/{r['n']}"),
        'senryaku1-minaoshi': (MINA, lambda r: f"{r['doc']}/{r['page']}/{r['shihyo_n']}/{r['shu']}/{r['nendo']}"),
    }
    bad, unchecked = [], collections.Counter()
    for t, (rows, kf) in rowkey.items():
        ks = [kf(r) for r in rows]
        if len(set(ks)) != len(ks):
            bad.append(f'{t}：同じ行が2つある')
        miss = [k for k in ks if k not in akey[t]]
        if miss:
            bad.append(f'{t}：検収の台帳に無い行 {len(miss)}（{miss[:3]}）')
        if len(akey[t]) != len(ks):
            bad.append(f'{t}：台帳の行 {len(akey[t])} と表の行 {len(ks)} が違う')
        unchecked[t] = sum(1 for k in ks if akey[t].get(k) != '✓')
    if bad:
        raise BuildError('検収の台帳と合わない：\n  ' + '\n  '.join(bad))
    log.append(f'検収の台帳：7つの表の {sum(len(v[0]) for v in rowkey.values())} 行が台帳にある。✓ でない行 {sum(unchecked.values())}（'
               + '、'.join(f'{k} {v}' for k, v in unchecked.items() if v) + '）')

    # ---- 2. 報告書の発行の年月：原典の文字のある3冊だけ。ほかは空（確かめていない）
    hakko = {}
    r2p1 = [l.strip() for l in TEXT['hyoka-r2-senryaku-kensho'].split('\n')[:12]]
    h30p1 = [l.strip() for l in TEXT['hyoka-h30-senryaku-kensho'].split('\n')[:12]]
    for y, ls, title in (('r2', r2p1, '施策検証結果報告書（令和２年度）'), ('h30', h30p1, '施策検証結果報告書（平成３０年度）')):
        if nsp(ls[1]) != nsp(title):
            raise BuildError(f'{y} の報告書の2行目が題と違う：{ls[1]}')
        ms = [l for l in ls if re.fullmatch(r'(令和|平成)([０-９0-9]+|元)年[０-９0-9]+月', nsp(l))]
        if len(ms) != 1:
            raise BuildError(f'{y} の報告書の表紙に発行の年月が1つでない：{ms}')
        m = re.fullmatch(r'(令和|平成)(\d+|元)年(\d+)月', nsp(ms[0]))
        nen = 1 if m.group(2) == '元' else int(m.group(2))
        hakko[y] = {'ji': f'{m.group(1)}{"元" if nen == 1 and m.group(1) == "令和" else nen}年{int(m.group(3))}月', 'era': m.group(1), 'nen': nen,
                    'tsuki': int(m.group(3)), 'what': '表紙'}
    h27p1 = [l.strip() for l in TEXT['hyoka-h27-senryaku-kensho'].split('\n')[:3]]
    if nsp(h27p1[0]) != nsp('平成２８年８月３１日'):
        raise BuildError(f'h27 の報告書の1行目が答申の日付でない：{h27p1[0]}')
    hakko['h27'] = {'ji': '平成28年8月', 'era': '平成', 'nen': 28, 'tsuki': 8, 'what': '答申の日付（平成28年8月31日）'}
    log.append('報告書の時期：' + '、'.join(f"{YJ[y]} {hakko[y]['ji']}（{hakko[y]['what']}）" for y in YEARS if y in hakko)
               + '。平成28・29年度、令和元年度は原典の文字が無く、確かめていない')

    # ---- 3. 区分の境目と検証結果の言葉が、報告書（令和2年度）の「２．検証方法」にある
    rp = TEXT['hyoka-r2-senryaku-kensho'].split('\f')
    hou = nsp(''.join(rp[4:7]))
    for a, lo, hi in RYO_HANI:
        if f'量{a}' not in hou or f'{hi}点~{lo}点' not in hou:
            raise BuildError(f'量{a} の境目が報告書（令和2年度）の検証方法に無い')
    for a, lo, hi in SHITSU_HANI:
        if f'質{a}' not in hou or f'{hi}点~{lo}点' not in hou:
            raise BuildError(f'質{a} の境目が報告書（令和2年度）の検証方法に無い')
    for (a, nm), (_, lo, hi) in zip(KUBUN, KEKKA_HANI):
        if f'{a}{nm}{hi}点~{lo}点' not in hou:
            raise BuildError(f'検証結果 {a} {nm} の字と点が報告書（令和2年度）の検証方法に無い')
    log.append('区分の境目と検証結果の言葉：報告書（令和2年度）の5〜7ページにある')

    # ---- 4. 施策：令和2年度の報告書のシートの50。ほかの報告書のシートを、基本目標の番号・施策№で結び付け、名前を確かめる
    SHP = {(r['doc'], r['page']): r for r in SHEET}
    SH = collections.defaultdict(dict)        # k -> y -> {'pages': [...], 'doc':, 'L':row, 'R':row}
    PK = {}
    for r in SHEET:
        y, k = docy(r['doc']), f"{r['kihon_no']}-{r['no']}"
        if not y:
            raise BuildError(f"資料の id の形が違う：{r['doc']}")
        e = SH[k].setdefault(y, {'doc': r['doc'], 'pages': []})
        if e['doc'] != r['doc']:
            raise BuildError(f'{k} の {y} のシートが2つの資料にある')
        e['pages'].append(int(r['page']))
        side = 'R' if (y == 'h28' and r['page'] != r['sheet_page']) else 'L'
        if side in e:
            raise BuildError(f"{k} の {y} のシートが2枚ある")
        e[side] = r
        PK[(r['doc'], r['page'])] = (k, y, side)
    IDS = sorted(SH, key=keyf)
    if len(IDS) != EXPECT['torikumi'] or not all(set(SH[k]) == set(YEARS) for k in IDS):
        raise BuildError('6冊の報告書に、50の施策のシートがそろっていない')
    bad = []
    for k in IDS:
        nm = nsp(SH[k][BASE]['L']['name'])
        for y in YEARS:
            if nsp(SH[k][y]['L']['name']) != nm:
                bad.append(f"{k} {y}「{SH[k][y]['L']['name']}」と令和2年度「{SH[k][BASE]['L']['name']}」")
            if y == 'h28' and 'R' not in SH[k][y]:
                bad.append(f'{k} の平成28年度のシートに右のページが無い')
    if bad:
        raise BuildError('施策の名前が報告書によって違う（見本の段では止める）：\n  ' + '\n  '.join(bad))
    log.append('施策：6冊の報告書のシート（平成28年度は1枚2ページ）を、基本目標の番号と施策№で50の施策に結び付けた。名前は6冊で同じ')

    def own_side(k, y):
        """その年度の欄のあるページ（平成28年度は右のページ）"""
        return SH[k][y]['R' if y == 'h28' else 'L']

    # 担当部署（その年度の欄のページ）
    TAN = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in TANTOU:
        k, y, side = PK[(r['doc'], r['page'])]
        if side == ('R' if y == 'h28' else 'L'):
            TAN[k][y].append((int(r['n']), r['ji']))
    TAN = {k: {y: [j for _, j in sorted(v[y])] for y in YEARS} for k, v in TAN.items()}

    # 文：その年度の欄のページの項目。施策内容は左のページ。平成28年度の左のページの平成27年度の欄は使わない
    BU = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    BNOTE = collections.defaultdict(lambda: collections.defaultdict(set))
    NW_LINE = 0
    for r in BUN:
        k, y, side = PK[(r['doc'], r['page'])]
        if r['ran'] == 'naiyo':
            if side == 'L':
                BU[k][y]['naiyo'].append((int(r['n']), r['line']))
            continue
        if side != ('R' if y == 'h28' else 'L'):
            continue
        line = r['line']
        if not line and 'line' in not_written(r['note']) | ({'line'} if '書いていない' in r['note'] else set()):
            line = None
            NW_LINE += 1
        BU[k][y][r['ran']].append((int(r['n']), line))
        if 'ひとまとめに書かれている' in r['note'] and r['ran'] in ('dekiteinai', 'konnan'):
            m = re.search(r'見出し「([^」]+)」', r['note'])
            BNOTE[k][y].add(m.group(1) if m else '')

    # 一覧表のコメント（報告書の年度のコメント）
    IC = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in ICOM:
        y = docy(r['doc'])
        IC[f"{r['kihon_no']}-{r['no']}"][y].append((int(r['n']), r['line'] if (r['line'] or '書いていない' not in r['note']) else None))

    # ---- 5. 一覧表
    IR = {}
    for r in ICHIRAN:
        IR[(docy(r['doc']), f"{r['kihon_no']}-{r['no']}", NENDO[r['nendo']])] = r
    if sum(1 for (d, _, _) in IR if d == BASE) != EXPECT['ichiran_r2']:
        raise BuildError('令和2年度の報告書の一覧表の行が300でない')

    def in_hani(h, v):
        """点 v の区分：境目の下の点（lo）以上の区分のうち、いちばん上。小数（KPI が複数の施策の平均点）もこの決まりで区分に入る"""
        c = [a for a, lo, hi in h if v >= lo]
        return c[0] if c else None

    def pts(r):
        v = [num_ji(r[c]) for c in TCOLS[:6]]
        if abs(sum(v[:5]) - v[5]) > 1e-9:
            raise BuildError(f"①〜⑤の和が合計と違う：{r['doc']} {r['kihon_no']}-{r['no']} {r['nendo']}")
        return v

    KEKKA_HAZURE = []
    for (d, k, y), r in IR.items():
        if not all(r[c] for c in TCOLS):
            raise BuildError(f'一覧表の行に空の欄がある：{d} {k} {y}')
        v = pts(r)
        if '量' + in_hani(RYO_HANI, v[0]) != r['ryo'] or '質' + in_hani(SHITSU_HANI, sum(v[1:5])) != r['shitsu']:
            raise BuildError(f'点と区分が本文の境目と合わない：{d} {k} {y}')
        if in_hani(KEKKA_HANI, v[5]) != r['kekka']:
            KEKKA_HAZURE.append((d, k, y, r['gokei'], r['kekka']))
    if any(d == BASE for d, _, _, _, _ in KEKKA_HAZURE):
        raise BuildError(f'令和2年度の報告書の一覧表で、合計と検証結果が境目と合わない行がある：{KEKKA_HAZURE}')
    log.append(f'一覧表：{len(IR)}行の①〜⑤の和と合計、点と量・質の区分が合う。合計と検証結果が境目と合わない行は、令和2年度の報告書の外に '
               f'{len(KEKKA_HAZURE)}（' + '、'.join(f'{YJ[d]}の報告書 {k} {YJ[y]} 合計{g} 検証結果{x}' for d, k, y, g, x in KEKKA_HAZURE) + '）')
    # シートの検証結果と、その報告書の一覧表の同じ年度の行
    SKDIFF = {}
    for k in IDS:
        for y in YEARS:
            s = own_side(k, y)
            if s['kekka'] != IR[(y, k, y)]['kekka']:
                SKDIFF[(k, y)] = {'sheet': s['kekka'], 'page': int(s['page']), 'ichiran': IR[(y, k, y)]['kekka'], 'ipage': int(IR[(y, k, y)]['page'])}
    iss = {re.search(r'基本目標(\d+) 施策(\d+)', r['where']).group(0) for r in ISSUES_R2 if r['kind'] == '原典の食い違い' and '⑥検証結果' in r['where']}
    mine = {f'基本目標{k.split("-")[0]} 施策{k.split("-")[1]}' for (k, y) in SKDIFF if y == BASE}
    if iss != mine or any(y != BASE for _, y in SKDIFF):
        raise BuildError(f'シートと一覧表の検証結果が違う施策が、原典の誤りの記録と合わない：記録 {sorted(iss)}、表 {sorted(SKDIFF)}')
    log.append('シートと一覧表の検証結果が違う所：令和2年度の報告書の ' + '、'.join(k for k, _ in sorted(SKDIFF, key=lambda x: keyf(x[0])))
               + '（原典の誤りの記録 hyoka-r2-senryaku-kensho.tsv と同じ）')

    rtext = lambda r: ' '.join(r[c] for c in TCOLS)
    ICH_DIFF, ICH_ALL = {}, []
    for k in IDS:
        for y in YEARS[:-1]:
            b = IR[(BASE, k, y)]
            others = collections.OrderedDict()
            for d in YEARS[:-1]:
                a = IR.get((d, k, y))
                if a is not None and rtext(a) != rtext(b):
                    others.setdefault(rtext(a), []).append(d)
            if others:
                ICH_DIFF[(k, y)] = {'hist': [[ds, ji] for ji, ds in others.items()]}
        if (k, BASE) in SKDIFF:
            x = SKDIFF[(k, BASE)]
            ICH_DIFF.setdefault((k, BASE), {'hist': []})['sheet'] = [x['sheet'], x['page']]
        for y in YEARS:
            vals = [(d, rtext(IR[(d, k, y)])) for d in YEARS if (d, k, y) in IR]
            if len({v for _, v in vals}) > 1:
                ICH_ALL.append({'id': k, 'y': y, 'vals': vals})
    log.append(f'一覧表の行で、ほかの報告書に別の字があるもの：{sum(1 for v in ICH_DIFF.values() if v["hist"])}')

    # ---- 6. 成果指標：報告書ごとに、施策の中の指標を名前でつなぐ（6冊とも名前が同じことを確かめる）
    KP = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))   # k -> y -> shihyo_n -> rows
    for r in KPI:
        k, y, side = PK[(r['doc'], r['page'])]
        KP[k][y][int(r['shihyo_n'])].append(r)
    KNAME = {}
    for k in KP:
        for y in KP[k]:
            for n, rows in KP[k][y].items():
                nm = [r['shihyo'] for r in rows if r['shihyo']]
                if not nm or len({nsp(x) for x in nm}) != 1:
                    raise BuildError(f'{k} {y} 指標{n} の名前が決まらない：{nm}')
                KNAME[(k, y, n)] = nm[0]
    series, bad = [], []
    claim = set()
    for k in IDS:
        for n in sorted(KP[k][BASE]):
            nm = nsp(KNAME[(k, BASE, n)])
            rep = {}
            for y in YEARS:
                hit = [m for m in KP[k][y] if nsp(KNAME[(k, y, m)]) == nm]
                if len(hit) > 1:
                    bad.append(f'{k} {y} に「{nm}」が2つ')
                elif hit:
                    rep[y] = hit[0]
                    claim.add((k, y, hit[0]))
            series.append({'k': k, 'n': n, 'rep': rep})
    for key in KNAME:
        if key not in claim:
            bad.append(f'{key} の指標「{KNAME[key]}」が令和2年度の報告書の指標につながらない')
    if bad or len(series) != EXPECT['shihyo']:
        raise BuildError('成果指標のつなぎ方：\n  ' + '\n  '.join(bad) + f'\n  令和2年度の報告書の指標 {len(series)}')
    log.append(f'成果指標：令和2年度の報告書の{len(series)}の指標に、6冊の報告書の指標 {len(KNAME)} を、施策の中の名前ですべてつないだ')

    def val(r, c):
        return r[c] if r[c] != '' else r[c + '_ji']

    UNITS = collections.defaultdict(set)

    def rep_view(k, y, n):
        rows = KP[k][y][n]
        kj = [r for r in rows if r['shu'] == 'kijun']
        kjp = [r for r in kj if PK[(r['doc'], r['page'])][2] == ('R' if y == 'h28' else 'L')] or kj
        mk = [r for r in rows if r['shu'] == 'mokuhyochi']
        nen = {}
        for r in rows:
            if r['shu'] == 'nendo':
                yy = NENDO[r['nendo']]
                if yy in nen:
                    raise BuildError(f'{k} {y} 指標{n} に {yy} の行が2つ')
                nen[yy] = r
        return dict(name=KNAME[(k, y, n)], page=int(rows[0]['page']), kijun=kjp[0] if kjp else None, mk=mk[0] if mk else None, nen=nen, rows=rows)

    for s in series:
        s['view'] = {y: rep_view(s['k'], y, n) for y, n in s['rep'].items()}
        for v in s['view'].values():
            for r in v['rows']:
                if r['tani']:
                    UNITS[id(s)].add(r['tani'])

    def base_form(x):
        x = nsp(x).replace('%', '').replace('(', '').replace(')', '')
        return re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', x)

    def norm_value(x, units):
        x = base_form(x)
        for u in sorted({base_form(z) for z in units}, key=len, reverse=True):
            if u and x.endswith(u):
                x = x[:-len(u)]
                break
        return re.sub(r'\.0$', '', x)

    # KPI の見直し（平成28年度の報告書）
    MI = collections.defaultdict(dict)
    for r in MINA:
        k, y, side = PK[(r['doc'], r['page'])]
        if y != 'h28' or side != 'R' or r['no'] != k.split('-')[1]:
            raise BuildError(f"KPI の見直しの行がシートの右のページに結び付かない：{r['doc']} p.{r['page']}")
        e = MI[k].setdefault(nsp(r['shihyo']), {'name': r['shihyo'], 'riyu': '', 'rows': [], 'page': int(r['page']), 'doc': r['doc']})
        if r['shu'] == 'riyu':
            e['riyu'] = r['riyu']
        else:
            m = re.fullmatch(r'([HR])(\d+)', r['nendo'])
            e['rows'].append([('平成' if m.group(1) == 'H' else '令和') + m.group(2) + '年度', r['mae'], r['ato']])  # 原典の字（H31）を年度の字にしただけ

    def cellv(r, c):
        """比べる値。書いていない欄は None"""
        if c in not_written(r['note']):
            return None
        return val(r, c)

    def note_for(s, col, yy):
        us = UNITS[id(s)]
        vals = {}
        for y, v in s['view'].items():
            if col == 'kijun':
                if v['kijun'] is not None:
                    vals[y] = cellv(v['kijun'], 'jisseki')
            elif col == 'goal':
                if y == BASE and 'r2' in v['nen']:
                    vals[y] = cellv(v['nen']['r2'], 'mokuhyo')
                elif v['mk'] is not None and v['mk']['nendo'] == '目標値（R2）':
                    vals[y] = cellv(v['mk'], 'mokuhyo')
            elif yy in v['nen']:
                x = cellv(v['nen'][yy], col)
                # その報告書の年度より後の年度の行の、空の実績と達成率は、まだ無い値なので比べない
                if not (x == '' and YEARS.index(y) < YEARS.index(yy)):
                    vals[y] = x
        vb = vals.get(BASE)
        if vb is None:
            return None
        others = [(y, x) for y, x in vals.items() if y != BASE and x is not None and norm_value(x, us) != norm_value(vb, us)]
        others.sort(key=lambda z: YEARS.index(z[0]))
        if not others:
            return None
        g = collections.OrderedDict()
        for y, x in others:
            g.setdefault(x, []).append(y)
        out = {'hist': [[ys, x] for x, ys in g.items()]}
        mi = MI.get(s['k'], {}).get(nsp(s['view'][BASE]['name']))
        if col in ('mokuhyo', 'goal') and mi and mi['riyu'] != '見直し無し' and any('h27' in ys for ys, _ in out['hist']):
            out['extra'] = '平成28年度の報告書の（KPIの見直し内容）に、見直した理由と、見直しの前と後の値が載っています。'
        return out

    # ---- 7. 施策ごとのデータ（第2期と同じ形）
    def depts_of(field):
        out = []
        for part in re.split(r'[、・]', field):
            part = part.strip()
            if part not in KA_ORDER:
                raise BuildError(f'担当部署の字が、並びの表に無い：{part}')
            out.append(part)
        return out

    def sheet_notes(note):
        out = []
        for part in note.split('。'):
            qs = re.findall(r'「[^」]+」', part)
            if part.startswith('欄の見出しが決まりと違う'):
                out.append('この年度のシートの欄の見出しは、次の字です：' + '・'.join(qs or [part.split('：', 1)[-1]]))
        return out

    def hist(vals):
        g = collections.OrderedDict()
        for y in YEARS[:-1]:
            if vals[y] != vals[BASE]:
                g.setdefault(json.dumps(vals[y], ensure_ascii=False), []).append(y)
        return [[ys, json.loads(v)] for v, ys in g.items()]

    def srcs(doc):
        s = SOURCES[doc]
        return s

    kihon_names, torikumi, ka_used = {}, [], set()
    nshihyo = 0
    for k in IDS:
        s2 = SH[k][BASE]['L']
        kihon_names[s2['kihon_no']] = s2['kihon']
        pos, inote, nen = {}, {}, {}
        for y in YEARS:
            r = IR[(BASE, k, y)]
            v = pts(r)
            pos[y] = {'x': v[0], 'q': sum(v[1:5]), 'v': v, 'ryo': r['ryo'][1:], 'qk': r['shitsu'][1:], 'kekka': r['kekka']}
            if (k, y) in ICH_DIFF:
                inote[y] = ICH_DIFF[(k, y)]
            own = IR[(y, k, y)]
            nen[y] = {'kekka': own['kekka'], 'tasseido': '', 'v': pts(own), 'ryo': own['ryo'], 'shitsu': own['shitsu']}
            if (k, y) in SKDIFF:
                x = SKDIFF[(k, y)]
                nen[y]['chu'] = f"この報告書の施策検証シート（{x['page']}ページ）の⑥検証結果は {x['sheet']} と書かれています。"
        shihyo = []
        for si, s in enumerate(series):
            if s['k'] != k:
                continue
            vb = s['view'][BASE]
            us = UNITS[id(s)]
            rows = []
            for yy in YEARS:
                if yy not in vb['nen']:
                    raise BuildError(f'{k} 指標{s["n"]}：令和2年度の報告書に {yy} の行が無い')
                r = vb['nen'][yy]
                row = {'y': yy, 'mokuhyo': val(r, 'mokuhyo'), 'jisseki': val(r, 'jisseki'), 'tasseiritsu': val(r, 'tasseiritsu')}
                if r['tani']:
                    row['tani'] = r['tani']
                dm = {c: note_for(s, c, yy) for c in COLJ}
                dm = {c: x for c, x in dm.items() if x}
                # 数でない達成率の字（「-」「#DIV/0!」など）は、字のまま出し、報告書にこの字で書かれていることを注にする（依頼者の決定 2026-12-13）
                ta = row['tasseiritsu']
                if ta and not re.fullmatch(r'-?\d+(\.\d+)?', re.sub(r'[,\s%]', '', B.nfkc(ta))):
                    x = dm.setdefault('tasseiritsu', {'hist': []})
                    x['extra'] = (x.get('extra', '') + f'報告書（{YJ[BASE]}）の達成率の欄に、この字（「{ta}」）で書かれています。')
                if dm:
                    row['d'] = dm
                rows.append(row)
            present = [y for y in YEARS if y in s['view']]
            byrep = {}
            for y in present:
                v = s['view'][y]
                if y in v['nen']:
                    r = v['nen'][y]
                    byrep[y] = {'mokuhyo': val(r, 'mokuhyo'), 'jisseki': val(r, 'jisseki'), 'tasseiritsu': val(r, 'tasseiritsu'),
                                'tani': r['tani'], 'n': s['rep'][y]}
            mi = MI.get(k, {}).get(nsp(vb['name']))
            kj = vb['kijun']
            ent = {'si': si, 'name': vb['name'], 'present': present, 'names': [],
                   'kijun': {'midashi': kj['nendo'], 'ji': val(kj, 'jisseki'), 'tani': kj['tani'], 'd': note_for(s, 'kijun', None)} if kj else None,
                   'goal': {'ji': val(vb['nen']['r2'], 'mokuhyo'), 'src': '令和2年度の行の目標', 'd': note_for(s, 'goal', None)},
                   'rows': rows, 'byrep': byrep, 'bans': [], 'tsunagi': '', 'fumei': ''}
            if mi:
                ent['mi'] = {'riyu': mi['riyu'], 'rows': mi['rows'], 'page': mi['page'], 'doc': mi['doc']}
            shihyo.append(ent)
        nshihyo += len(shihyo)
        tan = {y: TAN[k][y] for y in YEARS}
        bun = {y: {ran: [x for _, x in sorted(v)] for ran, v in BU[k][y].items() if ran != 'naiyo'} for y in YEARS}
        naiyo = {y: [x for _, x in sorted(BU[k][y]['naiyo'])] for y in YEARS}
        depts = sorted({d for f in tan[BASE] for d in depts_of(f)}, key=KA_ORDER.index)
        ka_used.update(depts)
        src = {}
        for y in YEARS:
            e = SH[k][y]
            src[y] = [SOURCES[e['doc']]['url'], sorted(e['pages'])]
        torikumi.append({
            'id': k, 'key': '', 'kihon_no': s2['kihon_no'], 'name': s2['name'],
            'houkou': '', 'houkou_h': [], 'naiyo': naiyo[BASE], 'naiyo_h': hist(naiyo),
            'tantou': tan[BASE], 'tantou_h': hist(tan), 'depts': depts,
            'page': {y: src[y][1] for y in YEARS}, 'src': src,
            'tasseido7': '', 'pos': pos, 'inote': inote, 'nen': nen,
            'notes': {y: sheet_notes(own_side(k, y)['note']) for y in YEARS if sheet_notes(own_side(k, y)['note'])},
            'shihyo': shihyo, 'plan_only': [], 'bun': bun, 'matome': {y: sorted(BNOTE[k][y]) for y in YEARS if BNOTE[k][y]},
            'icom': {y: [x for _, x in sorted(IC[k][y])] for y in YEARS if IC[k][y]},
            'sai': [[lab, [x for _, x in sorted(BU[k]['h28'][ran])]] for ran, lab in SAI if BU[k]['h28'][ran]],
        })
    if nshihyo != EXPECT['shihyo']:
        raise BuildError(f'成果指標が {nshihyo}')
    for t in torikumi:
        t['nchu'] = sum(1 for s in t['shihyo'] for x in [s['kijun'], s['goal']] if x and x['d']) + \
            sum(1 for s in t['shihyo'] for r in s['rows'] for c in r.get('d', {})) + len(t['inote'])

    count_a = {c: {y: 0 for y in YEARS} for c, _ in KUBUN}
    for t in torikumi:
        for y in YEARS:
            count_a[t['pos'][y]['kekka']][y] += 1
    pairs = collections.Counter((t['pos'][YEARS[0]]['kekka'], t['pos'][BASE]['kekka']) for t in torikumi)
    b_rows = sorted({a for a, _ in pairs}, key='SABCD'.index)
    b_cols = sorted({b for _, b in pairs}, key='SABCD'.index)

    # 量的検証の区分の境目の線：小数の点（平均点）があるので、下の区分の点のいちばん大きい値と、上の区分の境目の点の間に引く
    xs = collections.defaultdict(list)
    for t in torikumi:
        for y in YEARS:
            xs[t['pos'][y]['ryo']].append(t['pos'][y]['x'])
    ryo_draw = [[a, lo, max([hi] + xs.get(a, []))] for a, lo, hi in RYO_HANI]

    docs = {}
    for y in YEARS:
        ids = sorted([d for d in SOURCES if docy(d) == y], key=lambda d: (d.count('-') > 3, d))
        files = [{'url': SOURCES[d]['url'], 'label': SOURCES[d]['title'], 'mb': f"{int(SOURCES[d]['bytes']) / 1e6:.1f}"} for d in ids]
        h = hakko.get(y)
        docs[y] = {'title': f'施策検証結果報告書（{YJ[y]}）', 'url': SOURCES[ids[0]]['url'], 'files': files,
                   'hakko': h['ji'] if h else '', 'hakko_what': h['what'] if h else '', 'hakko_n': [h['era'], h['nen'], h['tsuki']] if h else None}
    if len(PSRC) != 1:
        raise BuildError('shiga-hino-plans の原典の台帳に senryaku1 の行が1つでない')
    ps = PSRC[0]
    plan_docs = {'kaitei': {'label': ps['label'], 'url': ps['url'], 'mb': f"{int(ps['bytes']) / 1e6:.2f}", 'unit': 'MB', 'off': 0}}
    if '令和2年3月改定版' not in ps['label']:
        raise BuildError(f"senryaku1 の台帳の label に「令和2年3月改定版」が無い：{ps['label']}")

    mina_list = []
    for k in IDS:
        for e in MI.get(k, {}).values():
            if e['riyu'] != '見直し無し' or e['rows']:
                si = [i for i, s in enumerate(next(t for t in torikumi if t['id'] == k)['shihyo']) if nsp(s['name']) == nsp(e['name'])]
                mina_list.append({'id': k, 'n': si[0] if si else None, 'name': e['name'], 'riyu': e['riyu'], 'rows': e['rows'], 'page': e['page'],
                                  'url': SOURCES[e['doc']]['url']})
    log.append(f'KPI の見直し（平成28年度の報告書）：見直した理由のある指標 {len(mina_list)}、「見直し無し」{sum(1 for k in MI for e in MI[k].values() if e["riyu"] == "見直し無し")}')

    data = {
        'ki': 1, 'docs': docs, 'plan_docs': plan_docs,
        'page_url': SOURCES['hyoka-r2-senryaku-kensho']['page_url'],
        'kubun': KUBUN, 'years': YEARS, 'yj': YJ, 'base': BASE, 'count_a': count_a,
        'count_b': {a: {b: pairs.get((a, b), 0) for b in b_cols} for a in b_rows},
        'b_rows': b_rows, 'b_cols': b_cols, 'count_same': not SKDIFF,
        'kihon': kihon_names, 'ranj': RANJ, 'ran': RAN, 'colj': COLJ,
        'torikumi': torikumi, 'ka': [d for d in KA_ORDER if d in ka_used],
        'hani': [['量' + a, f'{hi}〜{lo}点'] for a, lo, hi in RYO_HANI] + [['質' + a, f'{hi}〜{lo}点'] for a, lo, hi in SHITSU_HANI],
        'ryo_hani': ryo_draw, 'shitsu_hani': SHITSU_HANI,
        'iall': ICH_ALL, 'kaitei': [], 'hokoku': [], 'minaoshi': mina_list,
        'commit': inp.commit,
    }
    meta = {'ich_diff': ICH_DIFF, 'log': log, 'hakko': hakko, 'skdiff': SKDIFF, 'kekka_hazure': KEKKA_HAZURE,
            'unchecked': dict(unchecked), 'nw_line': NW_LINE}
    return data, meta
