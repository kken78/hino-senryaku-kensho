"""第1期（平成27〜令和2年度）のページ dai1ki.html を作る（DESIGN.md ADR-19）。

第2期のページ（tools/build.py の TEMPLATE と部品）を、下の置き換えの表で第1期の字と動きに替えて使う。第2期の index.html を1バイトも
変えないために、第2期の型は変えず、第1期だけをこの表で替える（第2期の型に差し込みの印を置くと、第2期の出力が変わるため）。
置き換えは、元の字がちょうど決めた数だけあるときだけ行い、違えば止める（第2期の画面を直したときに、ここで気づけるように）。
年度の並び・基準の報告書・年度の字・施策の数は data（data-dai1ki.js）から取り、JS にも Python にも年度を直に書かない。
最後に、第2期の年度・字が残っていないことと、JS に年度の印（"r2"・"h28" など）が直に書かれていないことを確かめる。
年表は第2期と同じ関数（tools/build.py の np_zu・nenpyo_table）で作る。
"""
import json
import re

import build as P
import build_data as B
import build_data1 as B1



def yrange(YJ, a, b):
    """「平成27〜令和2年度」「令和3〜7年度」の形（年度の印 a から b まで）"""
    ja, jb = YJ[a][:-2], YJ[b][:-2]
    return f'{ja}〜{jb[2:] if ja[:2] == jb[:2] else jb}年度'


def title1(D):
    return f'総合戦略の検証（第1期 {yrange(D["yj"], D["years"][0], D["base"])}）'


def R(t, old, new, n=1):
    c = t.count(old)
    if (n is None and c == 0) or (n is not None and c != n):
        raise B.BuildError(f'第1期の置き換え：「{old[:60]}」が {c} か所（{n} のはず）')
    return t.replace(old, new)


def RS(t, start, end, new):
    """start から end（end を含む）までを new に替える。start は1か所だけ"""
    i = t.find(start)
    if i < 0 or t.find(start, i + 1) >= 0:
        raise B.BuildError(f'第1期の置き換え：始まり「{start[:60]}」が1か所でない')
    j = t.find(end, i)
    if j < 0:
        raise B.BuildError(f'第1期の置き換え：終わり「{end[:60]}」が無い')
    return t[:i] + new + t[j + len(end):]


def ext(url, text, pdf=True):
    return P.ext(url, text, pdf)


# 第1期にだけ足す JS（年度の字、施策内容、読めない字の印、KPI の見直し、一覧表のコメント、平成28年度の枠）
JS1 = r'''
/* 第1期：年度の並びは D.years の順（年度を直に書かない） */
function yrs(ys){var ix=ys.map(function(y){return YS.indexOf(y);}).sort(function(a,b){return a-b;}),out=[],i=0;
  function era(y){return YJ[y].slice(0,2);}
  function nn(y){return YJ[y].slice(2,-2);}
  while(i<ix.length){var j=i;while(j+1<ix.length&&ix[j+1]===ix[j]+1)j++;
    var a=YS[ix[i]],b=YS[ix[j]];
    out.push(i===j?YJ[a]:era(a)===era(b)?era(a)+nn(a)+"〜"+nn(b)+"年度":YJ[a]+"〜"+YJ[b]);i=j+1;}
  return out.join("、");}
/* 担当部署：報告書のシートの欄の字。同じ名前が2つ以上の欄にあるときは1回にまとめ、欄の順に並べる（DESIGN.md ADR-19） */
function tanU(a){var o=[];a.forEach(function(x){if(o.indexOf(x)<0)o.push(x);});return o;}
function tanJ(a){return tanU(a).map(esc).join("、");}
function tanDup(t){return tanU(t.tantou).length<t.tantou.length;}
var TANDUP="報告書のシートでは、同じ課の名前が2つ以上の欄に書かれています。このページでは、同じ名前を1回にまとめています。";
/* 項目の字。読めない字「〓」と、字を確かめている途中の項目に、そのことを添える */
var GETA="（「〓」は、もとの資料の画像で読み取れなかった字です）";
/* 数でない達成率の字（「-」「#DIV/0!」など）：字のまま出し、その報告書にこの字で書かれていることを注にする */
function jiNote(v,y){return v!==""&&v!=null&&num(v)==null?dm(YJ[y]+"の報告書の達成率の欄に、この字（「"+v+"」）で書かれています。"):"";}
function bunItem(x){if(x==null)return '<span class="emp">この項目の字は、確かめている途中のため載せていません</span>';
  return esc(x)+(x.indexOf("〓")>=0?'<span class="same">'+GETA+'</span>':'');}
function naiyoHtml(t){var h=t.naiyo.length?'<ul class="naiyo">'+t.naiyo.map(function(x){return '<li>'+bunItem(x)+'</li>';}).join("")+'</ul>':'<span class="sub">空欄</span>';
  if(t.naiyo_h.length)h+='<span class="sub">（'+YJ[D.base]+'の報告書の字）</span>'+histHtml(t.naiyo_h,function(a){return a.join("／");});
  return h;}
/* KPI の見直し（シートが2ページの報告書の、2ページめの「（KPIの見直し内容）」の表。m.y はその報告書の年度）。「見直し無し」の指標には出さない（どの指標にも同じ文が並ぶため） */
function miLink(m){return '<a href="'+esc(m.url)+'#page='+m.page+'" target="_blank" rel="noopener">'+YJ[m.y]+'の報告書 PDF の'+m.page+'ページ'+NEWTAB+'</a>';}
function miHtml(s){var m=s.mi;if(!m)return "";
  if(m.riyu==="見直し無し"&&!m.rows.length)return "";
  var h='<div class="mi"><p class="mi-h">'+YJ[m.y]+'の報告書の<q>（KPIの見直し内容）</q>（'+miLink(m)+'）</p><dl class="kv"><dt>見直した理由</dt><dd><q>'+esc(m.riyu)+'</q></dd></dl>';
  if(m.rows.length)h+='<table class="t st"><caption class="vh">見直しの前と後の値</caption><thead><tr><th scope="col">年度</th><th scope="col">見直しの前</th><th scope="col">見直しの後</th></tr></thead><tbody>'+
    m.rows.map(function(r){return '<tr><th scope="row">'+esc(r[0])+'</th><td data-label="見直しの前">'+esc(r[1])+'</td><td data-label="見直しの後">'+esc(r[2])+'</td></tr>';}).join("")+'</tbody></table>';
  return h+'</div>';}
/* 報告書の文に足す段：一覧表の検証委員からのコメント（その年度の報告書）と、シートの下の枠（t.sai の [年度, 見出し, 項目]） */
function icomHtml(t,y){var c=t.icom[y];return c?listHtml(c.map(function(x){return [x,0];}),""):'<p class="sub">項目はありません</p>';}
function saiOf(t,y){return t.sai.filter(function(s){return s[0]===y;});}
function saiHtml(t,y){return saiOf(t,y).map(function(s){return '<p class="nb-s">'+esc(s[1])+'</p>'+listHtml(s[2].map(function(x){return [x,0];}),"");}).join("");}
/* 一覧表のコメントが、シートの外部検証のコメントと同じ字（空白を除いて比べる）なら、そのことだけを書く */
function icomSame(t,y){var f=function(a){return (a||[]).map(function(x){return String(x).replace(/\s/g,"");}).join("");};return !!t.icom[y]&&f(t.icom[y])===f(t.bun[y].comment);}
function icomBody(t,y){return icomSame(t,y)?'<p class="sub">この年度の報告書の一覧表のコメントは、シートの外部検証のコメントと同じ字です。</p>':'<p class="sub">この年度の報告書の一覧表で、施策ごとにまとめて書かれているコメントです。シートの外部検証のコメントと、字が同じでない所があります。</p>'+icomHtml(t,y);}
function extraBun(t,y){var h='<h6 class="nb-d">一覧表の<q>検証委員からのコメント</q></h6>'+icomBody(t,y);
  if(saiOf(t,y).length)h+='<h6 class="nb-d">シートの下の枠</h6>'+saiHtml(t,y);
  return h;}
'''


CSS1 = r'''
ul.naiyo{margin:0;padding-left:1.2em}
.mi{margin:var(--portal-sp1) 0;padding:var(--portal-sp1) var(--portal-sp2);border:1px solid var(--portal-line);border-radius:6px;background:var(--portal-card)}
.mi-h{font-weight:700;margin:0 0 4px}
/* 量的検証の点①に小数（平均点）があるので、①のますを広くし、字を折り返さない */
.pts{grid-template-columns:minmax(3.2em,1.6fr) repeat(4,minmax(0,1fr))}
.pt1{white-space:nowrap}
/* 年度が6つあるので、年度ごとの検証の数の表の幅の下限を広げる（狭い画面では横に送る。①〜⑤のますが重ならないように） */
.nen-t{min-width:960px}
'''


# 位置づけと年表のタブの、KPI の見直しの節（第2期の改訂の節の代わり）。見直しの表のある報告書の年度は D.minaoshi の y
MINAOSHI_JS = r'''  var MIJ=YJ[D.minaoshi[0].y];
  k+='<details class="kai"><summary><h3>'+MIJ+'の報告書で見直した成果指標（'+D.minaoshi.length+'件）</h3></summary><p class="sub">'+MIJ+'の報告書の施策検証シートの<q>（KPIの見直し内容）</q>の表のうち、<q>見直し無し</q>でないものです。見直した理由と、見直しの前と後の値は、報告書の字です。</p>';
  k+='<table class="t st dt"><colgroup><col style="width:22%"><col style="width:20%"><col><col style="width:22%"></colgroup><thead><tr><th scope="col">取り組み</th><th scope="col">成果指標</th><th scope="col">見直した理由と値</th><th scope="col">報告書のページ</th></tr></thead><tbody>';
  D.minaoshi.forEach(function(m){var t=BYID[m.id];
    k+='<tr><th scope="row">'+goLink(t)+'</th><td class="wide" data-label="成果指標">'+esc(m.name)+'</td><td class="vals" data-label="見直した理由と値"><span><q>'+esc(m.riyu)+'</q></span>'+m.rows.map(function(r){return '<span>'+esc(r[0])+'：見直しの前 <q>'+esc(r[1])+'</q>、後 <q>'+esc(r[2])+'</q></span>';}).join("")+'</td><td class="vals" data-label="報告書のページ"><span>'+miLink(m)+'</span></td></tr>';});
  k+='</tbody></table></details>';
  document.getElementById("kaitei").innerHTML=k;'''


def fiscal(ym):
    """（西暦, 月）の年度の西暦"""
    return ym[0] if ym[1] >= 4 else ym[0] - 1


def events1(D):
    """年表の出来事（前後の順。因果は書かない）。時期は、総合戦略の本編と改定版の題、報告書の表紙の字による"""
    YJ, pl, kd = D['yj'], D['plan'], D['plan_docs']['kaitei']
    m = re.search(r'(平成|令和)(\d+)（\d{4}）年(\d+)月', pl['q']['sakutei'])
    sakutei_ji = f'{m.group(1)}{m.group(2)}年{m.group(3)}月'
    k = B1.wareki_ym(re.search(r'(平成|令和)(\d+|元)年(\d+)月', kd['label']).group(0))
    hp = f"{kd['url']}#page={pl['page']}"
    ev = [dict(ym=tuple(pl['sakutei_ym']), ji=sakutei_ji, lane='plan', text='総合戦略を策定',
               src=ext(hp, f"令和2年3月改定版 {pl['page']}ページ")),
          dict(ym=(k[3], k[2]), ji=f'{k[0]}{"元" if k[1] == 1 else k[1]}年{k[2]}月', lane='plan',
               text=f'総合戦略を改定（{kd["label"].replace("日野町くらし安心ひとづくり総合戦略", "").strip("（）")}）。計画期間を{pl["encho_nen"]}年延長',
               src=ext(kd['url'], '令和2年3月改定版 表紙') + '、' + ext(hp, f"同 {pl['page']}ページ"))]
    for y in D['years']:
        d = D['docs'][y]
        ev.append(dict(ym=tuple(d['hakko_ym']), ji=d['hakko'], lane='rep', text=f'施策検証結果報告書（{YJ[y]}）',
                       src=ext(d['files'][0]['url'] + f"#page={d['hakko_page']}", f'報告書（{YJ[y]}）表紙')))
    ev.sort(key=lambda e: e['ym'])
    for i, e in enumerate(ev, 1):
        e['no'] = i
    return ev


def nenpyo1(D, ev):
    """年表（第2期と同じ関数で描く）。横軸は最初の報告書の年度から、出来事のある最後の年度まで"""
    YS, pl = D['years'], D['plan']
    y0 = B1.yseireki(YS[0])
    ny = max(fiscal(e['ym']) for e in ev) - y0 + 1
    nendo = [(B1.yjname(B1.ykey(y0 + i))[:-2], (y0 + i, 4)) for i in range(ny)]
    k1, k2 = y0 + pl['nen'], y0 + pl['nen'] + pl['encho_nen']
    ext_y = [B1.ykey(y) for y in range(k1, k2)]
    zu = P.np_zu(ev, (y0, 4), ny * 12, nendo, [((y0, 4), (k1, 4), 'np-band'), ((k1, 4), (k2, 4), 'np-band np-ext')],
                 f'{nendo[0][0]}年度から{nendo[-1][0]}年度までの、総合戦略の策定・延長と、報告書の時期。出来事は下の表',
                 f'<span class="np-k1"></span>はじめの計画期間<q>{pl["q"]["kikan"].split("：")[-1]}</q>　<span class="np-k2"></span>延長した'
                 + '・'.join(D['yj'][y] for y in ext_y) + '　丸と四角の数字は下の表の番号')
    return zu + '\n' + P.nenpyo_table(ev), f'{nendo[0][0]}〜{nendo[-1][0][2:] if nendo[0][0][:2] == nendo[-1][0][:2] else nendo[-1][0]}年度'


TENKI1 = '2026年12月13日'      # 第1期のデータを転記した日（inputs-dai1ki.lock.json の版を上げたら直す）


def render1(D, meta):
    YS, YJ, base = D['years'], D['yj'], D['base']
    y0 = YS[0]
    BJ, FJ = YJ[base], YJ[y0]                    # 令和2年度、平成27年度
    RNG = yrange(YJ, y0, base)                   # 平成27〜令和2年度
    N = len(D['torikumi'])                       # 施策の数
    NK = len(D['kihon'])
    NR = len(YS)                                 # 報告書の冊数
    TITLE1 = title1(D)
    if P.KISW_LABEL[1] != f'第1期（{RNG}）':
        raise B.BuildError(f'tools/build.py の KISW_LABEL[1]（{P.KISW_LABEL[1]}）が、第1期のデータの年度（{RNG}）と違う')
    MIY = sorted({m['y'] for m in D['minaoshi']}, key=YS.index)
    if len(MIY) != 1:
        raise B.BuildError(f'KPI の見直しの表のある報告書が1冊でない：{MIY}')
    MIJ = YJ[MIY[0]]
    ev = events1(D)
    np_html, NP_RNG = nenpyo1(D, ev)
    pl = D['plan']
    hoho = D['hoho_p']
    skd = sorted(meta['skdiff'], key=lambda x: B.keyf(x[0]))

    t = P.TEMPLATE
    zs = P.ZU_SECTION.strip()
    # ---- 図の節（年度のボタン、図の説明）
    yb = ''.join(f'<button type="button" data-y="{y}" aria-pressed="{"true" if y == base else "false"}">{YJ[y]}</button>' for y in YS)
    zs = re.sub(r'(<div class="seg" role="group" aria-label="年度" id="zyears">).*?(</div>)', lambda m: m.group(1) + yb + m.group(2), zs, count=1)
    zs = R(zs, '<li>令和7年度の報告書には、令和3〜6年度の「KPIの達成度」（％）が載っていないため、横は量的検証の点（①。KPIの達成度を報告書の決まりで点にしたもの）にしています。</li>',
           f'<li>{BJ}の報告書の一覧表には「KPIの達成度」（％）が載っていないため、横は量的検証の点（①。KPIの達成度を報告書の決まりで点にしたもの）にしています。'
           f'KPI が複数の施策は平均点で、小数の点があります（報告書（{BJ}）PDF の{D["heikin_p"]}ページ）。</li>')
    # 小数の点があるため、区切りの線を境目の点より右に引いた区分（data の ryo_hani の3つめが、境目の上の点より大きいもの）
    kugiri = []
    for i, (a, lo, hi) in enumerate(B1.RYO_HANI):
        mx = D['ryo_hani'][i][2]
        if mx > hi:
            up = B1.RYO_HANI[i - 1]
            kugiri.append(f'小数の点の{mx}点は報告書の一覧表で量{a}なので、量{a}と量{up[0]}の区切りの線は{mx}点と{up[1]}点の間に引いています')
    zs = R(zs, '<li>区切りの線は、報告書（令和7年度）の「２．検証方法」の区分の境目です（',
           f'<li>区切りの線は、報告書（{BJ}）の「２．検証方法」の区分の境目です。' + ''.join(k + '。' for k in kugiri) + '（')
    for k, v in (('{{SHELL}}', P.portal('shell.css')), ('{{ZU_SECTION}}', zs), ('{{ZU_CSS}}', P.ZU_CSS.strip()),
                 ('{{ZU_JS}}', P.ZU_JS.strip()), ('{{NEN_CSS}}', P.NEN_CSS.strip() + CSS1), ('{{NEN_JS}}', P.NEN_JS.strip()), ('{{M_JS}}', P.M_JS.strip())):
        t = R(t, k, v)

    # ---- 頭
    t = R(t, '<meta name="description" content="日野町くらし安心ひとづくり総合戦略（第2期）の取り組み40について、令和3〜7年度の施策検証結果報告書の点・検証結果・成果指標・内部検証の文を、令和7年度の報告書に立って並べる（非公式）。">',
          f'<meta name="description" content="日野町くらし安心ひとづくり総合戦略（第1期）の施策{N}について、{RNG}の施策検証結果報告書の点・検証結果・成果指標・内部検証の文を、{BJ}の報告書に立って並べる（非公式）。">')
    t = R(t, '<p class="portal-lead">総合戦略（第2期）の取り組み40の、令和3〜7年度の施策検証の結果です。</p>',
          f'<p class="portal-lead">総合戦略（第1期）の施策{N}の、{RNG}の施策検証の結果です。</p>')
    t = R(t, '<p class="portal-asof">資料の時点：施策検証結果報告書（令和7年度）、{{R7HAKKO}}。', f'<p class="portal-asof">資料の時点：施策検証結果報告書（{BJ}）、{{{{R7HAKKO}}}}。')
    t = R(t, '<script src="data.js"></script>', '<script src="data-dai1ki.js"></script>')
    t = R(t, '<p class="ichi-mini">総合戦略は、総合計画の取り組みのなかから人口減少、超高齢社会対策に特化した施策を取り出した計画で、毎年、外部委員が検証しています。値は令和7年度の報告書のものです。',
          f'<p class="ichi-mini">総合戦略（第1期）は、まち・ひと・しごと創生法に規定される計画で、毎年度、外部有識者等の参画のもとに施策の取り組み状況を検証しています。値は{BJ}の報告書のものです。')
    t = R(t, '区分の説明は、<a href="{{R7URL}}#page=8" target="_blank" rel="noopener">報告書（令和7年度）8ページ{{NTP}}</a>。',
          f'区分の説明は、<a href="{{{{R7URL}}}}#page={hoho[0]}" target="_blank" rel="noopener">報告書（{BJ}）PDF の{hoho[0]}〜{hoho[1]}ページ{{{{NTP}}}}</a>。')
    t = R(t, '並びは、町のホームページ「窓口案内・各課連絡先」の順です。</p>',
          '並びは、町のホームページ「窓口案内・各課連絡先」の順です。いまは無い「介護支援課」は「子ども支援課」のあと、「関係課」はいちばん後ろに置いています。</p>')
    t = R(t, '<h2 id="h-nenpyo">年表（令和3〜8年度）</h2>\n<p class="sub">総合戦略の策定・改訂と、施策検証結果報告書の発行を、時期の順に並べています。報告書の時期は、表紙の年月です。</p>\n{{NENPYO}}\n{{NENPYO_TBL}}',
          f'<h2 id="h-nenpyo">年表（{NP_RNG}）</h2>\n<p class="sub">総合戦略の策定・改定と、施策検証結果報告書の時期を、時期の順に並べています。報告書の時期は、表紙の年月です。</p>\n{{{{NENPYO}}}}')
    # 注の一覧
    t = R(t, '<p>令和7年度の報告書の値について、ほかの報告書や総合戦略に別の値が書かれている所です。取り組みと成果指標の順に並べています。総合戦略の改訂で改めた目標と、報告書に理由が書かれているもののほかは、値が改められた理由は報告書に書かれていません。</p>',
          f'<p>{BJ}の報告書の値について、ほかの報告書に別の値が書かれている所と、{BJ}の報告書の施策検証シートと一覧表で検証結果の字が別の所です。取り組みと成果指標の順に並べています。{MIJ}の報告書の<q>（KPIの見直し内容）</q>に載っているもののほかは、値が改められた理由は報告書に書かれていません。</p>')
    t = R(t, '<dt>成果指標のつなぎ方</dt><dd>総合戦略の3つの版と報告書5冊の成果指標を、名前の対応の表でつないでいます。名前の字が少し別の成果指標もつないでいます。取り組み4-6 の令和3年3月策定の版の成果指標は、名前と基準値が次の版の成果指標と同じでないため、つないでいません。対応の表は確認の途中です。</dd>',
          f'<dt>成果指標のつなぎ方</dt><dd>報告書{NR}冊の成果指標を、施策ごとに名前でつないでいます。{NR}冊とも、名前は同じです。</dd>')
    t = R(t, '<dt>報告書の字</dt><dd>報告書の一覧表では、取り組みを<q>施策</q>と書いています。施策検証シートの<q>KPI</q>は、このページでは成果指標と書いています。</dd>',
          '<dt>報告書の字</dt><dd>施策検証シートの<q>KPI</q>は、このページでは成果指標と書いています。</dd>')
    # フッター
    t = R(t, '<p>町が公開している施策検証結果報告書5冊を、表の形に書き写して原典の文字と照合した値から作っています。成果指標は、総合戦略の3つの版と報告書の指標の対応の表でつないでいます（この表は確認の途中です）。</p>',
          f'<p>町が公開している施策検証結果報告書{NR}冊（{RNG}）を、表の形に書き写した値から作っています。</p>')
    t = R(t, '<dt>資料の時点</dt><dd><p>施策検証結果報告書は、令和3年度（令和4年11月）から令和7年度（{{R7HAKKO}}）までの5冊です。総合戦略は、令和6年3月改訂版と、その前の2つの版です。</p>',
          f'<dt>資料の時点</dt><dd><p>施策検証結果報告書は、{FJ}（{D["docs"][y0]["hakko"]}）から{BJ}（{{{{R7HAKKO}}}}）までの{NR}冊です。総合戦略は、{D["plan_docs"]["kaitei"]["label"].split("（")[-1].rstrip("）")}です。</p>')
    t = R(t, '<p>報告書の数値と文は、生成AIが2回読んで書き写し、報告書の文字と機械で照合したものです。人が原典と見比べたのは、一部の行です。</p>',
          '<p>報告書の数値と文は、報告書のページの画像を生成AIが2回別々に読んで書き写し、2回の読みが同じ字と、3回めの読みで画像から決めた字を使っています。'
          + '報告書の PDF から文字を取り出せる冊は、その文字とも照らしています。読みが分かれた所と、選んだ行は、人が原典と見比べました。</p>')
    t = R(t, '書き写した表は <a href="https://github.com/kken78/hino-town-docs" target="_blank" rel="noopener">hino-town-docs{{NT}}</a>、総合戦略のデータは <a href="https://github.com/kken78/shiga-hino-plans" target="_blank" rel="noopener">shiga-hino-plans{{NT}}</a> にあります（どちらも GitHub）。',
          '書き写した表は <a href="https://github.com/kken78/hino-town-docs" target="_blank" rel="noopener">hino-town-docs{{NT}}</a>、総合戦略の原典の記録は <a href="https://github.com/kken78/shiga-hino-plans" target="_blank" rel="noopener">shiga-hino-plans{{NT}}</a> にあります（どちらも GitHub）。')

    # ---- JS（本体）：年度は D.years・D.base・D.yj から取り、直に書かない
    t = R(t, 'var YJ={r3:"令和3年度",r4:"令和4年度",r5:"令和5年度",r6:"令和6年度",r7:"令和7年度"};', 'var YJ=D.yj;')
    t = RS(t, 'function yrs(ys){', 'return out.join("、");}\n', '')
    t = R(t, 'var BANJ={r3:"令和3年3月策定の版",r4:"令和4年12月改訂版",r6:"令和6年3月改訂版"};', 'var BANJ={};' + JS1)
    t = R(t, '(d.reason||[]).slice(0,1).forEach(function(r){a.push(YJ[r.doc]+"の報告書（"+r.page+"ページ）に「"+r.ji+"」と書かれています。");});\n  return a.join("");}',
          '(d.reason||[]).slice(0,1).forEach(function(r){a.push(YJ[r.doc]+"の報告書（"+r.page+"ページ）に「"+r.ji+"」と書かれています。");});\n  if(d.extra)a.push(d.extra);\n  return a.join("");}')
    t = R(t, 'function ichTip(n){return n.hist.map(', 'function ichTip(n){return (n.hist||[]).map(')
    t = R(t, '検証結果 "+p[8]+" と書かれています。";}).join("");}',
          '検証結果 "+p[8]+" と書かれています。";}).join("")+(n.sheet?"この報告書の施策検証シート（"+n.sheet[1]+"ページ）の⑥検証結果は "+n.sheet[0]+" と書かれています。":"");}')
    t = R(t, 't.chg=YS.some(function(y){return t.pos[y].kekka!==t.pos.r3.kekka;});', 't.chg=YS.some(function(y){return t.pos[y].kekka!==t.pos[YS[0]].kekka;});')
    # 担当部署の欄：同じ名前は1回にまとめる（DESIGN.md ADR-19）。詳しい欄（dd）とスマホの取り組みの画面には、まとめたことを添える
    t = R(t, 'h+=\'<dt>担当部署</dt><dd class="genten">\'+t.tantou.map(esc).join("、")+',
          'h+=\'<dt>担当部署</dt><dd class="genten">\'+tanJ(t.tantou)+(tanDup(t)?\'<span class="sub">\'+TANDUP+\'</span>\':\'\')+')
    t = R(t, 'histHtml(t.tantou_h,function(a){return a.join("、");})', 'histHtml(t.tantou_h,function(a){return tanU(a).join("、");})')
    t = R(t, '<p class="m-dept">\'+t.tantou.map(esc).join("、")+\'</p>\'', '<p class="m-dept">\'+tanJ(t.tantou)+\'</p>\'+(tanDup(t)?\'<p class="sub">\'+TANDUP+\'</p>\':\'\')')
    t = R(t, 't.tantou.map(esc).join("、")', 'tanJ(t.tantou)', 3)
    t = R(t, 'ny:"r7",bL:"r6",bR:"r7"', 'ny:D.base,bL:YS[YS.length-2],bR:D.base')
    t = R(t, 'function ktext(s){return s.replace(/\\s/g,"");}', 'function ktext(s){return s==null?"":s.replace(/\\s/g,"");}')
    t = R(t, '.pos.r7.', '.pos[D.base].', 4)
    # 小さな折れ線（スマホの区分ごとの一覧）
    t = R(t, 'return mode==="pc"?37+74*i:30+(w-60)*i/4;', 'return mode==="pc"?37+74*i:30+(w-60)*i/(YS.length-1);')
    t = R(t, 'x2="\'+(xs[4]+14)+\'"', 'x2="\'+(xs[YS.length-1]+14)+\'"')
    t = R(t, '[[0,"start",2],[2,"middle",xs[2]],[4,"end",w-2]]', '[[0,"start",2],[YS.length-1,"end",w-2]]')
    t = R(t, '<td colspan="6"><div class="panel"', f'<td colspan="{NR + 1}"><div class="panel"')
    t = R(t, '"40件中 "', 'T.length+"件中 "')
    t = RS(t, 'function link(y,t){', 'ページ\'+NEWTAB+\'</a>\';}\n',
           'function link(y,t){var s=t.src[y],p=s[1];return \'<a href="\'+esc(s[0])+\'#page=\'+p[0]+\'" target="_blank" rel="noopener">\'+YJ[y]+\'の報告書 PDF の\'+p[0]+(p.length>1?\'〜\'+p[p.length-1]:\'\')+\'ページ\'+NEWTAB+\'</a>\';}\n')
    t = R(t, 'if(s.present[0]!=="r3")a.push(', 'if(s.present[0]!==YS[0])a.push(')
    t = R(t, '  if(!s.bans.length)a.push("総合戦略のどの版にも無く、報告書にだけある成果指標です。");\n  else if(s.bans.length<3)a.push("総合戦略では、"+banList(s.bans)+"に載っています。");\n', '')
    t = R(t, "(s.goal.src===\"令和7年度の行の目標\"?'（令和7年度の行の目標）':'（<q>目標値【R7】</q>）')", "'（'+esc(s.goal.src)+'）'")
    t = R(t, "'</q>）</span></dt><dd>'+esc(s.kijun.ji)+(s.kijun.d?dm(noteTip(s.kijun.d)):\"\")",
          "'</q>）</span></dt><dd>'+esc(s.kijun.ji)+(s.kijun.tani?'<span class=\"sub\">単位：'+esc(s.kijun.tani)+'</span>':'')+(s.kijun.d?dm(noteTip(s.kijun.d)):\"\")")
    t = R(t, '  h+=banVals(s);\n', '  h+=banVals(s)+miHtml(s);\n')
    t = R(t, "if(any)h+='<p class=\"sub\">「注」は、ほかの報告書や総合戦略に、別の値が書かれている所です。押すか重ねると、どの資料にいくつと書かれているかが出ます。</p>';",
          "if(any)h+='<p class=\"sub\">「注」は、ほかの報告書に別の値が書かれている所と、達成率の欄に数でない字が書かれている所です。押すか重ねると、どの報告書にどう書かれているかが出ます。</p>';\n    h+='<p class=\"sub\">達成率は報告書の字です。報告書には、達成率の求め方の説明はありません。</p>';")
    t = R(t, "'>'+esc(it[0])+(it[1]?'<span class=\"same\">", "'>'+bunItem(it[0])+(it[1]?'<span class=\"same\">")
    t = R(t, "'<ul>'+items.map(function(x){return '<li>'+esc(x)+'</li>';}).join(\"\")+'</ul>'", "'<ul>'+items.map(function(x){return '<li>'+bunItem(x)+'</li>';}).join(\"\")+'</ul>'")
    t = R(t, "h+='<dt>取り組みの方向</dt><dd>'+esc(t.houkou)+(t.houkou_h.length?'<span class=\"sub\">（令和7年度の報告書の字）</span>'+histHtml(t.houkou_h):'')+'</dd>';",
          "h+='<dt>施策内容</dt><dd>'+naiyoHtml(t)+'</dd>';")
    # 成果指標の折れ線：年度を D.years の順の位置に置く
    t = R(t, 'pts:s.rows.map(function(r){return {x:+r.y.slice(1),', 'pts:s.rows.map(function(r){return {x:YS.indexOf(r.y),')
    t = R(t, 'var X=function(x){return L+(x-3)*(W-L-R)/4;}', 'var X=function(x){return L+x*(W-L-R)/(YS.length-1);}')
    t = R(t, "s.rows.forEach(function(r){var x=X(+r.y.slice(1));", "s.rows.forEach(function(r){var x=X(YS.indexOf(r.y));")
    t = R(t, 'var gap=(W-L-R)/4,xl=gap>=76?[3,4,5,6,7]:gap>=48?[3,5,7]:[3,7];', 'var gap=(W-L-R)/(YS.length-1),xl=gap>=84?YS.map(function(_,i){return i;}):[0,YS.length-1];')
    t = R(t, 'var a=x===3&&gap<76?"start":x===7&&gap<76?"end":"middle",xx=', 'var a=x===0&&gap<84?"start":x===YS.length-1&&gap<84?"end":"middle",xx=')
    t = R(t, "'\" text-anchor=\"'+a+'\">令和'+x+'年度</text>'", "'\" text-anchor=\"'+a+'\">'+YJ[YS[x]]+'</text>'")
    t = R(t, 'c._hv={s:s,xs:s.rows.map(function(r){return [r.y,X(+r.y.slice(1))];}),W:W};', 'c._hv={s:s,xs:s.rows.map(function(r){return [r.y,X(YS.indexOf(r.y))];}),W:W};')
    # 位置づけと年表のタブの、改訂の節を、KPI の見直しの節に替える
    t = RS(t, '  var EVNO={r4:3,r6:5};', '  document.getElementById("kaitei").innerHTML=k;', MINAOSHI_JS)
    # ---- 図
    t = R(t, 'var F={year:"r7",', 'var F={year:D.base,')
    t = R(t, 'if(RM.matches&&!sel){setYear("r7",false);return;}', 'if(RM.matches&&!sel){setYear(D.base,false);return;}')
    t = R(t, 'setYear("r3",false);if(sel){draw();panel();}played("r3");', 'setYear(YS[0],false);if(sel){draw();panel();}played(YS[0]);')
    t = R(t, '  if(y==="r7")row("<q>KPIの達成度</q>（施策検証シートの字）",t.tasseido7);\n', '')
    # ---- 年度ごとの検証
    t = RS(t, ' {k:"tasseido",l:', "'<p class=\"sub\">空欄</p>');}},\n", '')
    t = R(t, "'<p class=\"nen-kek\">'+esc(n.kekka)+'<span class=\"nen-rq\">", "'<p class=\"nen-kek\">'+esc(n.kekka)+(n.chu?dm(n.chu):'')+'<span class=\"nen-rq\">")
    t = R(t, '<td colspan="5" class="sub">成果指標はありません。</td>', f'<td colspan="{NR}" class="sub">成果指標はありません。</td>')
    t = R(t, """[["目標",r.mokuhyo],["実績",r.jisseki],["達成率",r.tasseiritsu]].map(function(x){return '<div><dt>'+x[0]+'</dt><dd'+(x[1]===""?' class="emp"':'')+'>'+esc(blank(x[1]))+'</dd></div>';})""",
          """[["目標",r.mokuhyo],["実績",r.jisseki],["達成率",r.tasseiritsu]].map(function(x){return '<div><dt>'+x[0]+'</dt><dd'+(x[1]===""?' class="emp"':'')+'>'+esc(blank(x[1]))+(x[0]==="達成率"?jiNote(x[1],y):"")+'</dd></div>';})""")
    t = R(t, '<th colspan="6" scope="colgroup">成果指標（その年度の報告書の、その年度の行）</th>', f'<th colspan="{NR + 1}" scope="colgroup">成果指標（その年度の報告書の、その年度の行）</th>')
    t = R(t, "  R+='<h6 class=\"nb-d\"><q>'+((y===\"r3\"||y===\"r4\")?'実施していること':'実施したことの成果や効果')+'</q></h6>'+nenList(t,y,\"seika\");",
          "  if(t.bun[y].n4)R+='<h6 class=\"nb-d\">④の欄の、見出しの前の項目</h6>'+nenList(t,y,\"n4\");\n  R+='<h6 class=\"nb-d\"><q>実施していること</q></h6>'+nenList(t,y,\"seika\");")
    t = R(t, "'<p class=\"nb-s\">外部検証のコメント</p>'+nenList(t,y,\"comment\")+'</details>';",
          "'<p class=\"nb-s\">外部検証のコメント</p>'+nenList(t,y,\"comment\")+'</details>'+extraBun(t,y);")
    t = R(t, "<summary>このほかの欄（<q>基本目標、基本的方向を踏まえて</q>、<q>今後の課題</q>、外部検証のコメント）</summary><p class=\"nb-s\">基本目標、基本的方向を踏まえて</p>",
          "<summary>このほかの欄（<q>基本目標、基本的方向を踏まえて</q>、<q>今後の課題</q>、外部検証のコメント）</summary>'+(t.bun[y].n5?'<p class=\"nb-s\">⑤の欄の、見出しの前の項目</p>'+nenList(t,y,\"n5\"):'')+'<p class=\"nb-s\">基本目標、基本的方向を踏まえて</p>")
    t = R(t, "<p class=\"sub\">令和2年度の報告書（第1期の総合戦略）は、このページでは扱っていません。</p>", f"<p class=\"sub\">{FJ}は計画の最初の年度で、前の年度の報告書はありません。</p>")
    # ---- スマホ
    t = R(t, 'var M={m:"home",y:"r7",', 'var M={m:"home",y:D.base,')
    t = R(t, 'y=YS.indexOf(o.y)>=0?o.y:"r7";', 'y=YS.indexOf(o.y)>=0?o.y:D.base;')
    t = R(t, 'return {m:"t",id:tm[1],y:"r7"};', 'return {m:"t",id:tm[1],y:D.base};')
    t = R(t, 'if(h==="#ichi")return {m:"ichi",y:"r7"};', 'if(h==="#ichi")return {m:"ichi",y:D.base};')
    t = R(t, "<p class=\"m-lead\">総合戦略は、総合計画の取り組みのなかから人口減少、超高齢社会対策に特化した施策を取り出した計画で、取り組み40を毎年検証しています。</p>",
          f"<p class=\"m-lead\">総合戦略（第1期）は、まち・ひと・しごと創生法に規定される計画で、施策{N}を毎年度検証しています。</p>")
    t = R(t, "<p>令和7年度の報告書の値について、ほかの報告書や総合戦略に別の値が書かれている所です。総合戦略の改訂で改めた目標と、報告書に理由が書かれているもののほかは、値が改められた理由は報告書に書かれていません。</p>",
          f"<p>{BJ}の報告書の値について、ほかの報告書に別の値が書かれている所と、{BJ}の報告書の施策検証シートと一覧表で検証結果の字が別の所です。{MIJ}の報告書の<q>（KPIの見直し内容）</q>に載っているもののほかは、値が改められた理由は報告書に書かれていません。</p>")
    t = R(t, "  DANS.push([\"seika\",(y===\"r3\"||y===\"r4\")?\"実施していること\":\"実施したことの成果や効果\",function(){return nenList(t,y,\"seika\");}]);",
          "  DANS.push([\"seika\",\"実施していること\",function(){return (t.bun[y].n4?'<h4 class=\"m-h4\">④の欄の、見出しの前の項目</h4>'+nenList(t,y,\"n4\"):'')+nenList(t,y,\"seika\");}]);")
    t = R(t, "'<h4 class=\"m-h4\">基本目標、基本的方向を踏まえて</h4>'+nenList(t,y,\"fumaete\")",
          "(t.bun[y].n5?'<h4 class=\"m-h4\">⑤の欄の、見出しの前の項目</h4>'+nenList(t,y,\"n5\"):'')+'<h4 class=\"m-h4\">基本目標、基本的方向を踏まえて</h4>'+nenList(t,y,\"fumaete\")")
    t = R(t, "  (t.notes[y]||[]).forEach(function(x){h+='<p class=\"sub\">'+esc(x)+'</p>';});\n  DANS.forEach(",
          "  DANS.push([\"icom\",\"一覧表の検証委員からのコメント\",function(){return icomBody(t,y);}]);\n"
          "  if(saiOf(t,y).length)DANS.push([\"sai\",\"シートの下の枠\",function(){return saiHtml(t,y);}]);\n"
          "  (t.notes[y]||[]).forEach(function(x){h+='<p class=\"sub\">'+esc(x)+'</p>';});\n  DANS.forEach(")
    t = R(t, "+(s.goal.d?dm(noteTip(s.goal.d)):'')+'</dd></dl>';\n      h+='<div class=\"chart m-chart\"",
          "+(s.goal.d?dm(noteTip(s.goal.d)):'')+'</dd></dl>'+miHtml(s);\n      h+='<div class=\"chart m-chart\"")
    t = R(t, "h+='<h3 class=\"m-h3\">年表（令和3〜8年度）</h3><ol class=\"m-nen\">';", f"h+='<h3 class=\"m-h3\">年表（{NP_RNG}）</h3><ol class=\"m-nen\">';")

    t = R(t, '目標値（令和7年度）', '目標値', 2)
    t = R(t, "    if(r===\"seika\"&&([\"r3\",\"r4\"].indexOf(L)>=0||[\"r3\",\"r4\"].indexOf(R)>=0))h+='<p class=\"sub\">令和3年度と令和4年度の報告書では、この欄の見出しは<q>実施していること</q>です。</p>';\n", '')
    t = R(t, 'の目標と実績（令和3年度〜令和7年度、', f'の目標と実績（{FJ}〜{BJ}、')
    # ---- 年度の字（まとめて。第2期の型の字を、第1期の年度の字に）
    for a, b in (('令和3〜7年度', RNG), ('令和3年度から令和7年度まで', f'{FJ}から{BJ}まで'),
                 ('令和7年度の報告書', f'{BJ}の報告書'), ('報告書（令和7年度）', f'報告書（{BJ}）'),
                 ('令和3年度と令和7年度の組み合わせ', f'{FJ}と{BJ}の組み合わせ'), ('令和7年度 ', f'{BJ} '), ('令和3年度 ', f'{FJ} '),
                 ('令和7年度の量的検証', f'{BJ}の量的検証'), ('令和7年度の質的検証', f'{BJ}の質的検証'), ('40の取り組み', f'{N}の取り組み')):
        t = t.replace(a, b)

    # ---- 位置づけ（字は、総合戦略の本編と基準の報告書の原典の文字にあることを tools/build_data1.py が確かめたもの）
    bu = D['docs'][base]['files'][0]['url']
    kd = D['plan_docs']['kaitei']
    hp = f"{kd['url']}#page={pl['page']}"
    kr = pl['kikan_rep']
    kr_txt = '、'.join(f'{YJ[y]}の報告書では<q>{v["ji"]}</q>' for y, v in kr.items())
    kr_src = '、'.join(ext(D['docs'][y]['files'][0]['url'] + f'#page={v["page"]}', f'報告書（{YJ[y]}）PDF の{v["page"]}ページ') for y, v in kr.items())
    ext_j = '・'.join(YJ[B1.ykey(B1.yseireki(y0) + pl['nen'] + i)] for i in range(pl['encho_nen']))
    hj = D['hajime']
    hjl = ext(bu + f"#page={hj['page']}", f"報告書（{BJ}）PDF の{hj['page']}ページ")
    ichi = (
        '<section class="sec" id="ichi" aria-labelledby="h-ichi">\n<h2 id="h-ichi">このページの位置づけ</h2>\n<div class="ichi">\n<dl class="kv ichi-kv">\n'
        f'<dt>総合戦略（第1期）</dt><dd>報告書（{BJ}）の「はじめに」には、<q>{hj["konkyo"]}</q>と書かれています。'
        f'基本目標{NK}と施策{N}からなります（報告書の施策検証シート）。<span class="sub">{hjl}</span></dd>\n'
        f'<dt>計画期間と延長</dt><dd>総合戦略（令和2年3月改定版）には、はじめの計画期間は<q>{pl["q"]["kikan"]}</q>で、<q>{pl["q"]["encho"]}</q>と書かれています。'
        f'延長した年度は{ext_j}です。報告書の「はじめに」の計画の期間の字は、{kr_txt}です。'
        f'<span class="sub">{ext(hp, "総合戦略（令和2年3月改定版）" + str(pl["page"]) + "ページ")}、{kr_src}</span></dd>\n'
        f'<dt>検証</dt><dd>報告書（{BJ}）の「はじめに」には、<q>{hj["kensho"]}</q>と書かれています。'
        f'報告書（{BJ}）の表紙の作成者は、<q>{hj["sakusei"]}</q>です。<span class="sub">{hjl}、{ext(bu + "#page=1", "同 表紙")}</span></dd>\n'
        '<dt>第2期との関係</dt><dd>令和3年度からは、日野町くらし安心ひとづくり総合戦略（第2期）です。第2期の検証は、このページの頭の切り替えで見られます。'
        'このページは、第1期の報告書の字に合わせて「施策」と書いています（第2期のページは「取り組み」）。</dd>\n'
        f'</dl>\n<p class="ichi-links">関連するページ：<a href="index.html">{P.TITLE}</a></p>\n</div>\n</section>\n')
    t = RS(t, '<section class="sec" id="ichi" aria-labelledby="h-ichi">', '</div>\n</section>\n', ichi)
    # ---- 語：第1期の報告書の字に合わせて「施策」と書く（依頼者の決定 2026-12-13）。欄の名前（取り組み状況、今後の取り組み）と、原典の字の引用 <q> は報告書の字のまま
    t = R(t, '（報告書の一覧表では、取り組みを<q>施策</q>と書いています）', '')
    qs = []

    def keep(m):
        qs.append(m.group(0))
        return f'\x00{len(qs) - 1}\x00'
    t = re.sub(r'<q>[^<]*?</q>', keep, t)
    t = re.sub(r'(?<!今後の)(?<!「)取り組み(?!状況)', '施策', t)
    t = re.sub(r'\x00(\d+)\x00', lambda m: qs[int(m.group(1))], t)
    # ---- 埋め込み
    li = []
    for y in reversed(YS):
        d = D['docs'][y]
        li.append(f'<li>日野町くらし安心ひとづくり総合戦略 施策検証結果報告書（{YJ[y]}）（{d["hakko"]}）：'
                  + '、'.join(f'{ext(f["url"], f["label"])}（PDF：{f["mb"]}MB）' for f in d['files']) + '</li>')
    li.append(f'<li>{ext(kd["url"], kd["label"])}（PDF：{kd["mb"]}{kd["unit"]}）</li>')
    t = t.replace('{{HEADER}}', P.portal('header.html').replace('<a href="https://kken78.github.io/hino-portal/#g-plan">',
                                                                '<a href="https://kken78.github.io/hino-portal/#g-plan" aria-current="page">'))
    sib = P.portal('siblings-plan.html')
    cur = '<a href="' + P.PAGE_URL + '">総合戦略の検証</a>'
    t = R(t, '{{SIBLINGS}}', sib.replace(cur, '<span aria-current="page">総合戦略の検証</span>'))
    t = R(t, '{{SRCLI}}', '\n'.join(li))
    t = R(t, '{{NENPYO}}', np_html)
    ich = meta['ich_diff']
    ich_txt = '、'.join(f'{k} の{YJ[y]}' for (k, y) in sorted(ich, key=lambda x: (B.keyf(x[0]), YS.index(x[1]))))
    foot_data = P.FOOT_DATA_LINK.replace('blob/main/data.js', 'blob/main/data-dai1ki.js').replace('data.js（このページで使うデータ）', 'data-dai1ki.js（このページで使うデータ）') \
        .replace('inputs.lock.json', 'inputs-dai1ki.lock.json')
    t = t.replace('{{FOOT_SOURCE}}', P.FOOT_SOURCE).replace('{{FOOT_LICENSE}}', P.FOOT_LICENSE.replace('data.js と kensho.json', 'data-dai1ki.js'))
    t = t.replace('{{FOOT_DATA_LINK}}', foot_data)
    head = P.head_meta().replace(f'<link rel="canonical" href="{P.PAGE_URL}">', f'<link rel="canonical" href="{P.PAGE_URL}dai1ki.html">') \
        .replace(f'<meta property="og:url" content="{P.PAGE_URL}">', f'<meta property="og:url" content="{P.PAGE_URL}dai1ki.html">') \
        .replace('総合戦略（第2期）の毎年の施策検証の結果（令和3〜7年度）', f'総合戦略（第1期）の毎年の施策検証の結果（{RNG}）') \
        .replace(P.TITLE, TITLE1).replace('取り組みごとに', '施策ごとに')
    t = t.replace('{{HEADMETA}}', head)
    nsk = sum(1 for _, y in skd if y == base)
    rep = {'KISW': P.kisw(1), 'R7URL': bu, 'PAGEURL': D['page_url'], 'NTP': P.NTP, 'NT': P.NT, 'TITLE': TITLE1,
           'ICHN': str(len(ich)), 'ICHTXT': ich_txt, 'TENKI': TENKI1, 'REPO': P.REPO_URL, 'R7HAKKO': D['docs'][base]['hakko'],
           'COUNTNOTE': '各年度の報告書の施策検証シートの検証結果を数えても、同じ数です。' if not nsk else
                        f'各年度の報告書の施策検証シートの検証結果を数えると、{BJ}の報告書では違う数になります（{nsk}つの施策で、シートと一覧表の検証結果の字が別です）。'}
    for k, v in rep.items():
        t = t.replace('{{' + k + '}}', v)
    left = re.findall(r'\{\{\w+\}\}', t)
    if left:
        raise B.BuildError(f'dai1ki.html に埋め残しがある：{left}')
    # 第2期の年度と字が残っていないこと（JS と CSS の注釈、期の切り替え、第2期を指す字と、引いた原典の字を除いて）
    u = re.sub(r'/\*.*?\*/|<!--.*?-->|<q>[^<]*</q>', '', t, flags=re.S).replace(P.kisw(1), '')
    for ok in ('第2期との関係', '令和3年度からは、日野町くらし安心ひとづくり総合戦略（第2期）です。第2期の検証', P.TITLE,
               f'年表（{NP_RNG}）', '（第2期のページは「取り組み」）'):
        u = u.replace(ok, '')
    u = re.sub(r'aria-label="[^"]*年度から[^"]*年度までの、総合戦略の策定・延長と、報告書の時期。出来事は下の表"', '', u)
    u = re.sub(r'<span class="np-yr"[^>]*>令和\d+<span class="np-br"></span>年度</span>', '', u)
    bad = [m.group(0) for m in re.finditer(r'令和[3-9]年度|令和[3-9]〜|第2期|取り組み40|【R7】', u)]
    if bad:
        raise B.BuildError(f'dai1ki.html に第2期の字が残っている：{sorted(set(bad))}')
    # JS に年度の印を直に書いていないこと（年度は data から取る）
    js = ''.join(re.findall(r'<script>(.*?)</script>', t, flags=re.S))
    js = re.sub(r'/\*.*?\*/', '', js, flags=re.S)
    bad = sorted(set(re.findall(r'["\'](?:h\d{2}|r\d)["\']|\.(?:h\d{2}|r\d)\b', js)))
    if bad:
        raise B.BuildError(f'dai1ki.html の JS に年度の印が直に書かれている：{bad}')
    return t


def build_all(town_docs1, plans1):
    inp = B.Inputs({'hino-town-docs': town_docs1, 'shiga-hino-plans': plans1}, lock=B1.LOCK)
    data, meta = B1.build(inp)
    html = render1(data, meta)
    js = '/* tools/build.py が作る。手で直さない */\nwindow.KENSHO=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    return {'dai1ki.html': html, 'data-dai1ki.js': js}, meta
