"""総合戦略の検証のページのデータを、材料から作る（標準ライブラリだけ）。tools/build.py から読む。

材料と検算は tools/build.py の説明のとおり。合わないものがあれば BuildError を出し、何も書かない。
値は原典の字のまま持つ。数に直すのは、ページの JS が線と図を描くときだけ。
"""
import collections
import csv
import hashlib
import io
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = ['r3', 'r4', 'r5', 'r6', 'r7']
YJ = {y: f'令和{y[1]}年度' for y in YEARS}
BANS = ['r3', 'r4', 'r6']             # 総合戦略の版：令和3年3月策定、令和4年12月改訂版、令和6年3月改訂版
BAN_FILE = {'r3': 'x1', 'r4': 'sougousenryaku2_r4-12ver', 'r6': 'honpen'}
TAISHO = 'r6-3taisyouhyou'            # 新旧対照表（令和6年3月改正分）
RAN = ['jokyo', 'kongo', 'seika', 'dekiteinai', 'konnan', 'fumaete', 'kadai', 'comment']
RANJ = {'jokyo': '取り組み状況', 'kongo': '今後の取り組み', 'seika': '実施したことの成果や効果',
        'dekiteinai': '実施できていないこと', 'konnan': '実施が困難なこと',
        'fumaete': '基本目標、基本的方向を踏まえて', 'kadai': '今後の課題', 'comment': '外部検証のコメント'}
KUBUN = [['S', '目標を達成している'], ['A', '優れている'], ['B', '実施できている'], ['C', '工夫が必要'], ['D', '改善が必要']]
COLJ = {'mokuhyo': '目標', 'jisseki': '実績', 'tasseiritsu': '達成率'}
TCOLS = ['ten1', 'ten2', 'ten3', 'ten4', 'ten5', 'gokei', 'ryo', 'shitsu', 'kekka']
# 区分の境目（報告書の本文「２．検証方法」。令和7年度の報告書 8ページ）。下で、一覧表の全部の行の区分と合うことを確かめる
RYO_HANI = [('S', 9, 10), ('A', 7, 8), ('B', 5, 6), ('C', 3, 4), ('D', 0, 2)]
SHITSU_HANI = [('S', 17, 20), ('A', 13, 16), ('B', 9, 12), ('C', 5, 8), ('D', 1, 4)]
# 担当部署の並び（町のホームページ「窓口案内・各課連絡先」の順。作成者の決定 2026-12-07「建制順」）
KA_ORDER = ['住民課', '税務課', '福祉保健課', '子ども支援課', '長寿福祉課', '出納室', '上下水道課', '農林課', '商工観光課',
            '建設計画課', '交通環境政策課', '学校教育課', '生涯学習課', '図書館', '企画振興課', '総務課', '議会事務局']
EXPECT = {'sheet': 200, 'ichiran': 1000, 'torikumi': 40, 'shihyo_r7': 65, 'taio': 66}


class BuildError(Exception):
    pass


def nfkc(s):
    return unicodedata.normalize('NFKC', s or '')


def nsp(s):
    """NFKC と空白の除去（字の照合）"""
    return re.sub(r'\s', '', nfkc(s))


def norm_name(s):
    """hino-context の shogo.norm と同じ：NFKC、改行に続くページ番号と「-数字-」の除去、空白の除去"""
    t = nfkc(s)
    t = re.sub(r'\n[0-9]+-[0-9]+', '', t)
    t = re.sub(r'-[0-9]+-', '', t)
    return re.sub(r'\s', '', t)


def docy(doc):
    m = re.fullmatch(r'hyoka-(r\d)-senryaku-kensho', doc)
    return m.group(1) if m else None


def keyf(k):
    a, b = k.split('-')
    return (int(a), int(b))


def nendo_y(s):
    m = re.fullmatch(r'令和(\d)年度', nsp(s))
    if not m:
        raise BuildError(f'年度の字が読めない：{s}')
    return 'r' + m.group(1)


def read_tsv_text(text, name, comment=False):
    lines = text.splitlines(keepends=True)
    if comment:
        if not lines or not lines[0].startswith('#'):
            raise BuildError(f'{name} の1行目が「#」で始まる説明の行でない')
        lines = [l for l in lines if not l.startswith('#')]
    return list(csv.DictReader(io.StringIO(''.join(lines)), delimiter='\t', quoting=csv.QUOTE_NONE))


# ---------------------------------------------------------------- 材料
class Inputs:
    """inputs.lock.json の材料を読み、sha256 を確かめる"""

    def __init__(self, src):
        self.lock = json.load(open(os.path.join(ROOT, 'inputs.lock.json'), encoding='utf-8'))
        self.src = src
        self.text = {}
        bad = []
        for i in self.lock['inputs']:
            repo = i['repo'].split('/')[1]
            p = os.path.join(src[repo], i['path'])
            if not os.path.exists(p):
                bad.append(f'{repo}/{i["path"]} が無い（{p}）')
                continue
            b = open(p, 'rb').read()
            h = hashlib.sha256(b).hexdigest()
            if h != i['sha256']:
                bad.append(f'{repo}/{i["path"]} の sha256 が inputs.lock.json と違う（{h}）')
                continue
            self.text[(repo, i['path'])] = b.decode('utf-8')
        commits = collections.defaultdict(set)
        for i in self.lock['inputs']:
            commits[i['repo']].add(i['commit'])
        for r, cs in commits.items():
            if len(cs) != 1:
                bad.append(f'{r} の commit が1つに定まらない：{sorted(cs)}')
        if bad:
            raise BuildError('材料が inputs.lock.json と合わない：\n  ' + '\n  '.join(bad))
        self.commit = {r.split('/')[1]: cs.pop() for r, cs in commits.items()}

    def get(self, repo, path):
        if (repo, path) not in self.text:
            raise BuildError(f'inputs.lock.json に {repo}/{path} が無い')
        return self.text[(repo, path)]

    def tsv(self, repo, path):
        return read_tsv_text(self.get(repo, path), f'{repo}/{path}')


TD, SP = 'hino-town-docs', 'shiga-hino-plans'


def build(inp, local_dir=None):
    local_dir = local_dir or os.path.join(ROOT, 'data')
    log = []
    S = lambda f: inp.tsv(TD, 'data/struct/' + f)
    SHEET, KPI, BUN, TANTOU, ICHIRAN = (S(f'senryaku-{x}.tsv') for x in ('sheet', 'kpi', 'bun', 'tantou', 'ichiran'))
    AUDIT = inp.tsv(TD, 'data/struct/audit/senryaku.tsv')
    SOURCES = {r['id']: r for r in inp.tsv(TD, 'data/sources.tsv')}
    ISSUES = {y: inp.tsv(TD, f'data/struct/issues/hyoka-{y}-senryaku-kensho.tsv') for y in ('r6', 'r7')}
    TEXT = {y: inp.get(TD, f'data/text/hyoka-{y}-senryaku-kensho.txt') for y in YEARS}
    PLAN = json.loads(inp.get(SP, 'data/plans/senryaku2.json'))
    PRAW = {b: inp.get(SP, f'data/text_raw/senryaku2/{f}.txt').split('\f') for b, f in list(BAN_FILE.items()) + [(TAISHO, TAISHO)]}
    PSRC = {}
    for r in inp.tsv(SP, 'data/sources_index.tsv'):
        if r['id'] == 'senryaku2':
            PSRC[r['file'] or 'keisai:' + r['url']] = r
    TAIO = read_tsv_text(open(os.path.join(local_dir, 'shihyo-taio.tsv'), encoding='utf-8').read(), 'data/shihyo-taio.tsv', True)
    KEIK = read_tsv_text(open(os.path.join(local_dir, 'shihyo-keikaku.tsv'), encoding='utf-8').read(), 'data/shihyo-keikaku.tsv', True)

    # ---- 1. 検収の台帳：5つの表の全部の行が台帳にあり、checked が ✓
    akey = collections.defaultdict(dict)
    for a in AUDIT:
        akey[a['table']][a['row']] = a['checked']
    rowkey = {
        'senryaku-sheet': (SHEET, lambda r: f"{r['doc']}/{r['page']}"),
        'senryaku-kpi': (KPI, lambda r: f"{r['doc']}/{r['page']}/{r['shihyo_n']}/{r['shu']}/{r['nendo']}"),
        'senryaku-bun': (BUN, lambda r: f"{r['doc']}/{r['page']}/{r['ran']}/{r['n']}"),
        'senryaku-tantou': (TANTOU, lambda r: f"{r['doc']}/{r['page']}/{r['n']}"),
        'senryaku-ichiran': (ICHIRAN, lambda r: f"{r['doc']}/{r['kihon_no']}-{r['no']}/{r['nendo']}"),
    }
    bad = []
    for t, (rows, kf) in rowkey.items():
        ks = [kf(r) for r in rows]
        if len(set(ks)) != len(ks):
            bad.append(f'{t}：同じ行が2つある')
        miss = [k for k in ks if akey[t].get(k) != '✓']
        if miss:
            bad.append(f'{t}：検収の台帳に無いか ✓ でない行 {len(miss)}（{miss[:3]}）')
        if len(akey[t]) != len(ks):
            bad.append(f'{t}：台帳の行 {len(akey[t])} と表の行 {len(ks)} が違う')
    if bad:
        raise BuildError('検収の台帳と合わない：\n  ' + '\n  '.join(bad))
    log.append(f'検収の台帳：5つの表の {sum(len(v[0]) for v in rowkey.values())} 行が台帳にあり、すべて ✓')

    # ---- 2. 報告書の表紙の発行の年月（data/text の最初の40行の「令和◯年◯月」の行）
    hakko = {}
    for y in YEARS:
        ls = [l.strip() for l in TEXT[y].split('\n')[:40]]
        if nsp(ls[1]) != nsp(f'施策検証結果報告書（令和{y[1]}年度）'):
            raise BuildError(f'{y} の報告書の2行目が題と違う：{ls[1]}')
        ms = [l for l in ls if re.fullmatch(r'令和[０-９0-9]+年[０-９0-9]+月', nsp(l))]
        if len(ms) != 1:
            raise BuildError(f'{y} の報告書の表紙に発行の年月が1つでない：{ms}')
        m = re.fullmatch(r'令和(\d+)年(\d+)月', nsp(ms[0]))
        hakko[y] = {'ji': f'令和{int(m.group(1))}年{int(m.group(2))}月', 'genten': ms[0], 'nen': int(m.group(1)), 'tsuki': int(m.group(2))}
    log.append('報告書の表紙の年月：' + '、'.join(f"{YJ[y]} {hakko[y]['ji']}" for y in YEARS))

    # ---- 3. 総合戦略の版の表紙（text_raw の最初の10行）と延長のお知らせ
    def cover(b):
        return nsp('\n'.join(PRAW[b][0].split('\n')[:12]))
    ban_date = {}
    for b, pat in (('r3', r'令和3\(2021\)年3月'), ('r4', r'令和4\(2022\)年12月改訂'), ('r6', r'令和6\(2024\)年3月改訂')):
        if not re.search(pat, cover(b)):
            raise BuildError(f'総合戦略の {b} 版の表紙に {pat} が無い')
    ban_date = {'r3': (3, 3), 'r4': (4, 12), 'r6': (6, 3)}
    if not re.search(r'第2期/令和3\(2021\)年度~令和7\(2025\)年度', cover('r6')):
        raise BuildError('総合戦略の表紙に計画期間の字が無い')
    encho = [r for k, r in PSRC.items() if k.startswith('keisai:') and '延長' in r['label']]
    if len(encho) != 1 or '2026年1月27日公開' not in encho[0]['note'] or '令和3(2021)年度から令和8(2026)年度' not in encho[0]['note']:
        raise BuildError('shiga-hino-plans の sources_index.tsv に計画期間の延長のお知らせの行が無いか、字が違う')
    encho = encho[0]
    log.append('総合戦略の版の表紙：令和3年3月、令和4年12月改訂、令和6年3月改訂。延長のお知らせ：2026年1月27日公開')

    # ---- 4. 取り組み：総合戦略の取り組み（senryaku2.json の programs）に、基本目標の番号・取り組みの番号・名前で結び付ける
    tab = next(t for t in PLAN['tabs'] if t['id'] == 'torikumi')
    prog, kihon = {}, None
    for b in tab['blocks']:
        if b.get('type') == 'heading' and b.get('text', '').startswith('基本目標'):
            m = re.fullmatch(r'基本目標([0-9]+) (.+)', b['text'])
            if not m:
                raise BuildError(f"senryaku2.json の見出しの形が違う：{b['text']}")
            kihon = (m.group(1), m.group(2))
        if b.get('type') != 'programs':
            continue
        for g in b['groups']:
            for it in g['items']:
                k = f"{kihon[0]}-{it['no']}"
                if k in prog:
                    raise BuildError(f'senryaku2.json に取り組み {k} が2つある')
                prog[k] = dict(key=it['key'], kihon=kihon[1], houkou=g['name'], name=it['name'], dept=it['dept'])
    if len(prog) != EXPECT['torikumi'] or sorted(p['key'] for p in prog.values()) != [f'e{i:03d}' for i in range(1, 41)]:
        raise BuildError('senryaku2.json の取り組みが e001〜e040 の40でない')
    SH = collections.defaultdict(dict)
    PK = {}
    bad = []
    for r in SHEET:
        y = docy(r['doc'])
        if not y:
            continue
        k = f"{r['kihon_no']}-{r['no']}"
        p = prog.get(k)
        if p is None or norm_name(p['name']) != norm_name(r['name']) or norm_name(p['kihon']) != norm_name(r['kihon']):
            bad.append(f"{r['doc']} p.{r['page']}：{k} {r['name']}")
            continue
        if y in SH[k]:
            bad.append(f"{r['doc']}：{k} のシートが2つ")
        SH[k][y] = r
        PK[(r['doc'], r['page'])] = k
    if bad:
        raise BuildError('総合戦略の取り組みに結び付かないシート：\n  ' + '\n  '.join(bad))
    IDS = sorted(SH, key=keyf)
    if len(IDS) != 40 or not all(set(SH[k]) == set(YEARS) for k in IDS):
        raise BuildError('5冊の報告書に、40の取り組みのシートがそろっていない')
    log.append('取り組み：5冊の200枚のシートを、総合戦略の e001〜e040 に結び付けた')

    TAN = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in TANTOU:
        TAN[PK[(r['doc'], r['page'])]][docy(r['doc'])].append((int(r['n']), r['ji']))
    TAN = {k: {y: [j for _, j in sorted(v[y])] for y in v} for k, v in TAN.items()}
    BU = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    BNOTE = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in BUN:
        k, y = PK[(r['doc'], r['page'])], docy(r['doc'])
        BU[k][y][r['ran']].append((int(r['n']), r['line']))
        if 'ひとまとめに書かれている' in r['note'] and r['ran'] in ('dekiteinai', 'konnan'):
            m = re.search(r'見出し「([^」]+)」', r['note'])
            BNOTE[k][y].add(m.group(1) if m else '')

    # ---- 5. 一覧の表（施策検証結果一覧表）
    IR = {}
    for r in ICHIRAN:
        IR[(docy(r['doc']), f"{r['kihon_no']}-{r['no']}", r['nendo'].lower())] = r
    if len(IR) != EXPECT['ichiran']:
        raise BuildError(f'一覧の表の行が {len(IR)}（{EXPECT["ichiran"]} のはず）')

    def irow(d, k, y):
        r = IR[(d, k, y)]
        if r['note'] == '斜線':
            if any(r[c] for c in TCOLS):
                raise BuildError(f'斜線の行に字がある：{d} {k} {y}')
            return None
        if not all(r[c] for c in TCOLS) or not re.fullmatch(r'量[SABCD]', r['ryo']) or not re.fullmatch(r'質[SABCD]', r['shitsu']) \
                or not re.fullmatch(r'[SABCD]', r['kekka']):
            raise BuildError(f'一覧の表の行の形が違う：{d} {k} {y}')
        return r

    def pts(r):
        v = [int(r[c]) for c in TCOLS[:6]]
        if sum(v[:5]) != v[5]:
            raise BuildError(f"①〜⑤の和が合計と違う：{r['doc']} {r['kihon_no']}-{r['no']} {r['nendo']}")
        return v

    def in_hani(h, v):
        return [a for a, lo, hi in h if lo <= v <= hi][0]

    for (d, k, y), r in IR.items():
        if r['note'] == '斜線':
            irow(d, k, y)
            continue
        v = pts(irow(d, k, y))
        if '量' + in_hani(RYO_HANI, v[0]) != r['ryo'] or '質' + in_hani(SHITSU_HANI, sum(v[1:5])) != r['shitsu']:
            raise BuildError(f'点と区分が本文の境目と合わない：{d} {k} {y}')
    for k in IDS:
        for y in YEARS:
            if irow(y, k, y)['kekka'] != SH[k][y]['kekka']:
                raise BuildError(f'一覧の表とシートの検証結果が違う：{k} {y}')
    log.append('一覧の表：1,000行の①〜⑤の和と合計、点と区分の境目、各年度の行とシートの検証結果が合う')
    rtext = lambda r: ' '.join(r[c] for c in TCOLS)
    ICH_DIFF, ICH_ALL = {}, []
    for k in IDS:
        for y in YEARS[:-1]:
            b = irow('r7', k, y)
            others = collections.OrderedDict()
            for d in YEARS[:-1]:
                a = irow(d, k, y)
                if a is not None and rtext(a) != rtext(b):
                    others.setdefault(rtext(a), []).append(d)
            if others:
                ICH_DIFF[(k, y)] = {'hist': [[ds, ji] for ji, ds in others.items()]}
        for y in YEARS:
            vals = [(d, rtext(irow(d, k, y))) for d in YEARS if irow(d, k, y) is not None]
            if len({v for _, v in vals}) > 1:
                ICH_ALL.append({'id': k, 'y': y, 'vals': vals})

    # ---- 6. 成果指標：対応の表（data/shihyo-taio.tsv）で、報告書の指標と総合戦略の版の指標をつなぐ
    if len(TAIO) != EXPECT['taio']:
        raise BuildError(f'対応の表の行が {len(TAIO)}（{EXPECT["taio"]} のはず）')
    # 確認の列（DESIGN.md ADR-4）。画面と kensho.json には出さない
    bad = []
    KAITO = {'kakunin-page-matome': {'53行とも、このとおりでよい'},
             'kakunin-page-1ken': {'同じ指標として結んでよい', '結ばない（別の指標）', '分からない'}}
    for t in TAIO:
        w = f"{t['torikumi_no']} の {t['shihyo_jun']}番め"
        if any(c not in t or t[c] is None for c in ('kakunin', 'kakunin_bi', 'kakunin_shikata', 'kaito', 'kaito_memo')):
            bad.append(f'{w}：確認の列が無い')
            continue
        if t['kakunin'] not in ('zumi', 'mikakunin'):
            bad.append(f"{w}：kakunin が「{t['kakunin']}」")
        if t['kakunin_bi'] and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', t['kakunin_bi']):
            bad.append(f"{w}：kakunin_bi が「{t['kakunin_bi']}」")
        if t['kakunin_shikata'] and t['kakunin_shikata'] not in KAITO:
            bad.append(f"{w}：kakunin_shikata が「{t['kakunin_shikata']}」")
        elif t['kakunin_shikata'] and t['kaito'] not in KAITO[t['kakunin_shikata']]:
            bad.append(f"{w}：kaito が「{t['kaito']}」")
        if t['kakunin'] == 'zumi' and not (t['kakunin_bi'] and t['kakunin_shikata'] and t['kaito']):
            bad.append(f'{w}：zumi なのに確認の日・しかた・答えが無い')
        if t['kakunin'] == 'zumi' and t['kaito'] in ('分からない', '結ばない（別の指標）'):
            bad.append(f"{w}：答えが「{t['kaito']}」なのに zumi")
        if bool(t['kaito']) != bool(t['kakunin_shikata']) or bool(t['kaito']) != bool(t['kakunin_bi']):
            bad.append(f'{w}：確認の日・しかた・答えの一部だけがある')
    if bad:
        raise BuildError('成果指標の対応の表の確認の列が決まりと合わない：\n  ' + '\n  '.join(bad))
    nz = sum(1 for t in TAIO if t['kakunin'] == 'zumi')
    log.append(f'成果指標の対応の表：依頼者が確認した行 {nz}、確認していない行 {len(TAIO) - nz}')
    KP = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))  # k -> y -> n -> rows
    KNAME = {}
    for r in KPI:
        k, y = PK[(r['doc'], r['page'])], docy(r['doc'])
        KP[k][y][int(r['shihyo_n'])].append(r)
        KNAME[(k, y, int(r['shihyo_n']))] = r['shihyo']
    claim = {}
    series = []         # 画面の成果指標の並び
    bad = []
    for t in TAIO:
        k = t['torikumi_no']
        if prog.get(k, {}).get('key') != t['torikumi_key']:
            bad.append(f"対応の表の {t['torikumi_key']} と {k} が総合戦略と合わない")
            continue
        rep = {}
        for y in YEARS:
            lab = t[f'hokoku_label_{y}']
            if not lab:
                continue
            hit = [n for n in KP[k][y] if nsp(KNAME[(k, y, n)]) == nsp(lab)]
            if len(hit) != 1:
                bad.append(f'{k} の {YJ[y]}の報告書に「{lab}」の指標が {len(hit)}')
                continue
            if (k, y, hit[0]) in claim:
                bad.append(f'{k} の {YJ[y]}の報告書の指標{hit[0]}を、対応の表の2行が指している')
            claim[(k, y, hit[0])] = t
            rep[y] = hit[0]
        bans = {b: t[f'keikaku_label_{b}'] for b in BANS if t[f'keikaku_label_{b}']}
        base = dict(k=k, jun=int(t['shihyo_jun']), tsunagi=t['tsunagi'], note=t['note'])
        if t['tsunagi'] == 'fumei':
            # つながず、2つの指標として出す（作成者の決定 2026-12-07）。総合戦略の版の名前が報告書と同じ版と、違う版に分ける
            same = {b: l for b, l in bans.items() if any(nsp(l) == nsp(t[f'hokoku_label_{y}']) for y in rep)}
            other = {b: l for b, l in bans.items() if b not in same}
            series.append(dict(base, rep=rep, bans=same, fumei='shin'))
            series.append(dict(base, rep={}, bans=other, fumei='kyu'))
        else:
            series.append(dict(base, rep=rep, bans=bans))
    for (k, y, n) in KNAME:
        if (k, y, n) not in claim:
            bad.append(f'{k} の {YJ[y]}の報告書の指標{n}「{KNAME[(k, y, n)]}」が対応の表に無い')
    if bad:
        raise BuildError('成果指標の対応の表と合わない：\n  ' + '\n  '.join(bad))
    log.append(f'成果指標：対応の表の{len(TAIO)}行で、5冊の報告書の指標 {len(KNAME)} をすべてつないだ（fumei の1行は2つの指標として出す）')

    # 総合戦略の版の値（data/shihyo-keikaku.tsv）。字が、版の文字のそのページにあることを確かめる
    PV = {}
    bad = []
    for r in KEIK:
        if r['ban'] not in BANS:
            bad.append(f"版の字が違う：{r}")
            continue
        pg = nsp(PRAW[r['ban']][int(r['pdf_page']) - 1])
        for c in ('kijun', 'mokuhyo_r7'):
            if nsp(r[c]) not in pg:
                bad.append(f"{r['torikumi_no']} 指標{r['shihyo_jun']} {r['ban']}版の {c}「{r[c]}」が {r['pdf_page']}ページに無い")
        PV[(r['torikumi_no'], int(r['shihyo_jun']), r['ban'])] = r
    for s in series:
        for b, lab in s['bans'].items():
            r = PV.get((s['k'], s['jun'], b))
            if r is None:
                bad.append(f"{s['k']} 指標{s['jun']} の {b}版の値の行が無い")
                continue
            if nsp(lab).replace('※', '') not in nsp(PRAW[b][int(r['pdf_page']) - 1]).replace('※', ''):
                bad.append(f"{s['k']} 指標{s['jun']} の {b}版の名前「{lab}」が {r['pdf_page']}ページに無い")
    if len(PV) != sum(len(s['bans']) for s in series):
        bad.append('版の値の行の数が、対応の表の版の名前の数と違う')
    if bad:
        raise BuildError('総合戦略の版の値が、版の文字と合わない：\n  ' + '\n  '.join(bad))
    log.append(f'総合戦略の版の値：{len(PV)}行の基準値・目標値・名前が、3つの版の文字のそのページにある')

    UNITS = collections.defaultdict(set)

    def rep_view(k, y, n):
        """報告書 y の指標 n：名前、基準値、最終の目標値、年度の行"""
        rows = KP[k][y][n]
        kj = [r for r in rows if r['shu'] == 'kijun']
        m1 = [r for r in rows if r['shu'] == 'mokuhyochi' and nsp(r['nendo']) == '目標値【R7】']
        m2 = [r for r in rows if r['shu'] == 'mokuhyochi_shita' and nsp(r['nendo']) == '目標値【R7】']
        nen = {}
        for r in rows:
            if r['shu'] == 'nendo':
                yy = nendo_y(r['nendo'])
                if yy in nen:
                    raise BuildError(f'{k} {y} 指標{n} に {yy} の行が2つ')
                nen[yy] = r
        if m1:
            goal, gsrc = m1[0]['mokuhyo'], '目標値【R7】の行'
        elif m2:
            goal, gsrc = m2[0]['mokuhyo'], '目標値【R7】の行'
        elif 'r7' in nen:
            goal, gsrc = nen['r7']['mokuhyo'], '令和7年度の行の目標'
        else:
            goal, gsrc = '', ''
        return dict(name=rows[0]['shihyo'], page=int(rows[0]['page']), kijun=kj[0] if kj else None, goal=goal, gsrc=gsrc,
                    goal2=m2[0]['mokuhyo'] if (m1 and m2 and nsp(m2[0]['mokuhyo']) != nsp(m1[0]['mokuhyo'])) else '',
                    nen=nen, rows=rows)

    for s in series:
        s['view'] = {y: rep_view(s['k'], y, n) for y, n in s['rep'].items()}
        for y, v in s['view'].items():
            for r in v['rows']:
                if r['tani']:
                    UNITS[id(s)].add(r['tani'])
                if r['shu'] != 'nendo':
                    ji = r['jisseki'] if r['shu'] == 'kijun' else r['mokuhyo']
                    m = re.match(r'^\s*[0-9０-９.,，]+\s*(.+)$', ji)
                    if m:
                        UNITS[id(s)].add(m.group(1))
        for b in s['bans']:
            UNITS[id(s)].add(PV[(s['k'], s['jun'], b)]['tani'])

    def base_form(x):
        x = nsp(x).replace('%', '').replace('(', '').replace(')', '')
        return re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', x)

    def norm_value(x, units):
        """全角と半角（括弧も）、空白、「%」、単位の字の有無、末尾の「.0」、括弧の有無、3桁ごとのカンマの有無を同じとみなす形"""
        x = base_form(x)
        for u in sorted({base_form(z) for z in units}, key=len, reverse=True):
            if u and x.endswith(u):
                x = x[:-len(u)]
                break
        return re.sub(r'\.0$', '', x)

    # ---- 7. 値の違い（同じ指標・同じ欄が、報告書によって違う所）と、その手がかり
    kaitei_label = {'r4': '令和4年12月の改訂', 'r6': '令和6年3月の改訂'}

    def taisho_page(label, old, new):
        """新旧対照表のページのうち、名前と改正前・改正後の値がある所"""
        hits = []
        for i, pg in enumerate(PRAW[TAISHO], 1):
            p = nsp(pg)
            if nsp(label).replace('※', '')[:12] in p and nsp(old) in p and nsp(new) in p:
                hits.append(i)
        return hits

    def sokutei_reason(s):
        out = []
        for y, v in s['view'].items():
            for r in v['rows']:
                for c in ('mokuhyo', 'jisseki'):
                    if '測定しない' in r[c] and len(nsp(r[c])) > 12:
                        out.append({'doc': y, 'page': v['page'], 'ji': r[c].strip(), 'where': YJ[nendo_y(r['nendo'])] if r['shu'] == 'nendo' else nsp(r['nendo'])})
        return out

    DIFFS = []
    for si, s in enumerate(series):
        if not s['view']:
            continue
        us = UNITS[id(s)]
        cols = []
        kj = {y: v['kijun']['jisseki'] for y, v in s['view'].items() if v['kijun']}
        cols.append(('kijun', None, kj))
        cols.append(('goal', None, {y: v['goal'] for y, v in s['view'].items() if v['gsrc']}))
        ys = sorted({yy for v in s['view'].values() for yy in v['nen']}, key=YEARS.index)
        for yy in ys:
            for c in COLJ:
                cols.append((c, yy, {y: v['nen'][yy][c] for y, v in s['view'].items() if yy in v['nen']}))
        for col, yy, vals in cols:
            if len({norm_value(x, us) for x in vals.values()}) < 2:
                continue
            item = {'si': si, 'col': col, 'y': yy, 'vals': [[y, vals[y]] for y in YEARS if y in vals]}
            if any('測定しない' in x for x in vals.values()):
                item['kind'] = 'b'
                item['reason'] = sokutei_reason(s)
                if not item['reason']:
                    raise BuildError(f"{s['k']} 指標{s['jun']}：「測定しない」の理由の文が報告書に無い")
            elif col in ('kijun', 'goal') and s['bans']:
                pc = 'kijun' if col == 'kijun' else 'mokuhyo_r7'
                pvals = [(b, PV[(s['k'], s['jun'], b)][pc]) for b in BANS if b in s['bans']]
                item['plan'] = [[b, x, int(PV[(s['k'], s['jun'], b)]['pdf_page'])] for b, x in pvals]
                # 報告書の値がどれも版の値のどれかと同じで、報告書の順に版の順が戻らないとき、改訂と合うとする
                prev, ok = -1, True
                for y, x in item['vals']:
                    idx = [i for i, (b, px) in enumerate(pvals) if norm_value(px, us) == norm_value(x, us) and i >= prev]
                    if not idx:
                        ok = False
                        break
                    prev = idx[0]
                if ok:
                    rv = {norm_value(x, us) for _, x in item['vals']}
                    kai = []
                    for (b0, x0), (b1, x1) in zip(pvals, pvals[1:]):
                        if norm_value(x0, us) != norm_value(x1, us) and norm_value(x0, us) in rv and norm_value(x1, us) in rv:
                            e = {'ban': b1, 'label': kaitei_label[b1], 'from': x0, 'to': x1,
                                 'pages': [[b0, int(PV[(s['k'], s['jun'], b0)]['pdf_page'])], [b1, int(PV[(s['k'], s['jun'], b1)]['pdf_page'])]]}
                            if b1 == 'r6':
                                tp = taisho_page(s['bans'].get('r6', ''), x0, x1)
                                if len(tp) != 1:
                                    raise BuildError(f"{s['k']} 指標{s['jun']}：新旧対照表に {x0} と {x1} のページが {len(tp)}")
                                e['taisho'] = tp[0]
                            kai.append(e)
                    if not kai:
                        raise BuildError(f"{s['k']} 指標{s['jun']} {col}：改訂と合うが、改訂の前後の値が報告書に無い")
                    item['kind'] = 'a'
                    item['kaitei'] = kai
                else:
                    item['kind'] = 'c'
            else:
                item['kind'] = 'c'
            DIFFS.append(item)

    # ---- 8. 「注」：令和7年度の報告書の値について、ほかの報告書や総合戦略の版に別の値が書かれている所
    DMAP = {(d['si'], d['col'], d['y']): d for d in DIFFS}

    def group(pairs):
        g = collections.OrderedDict()
        for y, x in pairs:
            g.setdefault(x, []).append(y)
        return [[ys, x] for x, ys in g.items()]

    def note_for(si, s, col, yy):
        us = UNITS[id(s)]
        if col in ('kijun', 'goal'):
            vals = {y: (v['kijun']['jisseki'] if v['kijun'] else None) if col == 'kijun' else (v['goal'] if v['gsrc'] else None)
                    for y, v in s['view'].items()}
        else:
            vals = {y: v['nen'][yy][col] for y, v in s['view'].items() if yy in v['nen']}
        v7 = vals.get('r7')
        if v7 is None:
            return None
        others = sorted([(y, x) for y, x in vals.items() if y != 'r7' and x is not None and norm_value(x, us) != norm_value(v7, us)],
                        key=lambda z: YEARS.index(z[0]))
        out = {}
        if others:
            out['hist'] = group(others)
        if col in ('kijun', 'goal') and 'r6' in s['bans']:
            pc = 'kijun' if col == 'kijun' else 'mokuhyo_r7'
            if norm_value(PV[(s['k'], s['jun'], 'r6')][pc], us) != norm_value(v7, us):
                out['plan'] = [[b, PV[(s['k'], s['jun'], b)][pc], int(PV[(s['k'], s['jun'], b)]['pdf_page'])] for b in BANS if b in s['bans']]
        d = DMAP.get((si, col, yy))
        if d and d['kind'] == 'a':
            out['kai'] = [{'label': k['label'], 'from': k['from'], 'to': k['to']} for k in d['kaitei']]
        if d and d['kind'] == 'b':
            out['reason'] = d['reason']
        return out or None

    # 総合戦略の改訂で改めた所（成果指標）：版の値と名前を、前の版と比べる
    KAITEI = []
    for b0, b1 in (('r3', 'r4'), ('r4', 'r6')):
        rows = []
        for si, s in enumerate(series):
            us = UNITS[id(s)]
            p0, p1 = PV.get((s['k'], s['jun'], b0)) if b0 in s['bans'] else None, PV.get((s['k'], s['jun'], b1)) if b1 in s['bans'] else None
            if not p0 and not p1:
                continue
            ent = {'si': si, 'k': s['k'], 'ban': b1, 'items': [],
                   'pages': [[b, int(p['pdf_page'])] for b, p in ((b0, p0), (b1, p1)) if p]}
            if p0 and not p1:
                ent['items'].append({'what': 'del', 'name': s['bans'][b0], 'kijun': p0['kijun_nendo'] + '：' + p0['kijun'], 'goal': p0['mokuhyo_r7']})
            elif p1 and not p0:
                ent['items'].append({'what': 'add', 'name': s['bans'][b1], 'kijun': p1['kijun_nendo'] + '：' + p1['kijun'], 'goal': p1['mokuhyo_r7']})
            else:
                if nsp(s['bans'][b0]) != nsp(s['bans'][b1]):
                    ent['items'].append({'what': 'name', 'from': s['bans'][b0], 'to': s['bans'][b1]})
                for c, lab in (('kijun', '基準値'), ('mokuhyo_r7', '目標値（令和7年度）')):
                    x0, x1 = (p0['kijun_nendo'] + '：' + p0[c], p1['kijun_nendo'] + '：' + p1[c]) if c == 'kijun' else (p0[c], p1[c])
                    if nsp(x0) != nsp(x1):
                        ent['items'].append({'what': c, 'label': lab, 'from': x0, 'to': x1})
            if not ent['items']:
                continue
            if b1 == 'r6':
                lab = s['bans'].get('r6') or s['bans'].get('r4')
                tp = []
                for i, pg in enumerate(PRAW[TAISHO], 1):
                    if nsp(lab).replace('※', '')[:12] in nsp(pg):
                        tp.append(i)
                if len(tp) != 1:
                    raise BuildError(f"{s['k']} 指標{s['jun']}：新旧対照表に名前のあるページが {len(tp)}")
                ent['taisho'] = tp[0]
            rows.append(ent)
        KAITEI.append({'ban': b1, 'label': kaitei_label[b1], 'rows': rows})
    log.append('総合戦略の改訂で改めた成果指標：' + '、'.join(f"{k['label']} {len(k['rows'])}" for k in KAITEI))

    # 報告書で「測定しない」とされた成果指標と、途中から載った成果指標
    HOKOKU = []
    for si, s in enumerate(series):
        if not s['view']:
            continue
        rs = sokutei_reason(s)
        if rs:
            first = min((y for y, v in s['view'].items() if any('測定しない' in r['mokuhyo'] + r['jisseki'] for r in v['rows'])), key=YEARS.index)
            HOKOKU.append({'si': si, 'k': s['k'], 'what': 'sokutei', 'y': first, 'reason': rs})
        present = [y for y in YEARS if y in s['view']]
        if present[0] != 'r3':
            HOKOKU.append({'si': si, 'k': s['k'], 'what': 'kara', 'y': present[0], 'page': s['view'][present[0]]['page'],
                           'bans': [b for b in BANS if b in s['bans']]})

    # ---- 9. 取り組みごとのデータ
    def depts_of(field):
        out = []
        for part in field.split('、'):
            part = re.sub(r'^R\d+：', '', part.strip())
            if part not in KA_ORDER:
                raise BuildError(f'担当部署の字が、並びの表に無い：{part}')
            out.append(part)
        return out

    def sheet_notes(note):
        out = []
        for part in note.split('。'):
            qs = re.findall(r'「[^」]+」', part)
            if part.startswith('欄の見出しが決まりと違う'):
                out.append('この年度のシートの欄の見出しは、次の字です：' + '・'.join(qs))
            elif part.startswith('決まりの見出しが無い'):
                out.append('この年度のシートには、次の欄の見出しがありません：' + '・'.join(qs))
        return out

    def hist(vals):
        g = collections.OrderedDict()
        for y in YEARS[:-1]:
            if vals[y] != vals['r7']:
                g.setdefault(json.dumps(vals[y], ensure_ascii=False), []).append(y)
        return [[ys, json.loads(v)] for v, ys in g.items()]

    kihon_names, torikumi = {}, []
    sidx = {}
    for k in IDS:
        s7 = SH[k]['r7']
        kihon_names[s7['kihon_no']] = s7['kihon']
        pos, inote, nen = {}, {}, {}
        for y in YEARS:
            v = pts(irow('r7', k, y))
            r = irow('r7', k, y)
            pos[y] = {'x': v[0], 'q': sum(v[1:5]), 'v': v, 'ryo': r['ryo'][1:], 'qk': r['shitsu'][1:], 'kekka': r['kekka']}
            if (k, y) in ICH_DIFF:
                inote[y] = ICH_DIFF[(k, y)]
            own = irow(y, k, y)
            nen[y] = {'kekka': SH[k][y]['kekka'], 'tasseido': SH[k][y]['tasseido'], 'v': pts(own),
                      'ryo': own['ryo'], 'shitsu': own['shitsu']}
        shihyo, plan_only = [], []
        for si, s in enumerate(series):
            if s['k'] != k:
                continue
            ban_info = [[b, s['bans'][b], PV[(k, s['jun'], b)]['kijun_nendo'], PV[(k, s['jun'], b)]['kijun'],
                         PV[(k, s['jun'], b)]['mokuhyo_r7'], int(PV[(k, s['jun'], b)]['pdf_page'])] for b in BANS if b in s['bans']]
            if 'r7' not in s['view']:
                if s['view']:
                    raise BuildError(f'{k} 指標{s["jun"]}：令和7年度の報告書に無いのに、ほかの報告書にある（画面の形が決まっていない）')
                plan_only.append({'bans': ban_info, 'fumei': s.get('fumei', '')})
                continue
            v7 = s['view']['r7']
            rows = []
            for yy in YEARS:
                if yy not in v7['nen']:
                    raise BuildError(f'{k} 指標{s["jun"]}：令和7年度の報告書に {yy} の行が無い')
                r = v7['nen'][yy]
                row = {'y': yy, 'mokuhyo': r['mokuhyo'], 'jisseki': r['jisseki'], 'tasseiritsu': r['tasseiritsu']}
                if r['tani']:
                    row['tani'] = r['tani']
                dm = {c: note_for(si, s, c, yy) for c in COLJ}
                dm = {c: x for c, x in dm.items() if x}
                if dm:
                    row['d'] = dm
                rows.append(row)
            names = {y: v['name'] for y, v in s['view'].items()}
            present = [y for y in YEARS if y in s['view']]
            byrep = {}
            for y in present:
                v = s['view'][y]
                if y in v['nen']:
                    r = v['nen'][y]
                    byrep[y] = {'mokuhyo': r['mokuhyo'], 'jisseki': r['jisseki'], 'tasseiritsu': r['tasseiritsu'], 'tani': r['tani'],
                                'n': s['rep'][y]}
            ent = {'si': si, 'name': v7['name'], 'present': present,
                   'names': hist({y: names.get(y, '') for y in YEARS}) if len(set(names.values())) > 1 else [],
                   'kijun': {'midashi': v7['kijun']['nendo'], 'ji': v7['kijun']['jisseki'], 'd': note_for(si, s, 'kijun', None)} if v7['kijun'] else None,
                   'goal': {'ji': v7['goal'], 'src': v7['gsrc'], 'd': note_for(si, s, 'goal', None)},
                   'rows': rows, 'byrep': byrep, 'bans': ban_info, 'tsunagi': s['tsunagi'], 'fumei': s.get('fumei', '')}
            shihyo.append(ent)
            sidx[si] = (k, len(shihyo) - 1)
        tan = {y: TAN[k][y] for y in YEARS}
        bun = {y: {ran: [x for _, x in sorted(v)] for ran, v in BU[k][y].items()} for y in YEARS}
        matome = {y: sorted(BNOTE[k][y]) for y in YEARS if BNOTE[k][y]}
        torikumi.append({
            'id': k, 'key': prog[k]['key'], 'kihon_no': s7['kihon_no'], 'name': s7['name'],
            'houkou': s7['houkou'], 'houkou_h': hist({y: SH[k][y]['houkou'] for y in YEARS}),
            'tantou': tan['r7'], 'tantou_h': hist(tan),
            'depts': sorted({d for f in tan['r7'] for d in depts_of(f)}, key=KA_ORDER.index),
            'page': {y: [int(SH[k][y]['page'])] + ([int(SH[k][y]['page']) + 1] if y in ('r6', 'r7') else []) for y in YEARS},
            'tasseido7': s7['tasseido'], 'pos': pos, 'inote': inote, 'nen': nen,
            'notes': {y: sheet_notes(SH[k][y]['note']) for y in YEARS if sheet_notes(SH[k][y]['note'])},
            'shihyo': shihyo, 'plan_only': plan_only, 'bun': bun, 'matome': matome,
        })
    n7 = sum(len(t['shihyo']) for t in torikumi)
    if n7 != EXPECT['shihyo_r7']:
        raise BuildError(f'令和7年度の報告書の成果指標が {n7}（{EXPECT["shihyo_r7"]} のはず）')
    for d in DIFFS + KAITEI[0]['rows'] + KAITEI[1]['rows'] + HOKOKU:
        if d['si'] in sidx:
            d['id'], d['n'] = sidx[d['si']]
        else:
            d['id'], d['n'] = d.get('k'), None
        del d['si']
    for t in torikumi:
        t['nchu'] = sum(1 for s in t['shihyo'] for x in [s['kijun'], s['goal']] if x and x['d']) + \
            sum(1 for s in t['shihyo'] for r in s['rows'] for c in r.get('d', {})) + len(t['inote'])
    KA_USED = [d for d in KA_ORDER if any(d in t['depts'] for t in torikumi)]

    count_a = {c: {y: 0 for y in YEARS} for c, _ in KUBUN}
    count_s = {c: {y: 0 for y in YEARS} for c, _ in KUBUN}
    for t in torikumi:
        for y in YEARS:
            count_a[t['pos'][y]['kekka']][y] += 1
            count_s[SH[t['id']][y]['kekka']][y] += 1
    pairs = collections.Counter((t['pos']['r3']['kekka'], t['pos']['r7']['kekka']) for t in torikumi)
    b_rows = sorted({a for a, _ in pairs}, key='SABCD'.index)
    b_cols = sorted({b for _, b in pairs}, key='SABCD'.index)

    def doc(y):
        s = SOURCES[f'hyoka-{y}-senryaku-kensho']
        return {'title': s['title'], 'url': s['url'], 'mb': f"{int(s['bytes']) / 1e6:.1f}", 'hakko': hakko[y]['ji'],
                'hakko_n': [hakko[y]['nen'], hakko[y]['tsuki']]}

    psrc = {s['id']: s for s in PLAN['sources']}

    def pdoc(fid, label):
        r = PSRC[fid + '.pdf']
        return {'label': label, 'url': r['url'], 'mb': f"{int(r['bytes']) / 1e6:.2f}" if int(r['bytes']) >= 1e6 else f"{int(r['bytes']) / 1e3:.0f}",
                'unit': 'MB' if int(r['bytes']) >= 1e6 else 'KB', 'off': psrc[fid].get('pdf_page_offset', 0)}
    plan_docs = {'r3': pdoc('x1', '令和3年3月策定の版'), 'r4': pdoc('sougousenryaku2_r4-12ver', '令和4年12月改訂版'),
                 'r6': pdoc('honpen', '令和6年3月改訂版'), 'taisho': pdoc(TAISHO, '新旧対照表（令和6年3月改正分）')}
    for b in ('r3', 'r4', 'r6'):
        if psrc[BAN_FILE[b]]['url'] != plan_docs[b]['url']:
            raise BuildError(f'senryaku2.json と sources_index.tsv の {b} 版の URL が違う')

    issues = []
    for y, rows in ISSUES.items():
        for r in rows:
            issues.append({'doc': y, 'no': r['no'], 'kind': r['kind'], 'page': r['page'], 'status': r['status']})

    data = {
        'docs': {y: doc(y) for y in YEARS}, 'plan_docs': plan_docs,
        'plan_page': PLAN['meta']['url'], 'encho': {'url': encho['url'], 'label': encho['label']},
        'page_url': SOURCES['hyoka-r7-senryaku-kensho']['page_url'],
        'kubun': KUBUN, 'years': YEARS, 'count_a': count_a, 'count_b': {a: {b: pairs.get((a, b), 0) for b in b_cols} for a in b_rows},
        'b_rows': b_rows, 'b_cols': b_cols, 'count_same': count_a == count_s,
        'kihon': kihon_names, 'ranj': RANJ, 'ran': RAN, 'colj': COLJ,
        'torikumi': torikumi, 'ka': KA_USED,
        'hani': [['量' + a, f'{hi}〜{lo}点'] for a, lo, hi in RYO_HANI] + [['質' + a, f'{hi}〜{lo}点'] for a, lo, hi in SHITSU_HANI],
        'ryo_hani': RYO_HANI, 'shitsu_hani': SHITSU_HANI,
        'diffs': DIFFS, 'iall': ICH_ALL, 'issues': issues, 'kaitei': KAITEI, 'hokoku': HOKOKU,
        'commit': inp.commit,
    }
    meta = {'ich_diff': ICH_DIFF, 'log': log, 'hakko': hakko, 'encho': encho, 'ban_date': ban_date}
    meta['kensho'] = kensho_json(data, inp, SH, irow, BU, TAN, BNOTE, series, SOURCES, prog, inp.get(TD, 'data/text_raw/hyoka-r7-senryaku-kensho.txt'))
    return data, meta


# ---- kensho.json：報告書の値だけを、取り組みごとにまとめたもの（形は README「データを使うとき」）
KJ_VERSION = 1
KJ_RAN = ['jokyo', 'seika', 'dekiteinai', 'konnan', 'kongo', 'fumaete', 'kadai', 'comment']
KJ_TEN = [('ten1', '①'), ('ten2', '②'), ('ten3', '③'), ('ten4', '④'), ('ten5', '⑤'), ('gokei', '合計')]
KJ_NOTE = ('値は、日野町くらし安心ひとづくり総合戦略（第2期）施策検証結果報告書の字のままです。'
           '年度ごとの検証（①〜⑤の点、合計、量的検証、質的検証、検証結果）と成果指標の値は、令和7年度の報告書の値です。'
           'ほかの年度の報告書に別の値が書かれている所は、「注」に、その報告書の値を入れています。'
           '「KPIの達成度」と文は、それぞれの年度の報告書の値です。'
           '機械で写したものを人が確かめていますが、誤りが残っていることがあります。使うときは、もとの報告書で確かめてください。')


KJ_DEF_PAGES = [6, 7, 8]   # 令和7年度の報告書の「２．検証方法」（PDF のページ）
KJ_RYO_PCT = {'S': '100%～90%以上', 'A': '90%未満～70%以上', 'B': '70%未満～50%以上', 'C': '50%未満～30%以上', 'D': '30%未満～0%以上'}
KJ_SHITSU = {'S': '内容を十分に理解し、取り組みにより達成している', 'A': '内容を理解した取り組みを実施し、課題解決や達成に向けた取り組みができている',
             'B': '内容を理解し、取り組みができている', 'C': '概ね内容を踏まえているが、取り組みが不十分', 'D': 'あまり内容を踏まえて取り組めていない'}
KJ_TEN_DEF = {
    '②': ('施策の取り組み状況', '【取り組み状況】施策の内容を踏まえた取り組みと検証ができているか'),
    '③': ('施策の今後の取り組み', '【今後の取り組み】今後の取り組みは、施策の内容を踏まえ、改善策等を明記しているか'),
    '④': ('基本目標・基本的方向を踏まえた取り組み状況', '【取り組み状況】基本目標と基本的方向を踏まえた取り組みと検証ができているか'),
    '⑤': ('基本目標・基本的方向を踏まえた今後の取り組み', '【今後の取り組み】今後の取り組みは、基本目標と基本的方向性を踏まえ、改善策等を明記しているか'),
}
KJ_KPI_STEPS = ['100%'] + [f'{a}%未満～{a - 10}%以上' for a in range(100, 0, -10)]


def kj_definition(text7, src7):
    """kensho.json の冒頭の「定義」。点・区分・検証結果の字は、令和7年度の報告書の「２．検証方法」の字を写し、
    そのページの原典の文字（data/text_raw。表の行が切れない）に在ることを確かめる"""
    pages = text7.split('\f')
    body = ''.join(nsp(pages[p - 1]) for p in KJ_DEF_PAGES).replace('〜', '~')
    def have(x):
        if nsp(x).replace('〜', '~') not in body:
            raise BuildError(f'定義の字「{x}」が、令和7年度の報告書の {KJ_DEF_PAGES} ページに無い')
        return x
    have('ＫＰＩの達成度※ＫＰＩが複数の場合は、平均点')
    have('点数配分１０点')
    have('点数配分２０点')
    for x in KJ_KPI_STEPS:
        have(x)
    ten = {'①': '量的検証項目（点数配分10点）。KPIの達成度（※KPIが複数の場合は、平均点）。'
                 + '、'.join(f'{10 - i}点：{x}' for i, x in enumerate(KJ_KPI_STEPS))}
    for k, (name, q) in KJ_TEN_DEF.items():
        have(name)
        have(q)
        ten[k] = f'質的検証項目（5点～1点）。{name}。{q}'
    have('量的検証項目（ＫＰＩ）および質的検証項目（４項目）の検証点数の合計点数')
    have('３０点満点')
    ten['合計'] = '量的検証項目（KPI）および質的検証項目（4項目）の検証点数の合計点数（30点満点）'
    ryo = {}
    for a, lo, hi in RYO_HANI:
        have(f'量{a}{KJ_RYO_PCT[a]}{hi}点~{lo}点')
        ryo['量' + a] = f'KPIの達成度 {KJ_RYO_PCT[a]}（検証点数 {hi}〜{lo}点）'
    shitsu = {}
    for a, lo, hi in SHITSU_HANI:
        have(f'質{a}{KJ_SHITSU[a]}{hi}点~{lo}点')
        shitsu['質' + a] = f'{KJ_SHITSU[a]}（質的検証を行った4項目の合計点数 {hi}〜{lo}点）'
    kek = {}
    for (a, name), (lo, hi) in zip(KUBUN, [(25, 30), (19, 24), (13, 18), (7, 12), (1, 6)]):
        have(f'{a}{name}{hi}点~{lo}点')
        kek[a] = f'{name}（5項目の合計点数 {hi}〜{lo}点）'
    return {
        '読み方': ('値は、日野町くらし安心ひとづくり総合戦略（第2期）施策検証結果報告書の字のままです。数字も字で持ち、空は "" です。'
                 '年度は "R3"〜"R7"（令和3〜7年度）です。'
                 '年度ごとの検証と成果指標は、令和7年度の報告書の値です。「注」は、ほかの年度の報告書（その年度に出た報告書）の値です。'
                 '「KPIの達成度」と文は、それぞれの年度の報告書の値です。'
                 '点・区分・検証結果の意味は、令和7年度の報告書の「２．検証方法」によります（令和3〜6年度の報告書の点・区分・検証結果の基準も同じです）。'
                 'この JSON を分けて使うときは、この「定義」も一緒に渡してください。'),
        '点': ten, '量的検証の区分': ryo, '質的検証の区分': shitsu, '検証結果': kek,
        '項目': {
            '担当部署': '令和7年度の報告書の施策検証シートの担当部署の欄の字。欄ごとに1つ。時期の字のある欄は、その字のまま',
            '総合戦略の本文': '日野町くらし安心ひとづくり総合戦略（第2期）の、この取り組みの記載を指す key。計画ライブラリ（https://kken78.github.io/shiga-hino-plans/）の総合戦略（第2期）の事業の key（e001〜e040）',
            '年度ごとの検証': '令和7年度の報告書の「４．施策検証結果一覧」の表の、令和3〜7年度の行（①〜⑤の点、合計、量的検証、質的検証、検証結果）',
            'KPIの達成度': '令和4〜7年度の報告書の施策検証シートの「KPIの達成度」の欄の字（令和3年度の報告書のシートには、この欄が無い）',
            '成果指標': '令和7年度の報告書の施策検証シートの成果指標（報告書の順）。基準値は見出しの字（「基準値【R1】」など）と値、年度ごとの値は目標・実績・達成率、単位は単位の欄の字',
            '文': 'それぞれの年度の報告書の施策検証シートの、欄ごとの項目。欄が無いときは空の並び',
            '注': 'ほかの年度の報告書に、令和7年度の報告書と別の値が書かれている所の、その報告書の値',
            '注記': 'そのシートについての断り（欄の見出しの字が決まりの字と別のシート、見出しが無いシート、2つの欄がひとまとめに書かれたシートなど）',
            'ページ': '報告書の PDF のページ番号（印刷されたページ番号ではない）',
        },
        '入れていないもの': '報告書に無い値（点の差、質的検証の4項目の点の和、検証結果の数など）、②〜⑤の点ごとの評価の文、成果指標と総合戦略の版の対応、基本目標別の検証、交付金事業の検証、検証のまとめ',
        '定義のもと': [{'報告書': '令和7年度', 'ページ': KJ_DEF_PAGES, 'url': src7['url']}],
    }


def kensho_json(data, inp, SH, irow, BU, TAN, BNOTE, series, SOURCES, prog, text7):
    """報告書の値だけ。計算した値・画面のための項目・下書きの表による対応は入れない"""
    YU = lambda y: y.upper()
    by_t = {t['id']: t for t in data['torikumi']}
    out_t = []
    for k in [t['id'] for t in data['torikumi']]:
        t = by_t[k]
        s7 = SH[k]['r7']
        nen = []
        for y in YEARS:
            r = irow('r7', k, y)
            e = {'年度': YU(y), '点': {lab: r[c] for c, lab in KJ_TEN}, '量的検証': r['ryo'], '質的検証': r['shitsu'], '検証結果': r['kekka'], '注': []}
            for d in YEARS[:-1]:
                o = irow(d, k, y)
                if o is not None and any(o[c] != r[c] for c in TCOLS):
                    e['注'].append({'報告書': YJ[d], '点': {lab: o[c] for c, lab in KJ_TEN}, '量的検証': o['ryo'], '質的検証': o['shitsu'], '検証結果': o['kekka']})
            nen.append(e)
        kpi = [{'年度': YU(y), '値': SH[k][y]['tasseido'], 'ページ': int(SH[k][y]['page'])} for y in YEARS[1:]]
        if SH[k]['r3']['tasseido']:
            raise BuildError(f'{k}：令和3年度の報告書のシートに「KPIの達成度」の字がある')
        shihyo = []
        ents = sorted(t['shihyo'], key=lambda e: series[e['si']]['rep']['r7'])
        for e in ents:
            s = series[e['si']]
            v7 = s['view']['r7']
            units = sorted({r['tani'] for r in e['rows'] if r.get('tani')})
            if len(units) != 1:
                raise BuildError(f'{k} {e["name"]}：単位が1つでない {units}')
            chu = []
            if e['kijun'] and e['kijun']['d']:
                for ys, x in e['kijun']['d'].get('hist', []):
                    for y in ys:
                        chu.append({'年度': '', '項目': '基準値', '報告書': YJ[y], '値': x})
            for r in e['rows']:
                for c, lab in COLJ.items():
                    d = r.get('d', {}).get(c)
                    for ys, x in (d or {}).get('hist', []):
                        for y in ys:
                            chu.append({'年度': YU(r['y']), '項目': lab, '報告書': YJ[y], '値': x})
            chu.sort(key=lambda z: (z['年度'], ['基準値', '目標', '実績', '達成率'].index(z['項目']), z['報告書']))
            shihyo.append({
                '指標名': e['name'], '単位': units[0], 'ページ': v7['page'],
                '基準値': {'年度の字': e['kijun']['midashi'], '値': e['kijun']['ji']} if e['kijun'] else None,
                '年度ごとの値': [{'年度': YU(r['y']), '目標': r['mokuhyo'], '実績': r['jisseki'], '達成率': r['tasseiritsu']} for r in e['rows']],
                '注': chu})
        bun = []
        for y in YEARS:
            b = {'年度': YU(y), '報告書': YJ[y], 'ページ': t['page'][y]}
            for ran in KJ_RAN:
                b[RANJ[ran]] = [x for _, x in sorted(BU[k][y].get(ran, []))]
            notes = list(t['notes'].get(y, []))
            for h in sorted(BNOTE[k][y]):
                notes.append(f'報告書では、見出し「{h}」の下に、「実施できていないこと」と「実施が困難なこと」がひとまとめに書かれています。2つの欄に同じ項目を入れています。')
            if y in ('r3', 'r4') and not any('実施していること' in n for n in notes):
                notes.append('この年度の報告書では、「実施したことの成果や効果」の欄の見出しは「実施していること」です。')
            b['注記'] = notes
            bun.append(b)
        out_t.append({
            'ID': k, '基本目標№': int(s7['kihon_no']), '取り組み№': int(s7['no']), '取り組み名': s7['name'], '取り組みの方向': s7['houkou'],
            '担当部署': TAN[k]['r7'], '総合戦略の本文': {'key': prog[k]['key']},
            '年度ごとの検証': nen, 'KPIの達成度': kpi, '成果指標': shihyo, '文': bun})
    return {
        '形の版': KJ_VERSION,
        '作成': {'材料': dict(inp.commit)},
        '出典': [{'年度': YU(y), '題': SOURCES[f'hyoka-{y}-senryaku-kensho']['title'], 'url': SOURCES[f'hyoka-{y}-senryaku-kensho']['url'],
                  '資料のid': f'hyoka-{y}-senryaku-kensho'} for y in YEARS],
        '値について': KJ_NOTE,
        '定義': kj_definition(text7, SOURCES['hyoka-r7-senryaku-kensho']),
        '基本目標': [{'基本目標№': int(n), '名前': data['kihon'][n]} for n in sorted(data['kihon'], key=int)],
        '取り組み': out_t,
    }
