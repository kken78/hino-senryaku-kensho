# 総合戦略の検証（第2期 令和3〜7年度）（日野町データポータル・非公式）

日野町くらし安心ひとづくり総合戦略（第2期）の取り組み40について、施策検証結果報告書5冊（令和3〜7年度）の点・検証結果・成果指標・内部検証の文を、令和7年度の報告書に立って並べるページです。中身は「まとめ」「取り組み」「位置づけと年表」の3つのタブに分けています（DESIGN.md ADR-9）。ほかの報告書や総合戦略に別の値が書かれている値には「注」を付け、ページの下に注の一覧を置いています（ADR-2・ADR-5）。幅 768px 未満の画面は、PC と別の作り（初めの画面・基本目標・取り組みの3段）にしています（ADR-11）。日野町の公式のサイトではありません。

- ページ：未公開（公開するかどうか、URL は依頼者が決める）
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

- `data/shihyo-taio.tsv`：成果指標の対応の表（66行）。**下書き。依頼者の確認の前。置き場所は未定。**
- `data/shihyo-keikaku.tsv`：総合戦略の3つの版の成果指標の基準値と目標値（189行）。**下書き。依頼者の確認の前。置き場所は未定。**

## ファイル

| ファイル | 中身 |
|---|---|
| index.html・data.js | ページとデータ。`tools/build.py` が作る。直接編集しない |
| tools/build.py・tools/build_data.py | 材料を検算し、index.html と data.js を作る（標準ライブラリだけ） |
| tools/check.py | 検査（hino-portal の共通の検査と、実ブラウザでの検査） |
| tools/junkai.py | 全部の画面（PC 542、スマホ 504）を回し、はみ出し・重なり・小さい字・空の箱・字の決まりなどを確かめる |
| tools/kakunin.py | 形の違う取り組みを選び、PC とスマホを並べた画像を shots/kakunin/ に作る |
| tools/mihon.py | PC とスマホを同じ場面で並べた見比べの画像を shots/mihon/ に作る |
| tools/portal/ | hino-portal の shared/ の写し（shell.css・header.html・siblings-plan.html・footer.html） |
| inputs.lock.json | 材料の版（リポジトリ・commit・パス・sha256） |
| updates.tsv | ポータルのトップの「更新情報」に出す行（hino-portal DESIGN.md 2.6）。いまは見出し行だけ |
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
3. `python3 tools/build.py --check` で、作り直したものがいまの index.html・data.js と同じかを確かめられる。
4. 画面を変えたら `python3 tools/check.py` を通す（hino-portal は同じフォルダか `HINO_PORTAL`）。`--shots` で shots/ に画像を書く（shots/ はコミットしない）。

## 更新のしかた

- 材料が変わったとき：hino-town-docs・shiga-hino-plans を新しい commit にし、`inputs.lock.json` の commit と sha256 を書き換え、`python3 tools/build.py` を実行する。`inputs.lock.json` と index.html・data.js は同じコミットで直す。データを転記した日（`tools/build.py` の `TENKI`）も直す。
- 次の年度の報告書が出たとき：hino-town-docs で取り込み・検収が済んでから、`tools/build_data.py` の年度（`YEARS`）と期待する件数（`EXPECT`）、対応の表の列を改める。基準にする報告書を変えるときは、先に DESIGN.md の ADR-2 を改める。
- 共通の部品：hino-portal の shared/ が変わったら、tools/portal/ に写し直して作り直す。
- 見る人に関わる更新の PR では、updates.tsv の先頭に、date を空にして「〜を追加しました。」の形の行を足す。

## ライセンス

ライセンスは依頼者が決めます（LICENSE はまだ置いていません）。転記した文字と数字は日野町の公表資料によるもので、このリポジトリのライセンスの対象外です。
