# 総合戦略の検証（第2期 令和3〜7年度）（日野町データポータル・非公式）

日野町くらし安心ひとづくり総合戦略（第2期）の取り組み40について、施策検証結果報告書5冊（令和3〜7年度）の点・検証結果・成果指標・内部検証の文を、令和7年度の報告書に立って並べるページです。中身は「まとめ」「取り組み」「位置づけと年表」の3つのタブに分けています（DESIGN.md ADR-9）。ほかの報告書や総合戦略に別の値が書かれている値には「注」を付け、ページの下に注の一覧を置いています（ADR-2・ADR-5）。幅 768px 未満の画面は、PC と別の作り（初めの画面・基本目標・取り組みの3段）にしています（ADR-11）。日野町の公式のサイトではありません。


## 総合計画・総合戦略・検証の関係

```mermaid
flowchart TB
  subgraph SOGO["第6次日野町総合計画（町の最上位の計画。基本構想と基本計画は議会の議決を経る）"]
    direction TB
    S1["基本構想：令和3〜12年度の10年間"]
    S2["基本計画：令和3〜7年度の5年間。5年後に見直す。政策の柱5・34の分野・指標"]
    S3["実施計画：3年計画で毎年度見直す"]
    S4["総合計画の評価：毎年の事務事業評価と、5年後の住民参加による外部評価（このページでは扱わない）"]
    S1 ~~~ S2 ~~~ S3 ~~~ S4
  end
  subgraph SENRYAKU["日野町くらし安心ひとづくり総合戦略（第2期）：まち・ひと・しごと創生法にもとづく計画"]
    direction TB
    T1["基本目標4・取り組み40。取り組みごとに成果指標と目標値"]
    T2["毎年の検証（このページ）"]
    T1 --- T2
  end
  SOGO -- "取り組みのなかから人口減少、超高齢社会対策に特化した施策を取り出し、重点施策とする" --> SENRYAKU
  classDef here stroke-width:5px
  class T2 here
```

毎年の検証の進め方：

1. 担当課の内部検証
2. 日野町総合計画懇話会の外部検証
3. 結果の公表
4. 施策の見直しと総合戦略の改訂に反映

検証の対象は総合戦略の取り組み40で、総合計画の全体ではありません。

根拠（資料の名前とページ。ページは PDF のページ。カッコ内は冊子に印刷されたページ）：

| 書かれていること | 資料とページ |
|---|---|
| 総合計画は、基本構想（令和3〜12年度）・基本計画（令和3〜7年度）・実施計画（3年計画で毎年度見直す）からなる。基本構想と基本計画は日野町総合計画策定条例に規定し、議会の議決を経て策定する | [第6次日野町総合計画 本編 はじめに〜第1部 序論](https://www.town.shiga-hino.lg.jp/cmsfiles/contents/0000001/1791/01.pdf) 9ページ |
| 総合計画の政策の柱は5つ | 下の総合戦略 8ページ（6ページ）に、政策の柱5つの名前が載っている |
| 毎年の事務事業評価（行政評価）、5年後の基本計画の見直しのときの住民参加による外部評価。事務事業は34分野の基本施策の単位で評価する | [第6次日野町総合計画 本編 第4部 計画の推進](https://www.town.shiga-hino.lg.jp/cmsfiles/contents/0000001/1791/06.pdf) 2ページ「計画の進行管理と評価」 |
| 総合戦略は、まち・ひと・しごと創生法第10条にもとづき、総合計画の取り組みのなかから、人口減少、超高齢社会対策に特化した施策を重点施策として取り組む | [日野町くらし安心ひとづくり総合戦略（第2期）令和6年3月改訂版](https://www.town.shiga-hino.lg.jp/cmsfiles/contents/0000005/5742/2.pdf) 8ページ（6ページ）「総合戦略の位置づけ（第６次日野町総合計画との関連）」 |
| 検証は年1回、学識経験者等外部委員で構成する組織で行い、結果を公表する。内部検証・外部検証・予算編成・執行の流れ | 同 12ページ（10ページ）「PDCA サイクルと推進体制」と、その図 |
| 検証結果を踏まえた施策の見直しや総合戦略の改訂を行う | [施策検証結果報告書（令和7年度）](https://www.town.shiga-hino.lg.jp/cmsfiles/contents/0000004/4666/70.pdf) 3ページ（1ページ）「１．はじめに　１）総合戦略の検証の実施について」 |
| 検証は日野町総合計画懇話会が行う | 同 表紙（報告書の作成者の名前） |

総合計画の本編は画像の PDF のため、字は計画ライブラリ（shiga-hino-plans の `data/plans/sogo6.json`）の書き起こしで確かめました。総合戦略の図の字（内部検証・外部検証）も、計画ライブラリの書き起こしによります。

## 日野町データポータルの中での、このページの受け持ち

```mermaid
flowchart LR
  P["日野町データポータル"]
  L["計画ライブラリ（shiga-hino-plans）：総合計画の本編、実施計画、総合戦略の本体に書いてあること"]
  D["総合計画 指標と事業費（hino-plan-dashboard）：総合計画の成果指標79（基準値と目標）、実施計画の事業費、住民意識調査"]
  K["このページ（hino-senryaku-kensho）：総合戦略の毎年の検証（取り組み40、成果指標の実績、令和3〜7年度）"]
  N["どのページにも載せていないもの：総合計画の毎年度の評価"]
  P --- L
  P --- D
  P --- K
  P -.- N
  classDef here stroke-width:5px
  class K here
```

## 第1期（平成27〜令和2年度）のページ

日野町くらし安心ひとづくり総合戦略（第1期。平成27〜令和2年度）の施策50について、施策検証結果報告書6冊の点・検証結果・成果指標・内部検証の文を、令和2年度の報告書に立って並べるページ `dai1ki.html`（データ `data-dai1ki.js`）です。第2期のページと同じ考え方・同じ部品で作り、ページの頭の切り替え（スマホは初めの画面の検証結果の数の下）で行き来します。決まりは DESIGN.md ADR-19。

- 材料：`inputs-dai1ki.lock.json`（hino-town-docs の `data/struct/senryaku1-*.tsv` と検収の台帳ほか。DOCS_SCHEMA.md 13.17・13.18。shiga-hino-plans の第1期の本編の原典の文字）。第2期と版が違うので、別のフォルダを `HINO_TOWN_DOCS1`・`SHIGA_HINO_PLANS1`（または `--town-docs1`・`--plans1`）で指す
- 作り方：`tools/build.py` が、第2期と一緒に作る（`tools/build_data1.py`・`tools/build_page1.py`）。検査は `python3 tools/check_dai1ki.py`（行の数の検算を含む）
- 第2期との違い：語は報告書の字に合わせて「施策」。総合戦略の版の値と改訂の節は無く、代わりに施策内容、一覧表の検証委員からのコメント、平成28年度の報告書のシートの下の枠と「（KPIの見直し内容）」を出す。数でない達成率には注を付ける
- kensho.json には、第1期を入れていない

## 置き場所

- ページ：https://kken78.github.io/hino-senryaku-kensho/ （2026-12-08 に GitHub Pages で表示されるようにした）
- 設計の決定：[DESIGN.md](DESIGN.md)
- ポータル全体の決まり：hino-portal の DESIGN.md

## 出典

| 資料 | 形式 | 使うところ |
|---|---|---|
| 日野町くらし安心ひとづくり総合戦略（第2期）施策検証結果報告書（令和3〜7年度の5冊） | PDF | 点・検証結果・成果指標の値・内部検証と外部検証の文 |
| 日野町くらし安心ひとづくり総合戦略（第2期）令和3年3月策定の版・令和4年12月改訂版・令和6年3月改訂版・新旧対照表 | PDF | 取り組み e001〜e040、成果指標の版の値、改訂の時期 |
| 町のお知らせ「『第2期日野町くらし安心ひとづくり総合戦略』の計画期間を延長します」（2026年1月27日公開） | HTML | 年表 |

このリポジトリは原典を直接読みません。hino-town-docs と shiga-hino-plans が原典から作ったものを読みます（`inputs.lock.json` に commit・パス・sha256）。原典の PDF はリポジトリに入れません。

- hino-town-docs：`data/struct/senryaku-sheet.tsv`・`-kpi`・`-bun`・`-tantou`・`-ichiran`（DOCS_SCHEMA.md §13.17）、`data/struct/audit/senryaku.tsv`、`data/struct/issues/hyoka-r6・r7-senryaku-kensho.tsv`、`data/sources.tsv`、`data/text/hyoka-r3〜r7-senryaku-kensho.txt`
- shiga-hino-plans：`data/plans/senryaku2.json`、`data/text_raw/senryaku2/` の4つ、`data/sources_index.tsv`

このリポジトリの中の表：

- `data/shihyo-taio.tsv`：成果指標の対応の表（66行）。**下書き。作成者が確認する前。置き場所は未定。**
- `data/shihyo-keikaku.tsv`：総合戦略の3つの版の成果指標の基準値と目標値（189行）。**下書き。作成者が確認する前。置き場所は未定。**

## ファイル

| ファイル | 中身 |
|---|---|
| index.html・data.js | ページとデータ。`tools/build.py` が作る。直接編集しない |
| dai1ki.html・data-dai1ki.js | 第1期のページとデータ。`tools/build.py` が作る。直接編集しない |
| kensho.json | 報告書の値を取り組みごとにまとめた JSON（下の「データを使うとき」）。`tools/build.py` が作る。直接編集しない |
| tools/build.py・tools/build_data.py | 材料を検算し、index.html・data.js・kensho.json を作る（標準ライブラリだけ） |
| tools/build_data1.py・tools/build_page1.py | 第1期の材料を検算し、dai1ki.html・data-dai1ki.js を作る（tools/build.py から呼ぶ） |
| tools/check_dai1ki.py | 第1期のページの検査（行の数の検算、hino-portal の共通の検査、実ブラウザでの検査） |
| tools/check.py | 検査（hino-portal の共通の検査、kensho.json と hino-town-docs の表の照らし合わせ、実ブラウザでの検査） |
| tools/junkai.py | 第1期と第2期の全部の画面（2026-12-11 に動かした数で PC 782、スマホ 504）を回し、はみ出し・重なり・小さい字・空の箱・字の決まりなどを確かめる |
| tools/kakunin.py | 形の違う取り組みを選び、PC とスマホを並べた画像を shots/kakunin/ に作る |
| tools/mihon.py | PC とスマホを同じ場面で並べた見比べの画像を shots/mihon/ に作る |
| tools/portal/ | hino-portal の shared/ の写し（shell.css・header.html・siblings-plan.html・footer.html） |
| inputs.lock.json・inputs-dai1ki.lock.json | 材料の版（リポジトリ・commit・パス・sha256）。第2期と第1期 |
| updates.tsv | ポータルのトップの「更新情報」に出す行（hino-portal DESIGN.md 2.6） |
| .github/workflows/check.yml | 検算・生成物の一致・検査 |

## 作り直し方

1. このリポジトリと同じフォルダに hino-town-docs と shiga-hino-plans を置き、`inputs.lock.json` の commit にする。別の場所にあるときは、環境変数 `HINO_TOWN_DOCS`・`SHIGA_HINO_PLANS`（または `--town-docs`・`--plans`）でフォルダを指す。
2. `python3 tools/build.py` を実行する。次の検算がすべて合ったときだけ書き出す。合わなければ、合わない所を表示して終了コード 1 で止まる。
   - 材料の sha256 が `inputs.lock.json` と同じ
   - 5つの表の全部の行が検収の台帳にあり ✓
   - 報告書5冊の表紙の題と発行の年月、総合戦略の3つの版の表紙の年月、延長のお知らせの行がある
   - 200枚のシートが総合戦略の e001〜e040 に結び付く
   - 一覧表の1,000行：①〜⑤の和が合計、点と区分の境目が合う、各年度の行の検証結果がその年度のシートと同じ
   - 対応の表で、報告書の指標がすべて1回ずつつながる。版の値と名前が版の文字のそのページにある
   - 総合戦略の改訂の前後の値と合う注は、改訂の前後の値が報告書にあり、令和6年3月の改訂で改めた成果指標は新旧対照表のページが1つに決まる
   - 令和7年度の報告書の成果指標が65
3. `python3 tools/build.py --check` で、作り直したものがいまの index.html・data.js・kensho.json と同じかを確かめられる。
4. 画面を変えたら `python3 tools/check.py` を通す（hino-portal は同じフォルダか `HINO_PORTAL`、hino-town-docs は同じフォルダか `HINO_TOWN_DOCS`。`tools/check.py` には `--town-docs` の引数は無い）。`--shots` で shots/ に画像を書く（shots/ はコミットしない）。

## 更新のしかた

- 材料が変わったとき：hino-town-docs・shiga-hino-plans を新しい commit にし、`inputs.lock.json` の commit と sha256 を書き換え、`python3 tools/build.py` を実行する。`inputs.lock.json` と index.html・data.js・kensho.json は同じコミットで直す。データを転記した日（`tools/build.py` の `TENKI`）も直す。
- 第1期の材料が変わったとき：hino-town-docs・shiga-hino-plans の新しい commit を別のフォルダに置き、`inputs-dai1ki.lock.json` の commit と sha256 を書き換え、`HINO_TOWN_DOCS1`・`SHIGA_HINO_PLANS1` を指して `python3 tools/build.py` と `python3 tools/check_dai1ki.py` を実行する。`inputs-dai1ki.lock.json` と dai1ki.html・data-dai1ki.js は同じコミットで直す。データを転記した日（`tools/build_page1.py` の `TENKI1`）も直す。build は、検収の台帳で ✓ でない行があると止まる。
- 次の年度の報告書が出たとき：hino-town-docs で取り込み・検収が済んでから、`tools/build_data.py` の年度（`YEARS`）と期待する件数（`EXPECT`）、対応の表の列を改める。基準にする報告書を変えるときは、先に DESIGN.md の ADR-2 を改める。
- 共通の部品：hino-portal の shared/ が変わったら、tools/portal/ に写し直して作り直す。
- 見る人に関わる更新の PR では、updates.tsv の先頭に、date を空にして「〜を追加しました。」の形の行を足す。

## データを使うとき

報告書の値を取り組みごとにまとめた JSON を、`kensho.json` に置いています。公開のページからは https://kken78.github.io/hino-senryaku-kensho/kensho.json で取れます。字は UTF-8 です。

- 項目と言葉（点、区分、検証結果など）の意味は、kensho.json の冒頭の「定義」にあります。
- 値は、施策検証結果報告書の字のままです（数に直していません。空は `""`）。
- 報告書に無い値（点の差、質的検証の点の和、画面のための値など）は入れていません。
- 使うときは、もとの報告書で確かめてください。
- 項目の名前や形を変えるときは、「形の版」を上げます。
- ライセンスは data.js と同じ扱いです（下の「ライセンス」）。

## ライセンス

コードは MIT License（[LICENSE](LICENSE)）。`data.js` と `kensho.json` の構造は CC BY 4.0（表示は https://github.com/kken78/hino-senryaku-kensho ）。転記した文字と数字は日野町の公表資料によるもので、このリポジトリのライセンスの対象外です。

対象ごとの扱い：

| 対象 | 該当するもの | 扱い |
|---|---|---|
| プログラム | tools/（tools/portal/ は hino-portal の shared/ の写しで、hino-portal と同じ MIT License）、.github/workflows/ | MIT License（LICENSE） |
| データの構造 | data.js と kensho.json の項目の選び方・並べ方、取り組みと成果指標のつなぎ方、注の決め方。`data/shihyo-taio.tsv` の対応の判断（tsunagi・note の列）と、`data/shihyo-keikaku.tsv` の列の作り方 | CC BY 4.0 |
| 原典から転記した部分 | data.js・kensho.json と画面に含まれる報告書と総合戦略の字と数（点、検証結果、成果指標の名前と値、内部検証・外部検証の文など）、`data/` の2つの表のうち原典から写した成果指標の名前・基準値・目標値 | このリポジトリのライセンスの対象外 |

原典から転記した部分の著作権は、日野町にあります。利用する場合は、日野町の条件に従ってください。

data.js と kensho.json は、次の2つのリポジトリのデータの構造（CC BY 4.0）をもとに作成しています。

- hino-town-docs（https://github.com/kken78/hino-town-docs ）の `data/struct/` の施策検証シートと一覧表の表、検収の台帳、原典の誤りの記録、資料の台帳。このリポジトリでは、表を取り組みと年度ごとにまとめ直し、ほかの報告書の値との比べを足しています
- shiga-hino-plans（https://github.com/kken78/shiga-hino-plans ）の `data/plans/senryaku2.json` の取り組みの一覧（e001〜e040）と原典の台帳。このリポジトリでは、取り組みの番号と名前で報告書のシートに結び付けています

data.js と kensho.json の構造を利用する場合は、「hino-senryaku-kensho（https://github.com/kken78/hino-senryaku-kensho）をもとに作成」のように出典を表示し、CC BY 4.0 であることを示してください。改変した場合は、その旨もあわせて書いてください。

## 公開の前に決めること

ページは 2026-12-08 に GitHub Pages で表示されるようにし、同じ日に日野町データポータルのトップにカードを足した。ページの題と検索エンジンへの扱いは 2026-12-12 に決めた。残っているのは、成果指標の対応の表（確認と置き場所）と、第1期のページの案の2つ（下の表）。

| 決めること | いまの形 | 手本の hino-shisan |
|---|---|---|
| ライセンス | 決めた（2026-12-08）。hino-shisan・hino-zaisei と同じ形（上の「ライセンス」） | コードは MIT License（LICENSE）、data.js の構造は CC BY 4.0、転記した字と数字は対象外と README とフッターに書く |
| ページの題 | 決めた（2026-12-12）。「総合戦略の検証（第2期 令和3〜7年度）」（DESIGN.md ADR-1） | 「固定資産台帳 町の資産」（分野・題・`<title>` の形は hino-portal DESIGN.md 2.2） |
| 成果指標の対応の表 | `data/shihyo-taio.tsv`・`data/shihyo-keikaku.tsv` は作成者が確認する前の下書き。置き場所も未定 | （当たるものは無い） |
| ポータルへの載せ方 | 載せた（2026-12-08。hino-portal のトップのカード、`shared/siblings-plan.html`、README の表、`updates-sites.tsv`） | hino-portal の PR でカードと一覧に足し、写している各リポジトリを同じ日に写し直した |
| 第1期のページ | 2026-12-13 に足した（DESIGN.md ADR-19）。第1期の報告書の時期のうち原典の文字の無い3冊（表紙の画像を2人が読んだ字）を使うことと、第1期にだけある担当部署の名前の並びは、依頼者の確認の前 | （当たるものは無い） |
| 検索エンジンへの扱い | 決めた（2026-12-12）。`<meta name="robots" content="noindex">` を付けない（`tools/build.py` の `NOINDEX = False`。2026-12-08〜12 は付けていた） | noindex は付けていない |

公開のときに直す所は `tools/build.py` の頭の「公開のときに直す所」の5つ（`PAGE_URL`・`NOINDEX`・`FOOT_SOURCE`・`FOOT_LICENSE`・`FOOT_DATA_LINK`）。5つとも入れてある（`NOINDEX` は 2026-12-12 に `False` にした）。直したら `python3 tools/build.py` で作り直す。

GitHub Pages：2026-12-08 に有効にした。手本と同じく、main の直下を Pages に出す（Settings > Pages > Deploy from a branch、main、/(root)）。index.html と data.js は直下にあり、相対のパスだけで動く。`.nojekyll` を置いている（hino-zaisei と同じ。`data/`・`tools/` を Jekyll に通さない）。ファビコンはポータルと同じ図を `data:` で HTML に持つ。OGP 画像は無い（hino-shisan と同じ。hino-zaisei は og.png を持つ）。
