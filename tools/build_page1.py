"""第1期（平成27〜令和2年度）のページ dai1ki.html を作る（見本。2026-12-13）。

第2期のページ（tools/build.py の TEMPLATE と部品）を、下の置き換えの表で第1期の字と動きに替えて使う。
置き換えは、元の字がちょうど決めた数だけあるときだけ行い、違えば止める（第2期の画面を直したときに、ここで気づけるように）。
最後に、第2期の年度・字（令和3〜8年度、第2期、r3〜r7 の年度の印）が残っていないことを確かめる。
第2期の画面（index.html）は、この置き換えの影響を受けない。

本実装にするときは、年度の並び・基準の報告書・字を data に持たせて JS を年度に依らない形に直し、この置き換えの表を無くす。
"""
import json
import re

import build as P
import build_data as B
import build_data1 as B1

YS, YJ = B1.YEARS, B1.YJ
TITLE1 = '総合戦略の検証（第1期 平成27〜令和2年度）'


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
/* 第1期（見本）：年度は平成27年度〜令和2年度。並びは D.years の順 */
function yrs(ys){var ix=ys.map(function(y){return YS.indexOf(y);}).sort(function(a,b){return a-b;}),out=[],i=0;
  function era(y){return YJ[y].slice(0,2);}
  function nn(y){return YJ[y].slice(2,-2);}
  while(i<ix.length){var j=i;while(j+1<ix.length&&ix[j+1]===ix[j]+1)j++;
    var a=YS[ix[i]],b=YS[ix[j]];
    out.push(i===j?YJ[a]:era(a)===era(b)?era(a)+nn(a)+"〜"+nn(b)+"年度":YJ[a]+"〜"+YJ[b]);i=j+1;}
  return out.join("、");}
/* 項目の字。読めない字「〓」と、字を確かめている途中の項目に、そのことを添える */
var GETA="（「〓」は、もとの資料の画像で読み取れなかった字です）";
/* 数でない達成率の字（「-」「#DIV/0!」など）：字のまま出し、その報告書にこの字で書かれていることを注にする */
function jiNote(v,y){return v!==""&&v!=null&&num(v)==null?dm(YJ[y]+"の報告書の達成率の欄に、この字（「"+v+"」）で書かれています。"):"";}
function bunItem(x){if(x==null)return '<span class="emp">この項目の字は、確かめている途中のため載せていません</span>';
  return esc(x)+(x.indexOf("〓")>=0?'<span class="same">'+GETA+'</span>':'');}
function naiyoHtml(t){var h=t.naiyo.length?'<ul class="naiyo">'+t.naiyo.map(function(x){return '<li>'+bunItem(x)+'</li>';}).join("")+'</ul>':'<span class="sub">空欄</span>';
  if(t.naiyo_h.length)h+='<span class="sub">（令和2年度の報告書の字）</span>'+histHtml(t.naiyo_h,function(a){return a.join("／");});
  return h;}
/* KPI の見直し（平成28年度の報告書の、シートの右のページの「（KPIの見直し内容）」の表） */
function miLink(m){return '<a href="'+esc(m.url)+'#page='+m.page+'" target="_blank" rel="noopener">平成28年度の報告書 PDF の'+m.page+'ページ'+NEWTAB+'</a>';}
function miHtml(s){var m=s.mi;if(!m)return "";
  if(m.riyu==="見直し無し"&&!m.rows.length)return '<p class="sub">平成28年度の報告書の<q>（KPIの見直し内容）</q>は<q>見直し無し</q>です。</p>';
  var h='<div class="mi"><p class="mi-h">平成28年度の報告書の<q>（KPIの見直し内容）</q></p><dl class="kv"><dt>見直した理由</dt><dd><q>'+esc(m.riyu)+'</q></dd></dl>';
  if(m.rows.length)h+='<table class="t st"><caption class="vh">見直しの前と後の値</caption><thead><tr><th scope="col">年度</th><th scope="col">見直しの前</th><th scope="col">見直しの後</th></tr></thead><tbody>'+
    m.rows.map(function(r){return '<tr><th scope="row">'+esc(r[0])+'</th><td data-label="見直しの前">'+esc(r[1])+'</td><td data-label="見直しの後">'+esc(r[2])+'</td></tr>';}).join("")+'</tbody></table>';
  return h+'<p class="sub">'+miLink(m)+'</p></div>';}
/* 報告書の文に足す段：一覧表の検証委員からのコメント（その年度の報告書）と、平成28年度の報告書のシートの下の枠 */
function icomHtml(t,y){var c=t.icom[y];return c?listHtml(c.map(function(x){return [x,0];}),""):'<p class="sub">項目はありません</p>';}
function saiHtml(t){return t.sai.map(function(s){return '<p class="nb-s">'+esc(s[0])+'</p>'+listHtml(s[1].map(function(x){return [x,0];}),"");}).join("");}
/* 一覧表のコメントが、シートの外部検証のコメントと同じ字（空白を除いて比べる）なら、そのことだけを書く */
function icomSame(t,y){var f=function(a){return (a||[]).map(function(x){return String(x).replace(/\s/g,"");}).join("");};return !!t.icom[y]&&f(t.icom[y])===f(t.bun[y].comment);}
function icomBody(t,y){return icomSame(t,y)?'<p class="sub">この年度の報告書の一覧表のコメントは、シートの外部検証のコメントと同じ字です。</p>':'<p class="sub">この年度の報告書の一覧表で、施策ごとにまとめて書かれているコメントです。シートの外部検証のコメントと、字が同じでない所があります。</p>'+icomHtml(t,y);}
function extraBun(t,y){var h='<h6 class="nb-d">一覧表の<q>検証委員からのコメント</q></h6>'+icomBody(t,y);
  if(y==="h28"&&t.sai.length)h+='<h6 class="nb-d">シートの下の枠（平成28年度の報告書）</h6>'+saiHtml(t);
  return h;}
'''


CSS1 = r'''
ul.naiyo{margin:0;padding-left:1.2em}
.mi{margin:var(--portal-sp1) 0;padding:var(--portal-sp1) var(--portal-sp2);border:1px solid var(--portal-line);border-radius:6px;background:var(--portal-card)}
.mi-h{font-weight:700;margin:0 0 4px}
/* 量的検証の点①に小数（平均点）があるので、①のますを広くし、字を折り返さない */
.pts{grid-template-columns:minmax(3.2em,1.6fr) repeat(4,minmax(0,1fr))}
.pt1{white-space:nowrap}
'''


def era_ym(era, nen, tsuki):
    """（西暦, 月）"""
    return (1988 + nen if era == '平成' else 2018 + nen, tsuki)


# 年表の横軸：平成27年4月から令和4年3月（平成27〜令和3年度）
Y0, NY = 2015, 7
TN = NY * 12


def tpos(y, m):
    return ((y - Y0) * 12 + (m - 4) + 0.5) / TN * 100


def events1(D, meta):
    hk, kd = meta['hakko'], D['plan_docs']['kaitei']
    r2 = D['docs']['r2']['files'][0]['url']
    ev = [dict(ym=(2015, 10), ji='平成27年10月', lane='plan', text='総合戦略を策定',
               src=ext(r2 + '#page=3', '報告書（令和2年度）PDF の3ページ')),
          dict(ym=(2020, 3), ji='令和2年3月', lane='plan', text='総合戦略を改定（令和2年3月改定版）',
               src=ext(kd['url'], '令和2年3月改定版 表紙') + '、' + ext(kd['url'] + '#page=3', '同 3ページ'))]
    unk = []
    for y in YS:
        d = D['docs'][y]
        if y in hk:
            h = hk[y]
            ev.append(dict(ym=era_ym(h['era'], h['nen'], h['tsuki']), ji=h['ji'], lane='rep',
                           text=f'施策検証結果報告書（{YJ[y]}）' + ('。時期は答申の日付' if '答申' in h['what'] else ''),
                           src=ext(d['files'][0]['url'], f'報告書（{YJ[y]}）' + ('PDF の1ページ' if '答申' in h['what'] else '表紙'))))
        else:
            unk.append(dict(ym=None, ji='確かめていません', lane='rep', text=f'施策検証結果報告書（{YJ[y]}）',
                            src=ext(d['files'][0]['url'], f'報告書（{YJ[y]}）表紙')))
    ev.sort(key=lambda e: e['ym'])
    ev += unk
    for i, e in enumerate(ev, 1):
        e['no'] = i
    return ev


def nenpyo1(ev):
    w = 12 / TN * 100
    eras = ['平成27', '平成28', '平成29', '平成30', '令和元', '令和2', '令和3']
    h = ['<div class="nenpyo" role="img" aria-label="平成27年度から令和3年度までの、総合戦略の策定・改定と、報告書の時期。出来事は下の表">',
         '<div class="np-in">', '<div class="np-axis" aria-hidden="true">']
    for i, e in enumerate(eras):
        a = tpos(Y0 + i, 4) - 0.5 / TN * 100
        h.append(f'<span class="np-yr" style="left:{a:.3f}%;width:{w:.3f}%">{e}<span class="np-br"></span>年度</span>')
    h.append('</div>')
    for lane, lab in (('plan', '総合戦略'), ('rep', '報告書')):
        h.append(f'<div class="np-lane np-{lane}" aria-hidden="true"><span class="np-lab">{lab}</span>')
        if lane == 'plan':
            a, b, c = (tpos(y, 4) - 0.5 / TN * 100 for y in (2015, 2020, 2021))
            h.append(f'<span class="np-band" style="left:{a:.3f}%;width:{b - a:.3f}%"></span>')
            h.append(f'<span class="np-band np-ext" style="left:{b:.3f}%;width:{c - b:.3f}%"></span>')
        for e in ev:
            if e['lane'] == lane and e['ym']:
                h.append(f'<span class="np-pt" style="left:{tpos(*e["ym"]):.3f}%">{e["no"]}</span>')
        h.append('</div>')
    h.append('<div class="np-ticks" aria-hidden="true">')
    for i in range(NY):
        h.append(f'<span class="np-tick" style="left:{tpos(Y0 + i, 4) - 0.5 / TN * 100:.3f}%"></span>')
    h.append('</div></div></div>')
    h.append('<p class="np-key sub" aria-hidden="true"><span class="np-k1"></span>はじめの計画期間（平成27年度から5年間）<span class="np-k2"></span>延長した令和2年度　丸と四角の数字は下の表の番号</p>')
    h.append('<table class="t st nptbl" aria-label="年表の出来事"><thead><tr><th scope="col" class="nw">番号</th><th scope="col">時期</th><th scope="col">出来事</th><th scope="col">出典</th></tr></thead><tbody>')
    for e in ev:
        h.append(f'<tr><td class="n" data-label="番号">{e["no"]}</td><th scope="row" class="nw">{e["ji"]}</th>'
                 f'<td data-label="出来事" class="wide">{e["text"]}</td><td data-label="出典" class="wide">{e["src"]}</td></tr>')
    h.append('</tbody></table>')
    return '\n'.join(h)


def render1(D, meta):
    t = P.TEMPLATE
    zs = P.ZU_SECTION.strip()
    # ---- 図の節（年度のボタン、図の説明）
    yb = ''.join(f'<button type="button" data-y="{y}" aria-pressed="{"true" if y == "r2" else "false"}">{YJ[y]}</button>' for y in YS)
    zs = re.sub(r'(<div class="seg" role="group" aria-label="年度" id="zyears">).*?(</div>)', lambda m: m.group(1) + yb + m.group(2), zs, count=1)
    zs = R(zs, '<li>令和7年度の報告書には、令和3〜6年度の「KPIの達成度」（％）が載っていないため、横は量的検証の点（①。KPIの達成度を報告書の決まりで点にしたもの）にしています。</li>',
           '<li>令和2年度の報告書の一覧表には「KPIの達成度」（％）が載っていないため、横は量的検証の点（①。KPIの達成度を報告書の決まりで点にしたもの）にしています。KPI が複数の施策は平均点で、小数の点があります（報告書（令和2年度）3ページ）。</li>')
    zs = R(zs, '<li>区切りの線は、報告書（令和7年度）の「２．検証方法」の区分の境目です（',
           '<li>区切りの線は、報告書（令和2年度）の「２．検証方法」の区分の境目です。小数の点の8.5点は報告書の一覧表で量Aなので、量Aと量Sの区切りの線は8.5点と9点の間に引いています（')
    for k, v in (('{{SHELL}}', P.portal('shell.css')), ('{{ZU_SECTION}}', zs), ('{{ZU_CSS}}', P.ZU_CSS.strip()),
                 ('{{ZU_JS}}', P.ZU_JS.strip()), ('{{NEN_CSS}}', P.NEN_CSS.strip() + CSS1), ('{{NEN_JS}}', P.NEN_JS.strip()), ('{{M_JS}}', P.M_JS.strip())):
        t = R(t, k, v)

    # ---- 頭
    t = R(t, '<meta name="description" content="日野町くらし安心ひとづくり総合戦略（第2期）の取り組み40について、令和3〜7年度の施策検証結果報告書の点・検証結果・成果指標・内部検証の文を、令和7年度の報告書に立って並べる（非公式）。">',
          '<meta name="description" content="日野町くらし安心ひとづくり総合戦略（第1期）の施策50について、平成27〜令和2年度の施策検証結果報告書の点・検証結果・成果指標・内部検証の文を、令和2年度の報告書に立って並べる（非公式）。">')
    t = R(t, '<p class="portal-lead">総合戦略（第2期）の取り組み40の、令和3〜7年度の施策検証の結果です。</p>',
          '<p class="portal-lead">総合戦略（第1期）の施策50の、平成27〜令和2年度の施策検証の結果です。</p>')
    t = R(t, '<p class="portal-asof">資料の時点：施策検証結果報告書（令和7年度）、{{R7HAKKO}}。', '<p class="portal-asof">資料の時点：施策検証結果報告書（令和2年度）、{{R7HAKKO}}。')
    t = R(t, '<script src="data.js"></script>', '<script src="data-dai1ki.js"></script>')
    t = R(t, '<p class="ichi-mini">総合戦略は、総合計画の取り組みのなかから人口減少、超高齢社会対策に特化した施策を取り出した計画で、毎年、外部委員が検証しています。値は令和7年度の報告書のものです。',
          '<p class="ichi-mini">総合戦略（第1期）は、まち・ひと・しごと創生法に規定される計画で、毎年度、外部有識者等の参画のもとに施策の取り組み状況を検証しています。値は令和2年度の報告書のものです。')
    t = R(t, '区分の説明は、<a href="{{R7URL}}#page=8" target="_blank" rel="noopener">報告書（令和7年度）8ページ{{NTP}}</a>。',
          '区分の説明は、<a href="{{R7URL}}#page=5" target="_blank" rel="noopener">報告書（令和2年度）3〜5ページ{{NTP}}</a>。')
    t = R(t, '並びは、町のホームページ「窓口案内・各課連絡先」の順です。</p>',
          '並びは、町のホームページ「窓口案内・各課連絡先」の順です。いまは無い「介護支援課」は「子ども支援課」のあと、「関係課」はいちばん後ろに置いています。</p>')
    t = R(t, '<h2 id="h-nenpyo">年表（令和3〜8年度）</h2>\n<p class="sub">総合戦略の策定・改訂と、施策検証結果報告書の発行を、時期の順に並べています。報告書の時期は、表紙の年月です。</p>\n{{NENPYO}}\n{{NENPYO_TBL}}',
          '<h2 id="h-nenpyo">年表（平成27〜令和3年度）</h2>\n<p class="sub">総合戦略の策定・改定と、施策検証結果報告書の時期を、時期の順に並べています。報告書の時期は、表紙の年月です（平成27年度は答申の日付）。平成28・29年度と令和元年度の報告書は、時期を確かめていないので、表の終わりに置いています。</p>\n{{NENPYO}}')
    # 注の一覧
    t = R(t, '<p>令和7年度の報告書の値について、ほかの報告書や総合戦略に別の値が書かれている所です。取り組みと成果指標の順に並べています。総合戦略の改訂で改めた目標と、報告書に理由が書かれているもののほかは、値が改められた理由は報告書に書かれていません。</p>',
          '<p>令和2年度の報告書の値について、ほかの報告書に別の値が書かれている所と、令和2年度の報告書の施策検証シートと一覧表で検証結果の字が別の所です。取り組みと成果指標の順に並べています。平成28年度の報告書の<q>（KPIの見直し内容）</q>に載っているもののほかは、値が改められた理由は報告書に書かれていません。</p>')
    t = R(t, '<dt>成果指標のつなぎ方</dt><dd>総合戦略の3つの版と報告書5冊の成果指標を、名前の対応の表でつないでいます。名前の字が少し別の成果指標もつないでいます。取り組み4-6 の令和3年3月策定の版の成果指標は、名前と基準値が次の版の成果指標と同じでないため、つないでいません。対応の表は確認の途中です。</dd>',
          '<dt>成果指標のつなぎ方</dt><dd>報告書6冊の成果指標を、施策ごとに名前でつないでいます。6冊とも、名前は同じです。</dd>')
    t = R(t, '<dt>報告書の字</dt><dd>報告書の一覧表では、取り組みを<q>施策</q>と書いています。施策検証シートの<q>KPI</q>は、このページでは成果指標と書いています。</dd>',
          '<dt>報告書の字</dt><dd>報告書では、取り組みを<q>施策</q>と書いています。施策検証シートの<q>KPI</q>は、このページでは成果指標と書いています。</dd>')
    # フッター
    t = R(t, '<p>町が公開している施策検証結果報告書5冊を、表の形に書き写して原典の文字と照合した値から作っています。成果指標は、総合戦略の3つの版と報告書の指標の対応の表でつないでいます（この表は確認の途中です）。</p>',
          '<p>町が公開している施策検証結果報告書6冊（平成27〜令和2年度）を、表の形に書き写した値から作っています。</p>')
    t = R(t, '<dt>資料の時点</dt><dd><p>施策検証結果報告書は、令和3年度（令和4年11月）から令和7年度（{{R7HAKKO}}）までの5冊です。総合戦略は、令和6年3月改訂版と、その前の2つの版です。</p>',
          '<dt>資料の時点</dt><dd><p>施策検証結果報告書は、平成27年度から令和2年度（{{R7HAKKO}}）までの6冊です。総合戦略は、令和2年3月改定版です。</p>')
    t = R(t, '<p>報告書の数値と文は、生成AIが2回読んで書き写し、報告書の文字と機械で照合したものです。人が原典と見比べたのは、一部の行です。</p>',
          '<p>報告書の数値と文は、報告書のページの画像を生成AIが2回別々に読んで書き写し、2回の読みが同じ字と、3回めの読みで画像から決めた字を使っています。平成27年度と令和2年度の報告書は、報告書の文字とも照らしています。人による原典との見比べは、まだ行っていません。</p>')
    t = R(t, '書き写した表は <a href="https://github.com/kken78/hino-town-docs" target="_blank" rel="noopener">hino-town-docs{{NT}}</a>、総合戦略のデータは <a href="https://github.com/kken78/shiga-hino-plans" target="_blank" rel="noopener">shiga-hino-plans{{NT}}</a> にあります（どちらも GitHub）。',
          '書き写した表は <a href="https://github.com/kken78/hino-town-docs" target="_blank" rel="noopener">hino-town-docs{{NT}}</a>、総合戦略の原典の記録は <a href="https://github.com/kken78/shiga-hino-plans" target="_blank" rel="noopener">shiga-hino-plans{{NT}}</a> にあります（どちらも GitHub）。')

    # ---- JS（本体）
    t = R(t, 'var YJ={r3:"令和3年度",r4:"令和4年度",r5:"令和5年度",r6:"令和6年度",r7:"令和7年度"};', 'var YJ=' + json.dumps(YJ, ensure_ascii=False) + ';')
    t = RS(t, 'function yrs(ys){', 'return out.join("、");}\n', '')
    t = R(t, 'var BANJ={r3:"令和3年3月策定の版",r4:"令和4年12月改訂版",r6:"令和6年3月改訂版"};', 'var BANJ={kaitei:"令和2年3月改定版"};' + JS1)
    t = R(t, '(d.reason||[]).slice(0,1).forEach(function(r){a.push(YJ[r.doc]+"の報告書（"+r.page+"ページ）に「"+r.ji+"」と書かれています。");});\n  return a.join("");}',
          '(d.reason||[]).slice(0,1).forEach(function(r){a.push(YJ[r.doc]+"の報告書（"+r.page+"ページ）に「"+r.ji+"」と書かれています。");});\n  if(d.extra)a.push(d.extra);\n  return a.join("");}')
    t = R(t, 'function ichTip(n){return n.hist.map(', 'function ichTip(n){return (n.hist||[]).map(')
    t = R(t, '検証結果 "+p[8]+" と書かれています。";}).join("");}',
          '検証結果 "+p[8]+" と書かれています。";}).join("")+(n.sheet?"この報告書の施策検証シート（"+n.sheet[1]+"ページ）の⑥検証結果は "+n.sheet[0]+" と書かれています。":"");}')
    t = R(t, 't.chg=YS.some(function(y){return t.pos[y].kekka!==t.pos.r3.kekka;});', 't.chg=YS.some(function(y){return t.pos[y].kekka!==t.pos[YS[0]].kekka;});')
    t = R(t, 'ny:"r7",bL:"r6",bR:"r7"', 'ny:"r2",bL:"r1",bR:"r2"')
    t = R(t, 'function ktext(s){return s.replace(/\\s/g,"");}', 'function ktext(s){return s==null?"":s.replace(/\\s/g,"");}')
    t = R(t, '.pos.r7.', '.pos.r2.', 4)
    # 小さな折れ線（スマホの区分ごとの一覧）
    t = R(t, 'return mode==="pc"?37+74*i:30+(w-60)*i/4;', 'return mode==="pc"?37+74*i:30+(w-60)*i/(YS.length-1);')
    t = R(t, 'x2="\'+(xs[4]+14)+\'"', 'x2="\'+(xs[YS.length-1]+14)+\'"')
    t = R(t, '[[0,"start",2],[2,"middle",xs[2]],[4,"end",w-2]]', '[[0,"start",2],[YS.length-1,"end",w-2]]')
    t = R(t, '<td colspan="6"><div class="panel"', '<td colspan="7"><div class="panel"')
    t = R(t, '"40件中 "', '"50件中 "')
    t = RS(t, 'function link(y,t){', 'ページ\'+NEWTAB+\'</a>\';}\n',
           'function link(y,t){var s=t.src[y],p=s[1];return \'<a href="\'+esc(s[0])+\'#page=\'+p[0]+\'" target="_blank" rel="noopener">\'+YJ[y]+\'の報告書 PDF の\'+p[0]+(p.length>1?\'〜\'+p[p.length-1]:\'\')+\'ページ\'+NEWTAB+\'</a>\';}\n')
    t = R(t, 'if(s.present[0]!=="r3")a.push(', 'if(s.present[0]!==YS[0])a.push(')
    t = R(t, '  if(!s.bans.length)a.push("総合戦略のどの版にも無く、報告書にだけある成果指標です。");\n  else if(s.bans.length<3)a.push("総合戦略では、"+banList(s.bans)+"に載っています。");\n', '')
    t = R(t, "(s.goal.src===\"令和7年度の行の目標\"?'（令和7年度の行の目標）':'（<q>目標値【R7】</q>）')", "'（令和2年度の行の目標）'")
    t = R(t, "'</q>）</span></dt><dd>'+esc(s.kijun.ji)+(s.kijun.d?dm(noteTip(s.kijun.d)):\"\")",
          "'</q>）</span></dt><dd>'+esc(s.kijun.ji)+(s.kijun.tani?'<span class=\"sub\">単位：'+esc(s.kijun.tani)+'</span>':'')+(s.kijun.d?dm(noteTip(s.kijun.d)):\"\")")
    t = R(t, '  h+=banVals(s);\n', '  h+=banVals(s)+miHtml(s);\n')
    t = R(t, "if(any)h+='<p class=\"sub\">「注」は、ほかの報告書や総合戦略に、別の値が書かれている所です。押すか重ねると、どの資料にいくつと書かれているかが出ます。</p>';",
          "if(any)h+='<p class=\"sub\">「注」は、ほかの報告書に、別の値が書かれている所です。押すか重ねると、どの報告書にいくつと書かれているかが出ます。</p>';\n    h+='<p class=\"sub\">達成率は報告書の字です。報告書には、達成率の求め方の説明はありません。</p>';")
    t = R(t, "'>'+esc(it[0])+(it[1]?'<span class=\"same\">", "'>'+bunItem(it[0])+(it[1]?'<span class=\"same\">")
    t = R(t, "'<ul>'+items.map(function(x){return '<li>'+esc(x)+'</li>';}).join(\"\")+'</ul>'", "'<ul>'+items.map(function(x){return '<li>'+bunItem(x)+'</li>';}).join(\"\")+'</ul>'")
    t = R(t, "h+='<dt>取り組みの方向</dt><dd>'+esc(t.houkou)+(t.houkou_h.length?'<span class=\"sub\">（令和7年度の報告書の字）</span>'+histHtml(t.houkou_h):'')+'</dd>';",
          "h+='<dt>施策内容</dt><dd>'+naiyoHtml(t)+'</dd>';")
    # 成果指標の折れ線：年度を D.years の順の位置に置く
    t = R(t, 'pts:s.rows.map(function(r){return {x:+r.y.slice(1),', 'pts:s.rows.map(function(r){return {x:YS.indexOf(r.y),')
    t = R(t, 'var X=function(x){return L+(x-3)*(W-L-R)/4;}', 'var X=function(x){return L+x*(W-L-R)/(YS.length-1);}')
    t = R(t, "s.rows.forEach(function(r){var x=X(+r.y.slice(1));", "s.rows.forEach(function(r){var x=X(YS.indexOf(r.y));")
    t = R(t, 'var gap=(W-L-R)/4,xl=gap>=76?[3,4,5,6,7]:gap>=48?[3,5,7]:[3,7];', 'var gap=(W-L-R)/(YS.length-1),xl=gap>=84?[0,1,2,3,4,5]:[0,5];')
    t = R(t, 'var a=x===3&&gap<76?"start":x===7&&gap<76?"end":"middle",xx=', 'var a=x===0&&gap<84?"start":x===5&&gap<84?"end":"middle",xx=')
    t = R(t, "'\" text-anchor=\"'+a+'\">令和'+x+'年度</text>'", "'\" text-anchor=\"'+a+'\">'+YJ[YS[x]]+'</text>'")
    t = R(t, 'c._hv={s:s,xs:s.rows.map(function(r){return [r.y,X(+r.y.slice(1))];}),W:W};', 'c._hv={s:s,xs:s.rows.map(function(r){return [r.y,X(YS.indexOf(r.y))];}),W:W};')
    # 位置づけと年表のタブの、改訂の節を、平成28年度の KPI の見直しの節に替える
    t = RS(t, '  var EVNO={r4:3,r6:5};', '  document.getElementById("kaitei").innerHTML=k;', r'''  k+='<details class="kai"><summary><h3>平成28年度の報告書で見直した成果指標（'+D.minaoshi.length+'件）</h3></summary><p class="sub">平成28年度の報告書の施策検証シートの<q>（KPIの見直し内容）</q>の表のうち、<q>見直し無し</q>でないものです。見直した理由と、見直しの前と後の値は、報告書の字です。</p>';
  k+='<table class="t st dt"><colgroup><col style="width:22%"><col style="width:20%"><col><col style="width:22%"></colgroup><thead><tr><th scope="col">取り組み</th><th scope="col">成果指標</th><th scope="col">見直した理由と値</th><th scope="col">報告書のページ</th></tr></thead><tbody>';
  D.minaoshi.forEach(function(m){var t=BYID[m.id];
    k+='<tr><th scope="row">'+goLink(t)+'</th><td class="wide" data-label="成果指標">'+esc(m.name)+'</td><td class="vals" data-label="見直した理由と値"><span><q>'+esc(m.riyu)+'</q></span>'+m.rows.map(function(r){return '<span>'+esc(r[0])+'：見直しの前 <q>'+esc(r[1])+'</q>、後 <q>'+esc(r[2])+'</q></span>';}).join("")+'</td><td class="vals" data-label="報告書のページ"><span>'+miLink(m)+'</span></td></tr>';});
  k+='</tbody></table></details>';
  document.getElementById("kaitei").innerHTML=k;''')
    # ---- 図
    t = R(t, 'var F={year:"r7",', 'var F={year:"r2",')
    t = R(t, 'if(RM.matches&&!sel){setYear("r7",false);return;}', 'if(RM.matches&&!sel){setYear("r2",false);return;}')
    t = R(t, 'setYear("r3",false);if(sel){draw();panel();}played("r3");', 'setYear(YS[0],false);if(sel){draw();panel();}played(YS[0]);')
    t = R(t, '  if(y==="r7")row("<q>KPIの達成度</q>（施策検証シートの字）",t.tasseido7);\n', '')
    # ---- 年度ごとの検証
    t = RS(t, ' {k:"tasseido",l:', "'<p class=\"sub\">空欄</p>');}},\n", '')
    t = R(t, "'<p class=\"nen-kek\">'+esc(n.kekka)+'<span class=\"nen-rq\">", "'<p class=\"nen-kek\">'+esc(n.kekka)+(n.chu?dm(n.chu):'')+'<span class=\"nen-rq\">")
    t = R(t, '<td colspan="5" class="sub">成果指標はありません。</td>', '<td colspan="6" class="sub">成果指標はありません。</td>')
    t = R(t, """[["目標",r.mokuhyo],["実績",r.jisseki],["達成率",r.tasseiritsu]].map(function(x){return '<div><dt>'+x[0]+'</dt><dd'+(x[1]===""?' class="emp"':'')+'>'+esc(blank(x[1]))+'</dd></div>';})""",
          """[["目標",r.mokuhyo],["実績",r.jisseki],["達成率",r.tasseiritsu]].map(function(x){return '<div><dt>'+x[0]+'</dt><dd'+(x[1]===""?' class="emp"':'')+'>'+esc(blank(x[1]))+(x[0]==="達成率"?jiNote(x[1],y):"")+'</dd></div>';})""")
    t = R(t, '<th colspan="6" scope="colgroup">成果指標（その年度の報告書の、その年度の行）</th>', '<th colspan="7" scope="colgroup">成果指標（その年度の報告書の、その年度の行）</th>')
    t = R(t, "'<span class=\"sub\">報告書 '+esc(D.docs[y].hakko)+'</span><span class=\"nen-ys\">", "(D.docs[y].hakko?'<span class=\"sub\">報告書 '+esc(D.docs[y].hakko)+'</span>':'')+'<span class=\"nen-ys\">")
    t = R(t, "  R+='<h6 class=\"nb-d\"><q>'+((y===\"r3\"||y===\"r4\")?'実施していること':'実施したことの成果や効果')+'</q></h6>'+nenList(t,y,\"seika\");",
          "  if(t.bun[y].n4)R+='<h6 class=\"nb-d\">④の欄の、見出しの前の項目</h6>'+nenList(t,y,\"n4\");\n  R+='<h6 class=\"nb-d\"><q>実施していること</q></h6>'+nenList(t,y,\"seika\");")
    t = R(t, "'<p class=\"nb-s\">外部検証のコメント</p>'+nenList(t,y,\"comment\")+'</details>';",
          "'<p class=\"nb-s\">外部検証のコメント</p>'+nenList(t,y,\"comment\")+'</details>'+extraBun(t,y);")
    t = R(t, "<summary>このほかの欄（<q>基本目標、基本的方向を踏まえて</q>、<q>今後の課題</q>、外部検証のコメント）</summary><p class=\"nb-s\">基本目標、基本的方向を踏まえて</p>",
          "<summary>このほかの欄（<q>基本目標、基本的方向を踏まえて</q>、<q>今後の課題</q>、外部検証のコメント）</summary>'+(t.bun[y].n5?'<p class=\"nb-s\">⑤の欄の、見出しの前の項目</p>'+nenList(t,y,\"n5\"):'')+'<p class=\"nb-s\">基本目標、基本的方向を踏まえて</p>")
    t = R(t, "<p class=\"sub\">令和2年度の報告書（第1期の総合戦略）は、このページでは扱っていません。</p>", "<p class=\"sub\">平成27年度は計画の最初の年度で、前の年度の報告書はありません。</p>")
    # ---- スマホ
    t = R(t, 'var M={m:"home",y:"r7",', 'var M={m:"home",y:"r2",')
    t = R(t, 'y=YS.indexOf(o.y)>=0?o.y:"r7";', 'y=YS.indexOf(o.y)>=0?o.y:"r2";')
    t = R(t, 'return {m:"t",id:tm[1],y:"r7"};', 'return {m:"t",id:tm[1],y:"r2"};')
    t = R(t, 'if(h==="#ichi")return {m:"ichi",y:"r7"};', 'if(h==="#ichi")return {m:"ichi",y:"r2"};')
    t = R(t, "<p class=\"m-lead\">総合戦略は、総合計画の取り組みのなかから人口減少、超高齢社会対策に特化した施策を取り出した計画で、取り組み40を毎年検証しています。</p>",
          "<p class=\"m-lead\">総合戦略（第1期）は、まち・ひと・しごと創生法に規定される計画で、施策50を毎年度検証しています。</p>")
    t = R(t, "<p>令和7年度の報告書の値について、ほかの報告書や総合戦略に別の値が書かれている所です。総合戦略の改訂で改めた目標と、報告書に理由が書かれているもののほかは、値が改められた理由は報告書に書かれていません。</p>",
          "<p>令和2年度の報告書の値について、ほかの報告書に別の値が書かれている所と、令和2年度の報告書の施策検証シートと一覧表で検証結果の字が別の所です。平成28年度の報告書の<q>（KPIの見直し内容）</q>に載っているもののほかは、値が改められた理由は報告書に書かれていません。</p>")
    t = R(t, "  DANS.push([\"seika\",(y===\"r3\"||y===\"r4\")?\"実施していること\":\"実施したことの成果や効果\",function(){return nenList(t,y,\"seika\");}]);",
          "  DANS.push([\"seika\",\"実施していること\",function(){return (t.bun[y].n4?'<h4 class=\"m-h4\">④の欄の、見出しの前の項目</h4>'+nenList(t,y,\"n4\"):'')+nenList(t,y,\"seika\");}]);")
    t = R(t, "'<h4 class=\"m-h4\">基本目標、基本的方向を踏まえて</h4>'+nenList(t,y,\"fumaete\")",
          "(t.bun[y].n5?'<h4 class=\"m-h4\">⑤の欄の、見出しの前の項目</h4>'+nenList(t,y,\"n5\"):'')+'<h4 class=\"m-h4\">基本目標、基本的方向を踏まえて</h4>'+nenList(t,y,\"fumaete\")")
    t = R(t, "  (t.notes[y]||[]).forEach(function(x){h+='<p class=\"sub\">'+esc(x)+'</p>';});\n  DANS.forEach(",
          "  DANS.push([\"icom\",\"一覧表の検証委員からのコメント\",function(){return icomBody(t,y);}]);\n"
          "  if(y===\"h28\"&&t.sai.length)DANS.push([\"sai\",\"シートの下の枠（平成28年度の報告書）\",function(){return saiHtml(t);}]);\n"
          "  (t.notes[y]||[]).forEach(function(x){h+='<p class=\"sub\">'+esc(x)+'</p>';});\n  DANS.forEach(")
    t = R(t, "+(s.goal.d?dm(noteTip(s.goal.d)):'')+'</dd></dl>';\n      h+='<div class=\"chart m-chart\"",
          "+(s.goal.d?dm(noteTip(s.goal.d)):'')+'</dd></dl>'+miHtml(s);\n      h+='<div class=\"chart m-chart\"")
    t = R(t, "h+='<h3 class=\"m-h3\">年表（令和3〜8年度）</h3><ol class=\"m-nen\">';", "h+='<h3 class=\"m-h3\">年表（平成27〜令和3年度）</h3><ol class=\"m-nen\">';")

    t = R(t, '目標値（令和7年度）', '目標値', 2)
    t = R(t, "    if(r===\"seika\"&&([\"r3\",\"r4\"].indexOf(L)>=0||[\"r3\",\"r4\"].indexOf(R)>=0))h+='<p class=\"sub\">令和3年度と令和4年度の報告書では、この欄の見出しは<q>実施していること</q>です。</p>';\n", '')
    t = R(t, 'の目標と実績（令和3年度〜令和7年度、', 'の目標と実績（平成27年度〜令和2年度、')
    # ---- 年度の字（まとめて）
    for a, b in (('令和3〜7年度', '平成27〜令和2年度'), ('令和3年度から令和7年度まで', '平成27年度から令和2年度まで'),
                 ('令和7年度の報告書', '令和2年度の報告書'), ('報告書（令和7年度）', '報告書（令和2年度）'),
                 ('令和3年度と令和7年度の組み合わせ', '平成27年度と令和2年度の組み合わせ'), ('令和7年度 ', '令和2年度 '), ('令和3年度 ', '平成27年度 '),
                 ('令和7年度の量的検証', '令和2年度の量的検証'), ('令和7年度の質的検証', '令和2年度の質的検証'), ('40の取り組み', '50の取り組み')):
        t = t.replace(a, b)

    # 位置づけ
    r2u = D['docs']['r2']['files'][0]['url']
    h27u = D['docs']['h27']['files'][0]['url']
    h30u = D['docs']['h30']['files'][0]['url']
    kd = D['plan_docs']['kaitei']
    ichi = f'''<section class="sec" id="ichi" aria-labelledby="h-ichi">
<h2 id="h-ichi">このページの位置づけ</h2>
<div class="ichi">
<dl class="kv ichi-kv">
<dt>総合戦略（第1期）</dt><dd>まち・ひと・しごと創生法に規定される市町村まち・ひと・しごと創生総合戦略として、平成27年10月に策定された「日野町くらし安心ひとづくり総合戦略」です。基本目標4と施策50からなります。計画の期間は、平成27年度と平成30年度の報告書では「平成２７年度からの５年間」、令和2年度の報告書では「平成２７年度からの６年間」と書かれています。<span class="sub">{ext(r2u + '#page=3', '報告書（令和2年度）PDF の3ページ')}、{ext(h30u + '#page=3', '報告書（平成30年度）PDF の3ページ')}、{ext(h27u + '#page=4', '報告書（平成27年度）PDF の4ページ')}</span></dd>
<dt>計画期間の延長</dt><dd>総合戦略は令和2年3月に改定されています（令和2年3月改定版）。改定版の3ページに、計画期間の延長の趣旨と、延長に伴う見直しが載っています。<span class="sub">{ext(kd['url'] + '#page=3', '総合戦略（令和2年3月改定版）3ページ')}</span></dd>
<dt>検証</dt><dd>毎年度の事業完了後に、基本目標と施策の取り組み状況を、外部有識者等の参画のもとに効果検証し、その結果を踏まえて施策の見直しや総合戦略の改訂を行います。検証は日野町総合計画懇話会が行い、施策検証結果報告書にまとめています。<span class="sub">{ext(r2u + '#page=3', '報告書（令和2年度）PDF の3ページ')}、{ext(r2u + '#page=1', '同 表紙')}</span></dd>
<dt>第2期との関係</dt><dd>令和3年度からは、日野町くらし安心ひとづくり総合戦略（第2期）です。第2期の検証は、このページの頭の切り替えで見られます。このページは、第1期の報告書の字に合わせて「施策」と書いています（第2期のページは「取り組み」）。</dd>
</dl>
<p class="ichi-links">関連するページ：<a href="index.html">総合戦略の検証（第2期 令和3〜7年度）</a></p>
</div>
</section>
'''
    t = RS(t, '<section class="sec" id="ichi" aria-labelledby="h-ichi">', '</div>\n</section>\n', ichi)
    # ---- 語：第1期の報告書の字に合わせて「施策」と書く（依頼者の決定 2026-12-13）。欄の名前（取り組み状況、今後の取り組み）は報告書の字のまま
    t = R(t, '（報告書の一覧表では、取り組みを<q>施策</q>と書いています）', '')
    t = R(t, '<dt>報告書の字</dt><dd>報告書では、取り組みを<q>施策</q>と書いています。施策検証シートの', '<dt>報告書の字</dt><dd>施策検証シートの')
    t = re.sub(r'(?<!今後の)(?<!「)取り組み(?!状況)', '施策', t)
    # ---- 埋め込み
    hk = meta['hakko']
    ev = events1(D, meta)
    li = []
    for y in reversed(YS):
        d = D['docs'][y]
        hw = '' if not d['hakko'] else f'（{d["hakko"]}）' if d['hakko_what'] == '表紙' else f'（答申の日付 {d["hakko"]}）'
        li.append(f'<li>日野町くらし安心ひとづくり総合戦略 施策検証結果報告書（{YJ[y]}）' + hw + '：'
                  + '、'.join(f'{ext(f["url"], f["label"])}（PDF：{f["mb"]}MB）' for f in d['files']) + '</li>')
    li.append(f'<li>{ext(kd["url"], kd["label"])}（PDF：{kd["mb"]}{kd["unit"]}）</li>')
    t = t.replace('{{HEADER}}', P.portal('header.html').replace('<a href="https://kken78.github.io/hino-portal/#g-plan">',
                                                                '<a href="https://kken78.github.io/hino-portal/#g-plan" aria-current="page">'))
    sib = P.portal('siblings-plan.html')
    cur = '<a href="' + P.PAGE_URL + '">総合戦略の検証</a>'
    t = R(t, '{{SIBLINGS}}', sib.replace(cur, '<span aria-current="page">総合戦略の検証</span>'))
    t = R(t, '{{SRCLI}}', '\n'.join(li))
    t = R(t, '{{NENPYO}}', nenpyo1(ev))
    ich = meta['ich_diff']
    ich_txt = '、'.join(f'{k} の{YJ[y]}' for (k, y) in sorted(ich, key=lambda x: (B.keyf(x[0]), YS.index(x[1]))))
    foot_data = P.FOOT_DATA_LINK.replace('blob/main/data.js', 'blob/main/data-dai1ki.js').replace('data.js（このページで使うデータ）', 'data-dai1ki.js（このページで使うデータ）') \
        .replace('inputs.lock.json', 'inputs-dai1ki.lock.json')
    t = t.replace('{{FOOT_SOURCE}}', P.FOOT_SOURCE).replace('{{FOOT_LICENSE}}', P.FOOT_LICENSE.replace('data.js と kensho.json', 'data-dai1ki.js'))
    t = t.replace('{{FOOT_DATA_LINK}}', foot_data)
    head = P.head_meta().replace(f'<link rel="canonical" href="{P.PAGE_URL}">', f'<link rel="canonical" href="{P.PAGE_URL}dai1ki.html">') \
        .replace(f'<meta property="og:url" content="{P.PAGE_URL}">', f'<meta property="og:url" content="{P.PAGE_URL}dai1ki.html">') \
        .replace('総合戦略（第2期）の毎年の施策検証の結果（令和3〜7年度）', '総合戦略（第1期）の毎年の施策検証の結果（平成27〜令和2年度）') \
        .replace(P.TITLE, TITLE1).replace('取り組みごとに', '施策ごとに')
    t = t.replace('{{HEADMETA}}', head)
    rep = {'KISW': P.kisw(1), 'R7URL': D['docs']['r2']['files'][0]['url'], 'PAGEURL': D['page_url'], 'NTP': P.NTP, 'NT': P.NT, 'TITLE': TITLE1,
           'ICHN': str(len(ich)), 'ICHTXT': ich_txt, 'TENKI': '2026年12月13日', 'REPO': P.REPO_URL, 'R7HAKKO': hk['r2']['ji'],
           'COUNTNOTE': '各年度の報告書の施策検証シートの検証結果を数えると、令和2年度の報告書では違う数になります（6つの施策で、シートと一覧表の検証結果の字が別です）。'}
    for k, v in rep.items():
        t = t.replace('{{' + k + '}}', v)
    left = re.findall(r'\{\{\w+\}\}', t)
    if left:
        raise B.BuildError(f'dai1ki.html に埋め残しがある：{left}')
    # 第2期の年度と字が残っていないこと（JS と CSS の注釈、期の切り替え、第2期を指す字を除いて）
    u = re.sub(r'/\*.*?\*/|<!--.*?-->', '', t, flags=re.S).replace(P.kisw(1), '')
    for ok in ('第2期との関係', '令和3年度からは、日野町くらし安心ひとづくり総合戦略（第2期）です。第2期の検証', '総合戦略の検証（第2期 令和3〜7年度）',
               '年表（平成27〜令和3年度）', '平成27年度から令和3年度まで', '（第2期のページは「取り組み」）'):
        u = u.replace(ok, '')
    bad = [m.group(0) for m in re.finditer(r'令和[3-9]年度|令和[3-9]〜|第2期|"r[3-7]"|\.r[3-7]\b|取り組み40|【R7】', u)]
    if bad:
        raise B.BuildError(f'dai1ki.html に第2期の字が残っている：{sorted(set(bad))}')
    return t


def build_all(town_docs1, plans1):
    inp = B.Inputs({'hino-town-docs': town_docs1, 'shiga-hino-plans': plans1}, lock=B1.LOCK)
    data, meta = B1.build(inp)
    html = render1(data, meta)
    js = '/* tools/build.py が作る。手で直さない */\nwindow.KENSHO=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    return {'dai1ki.html': html, 'data-dai1ki.js': js}, meta
