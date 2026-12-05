# 奥美濃スキー場 積雪・営業状況マップ

[東海地方スキー・スノボ情報局](https://tokai-ski-snowboard.com/) の積雪マップ用のデータを作る置き場所です。

- 毎日 6:00・7:30・10:00・13:00(日本時間)ごろ、奥美濃8スキー場の公式サイトに載っている積雪・気温・リフトとコースの運行状況を読み取り、`docs/snow.json` に保存します(GitHub Actions)。
- 天気予報と観測値は気象庁のデータを使っています。
- 読み取れなかった値は空欄(null)にし、推測で埋めません。
- 確認用ページ:https://tokai-skiski.github.io/okumino-snowmap/

## ファイル

| ファイル | 内容 |
|---|---|
| `scrape.py` | 公式サイトと気象庁から読み取り、`snow.json` を作る |
| `snowmap_snippet.html` | ブログの固定ページ(カスタムHTMLブロック)に貼る地図と一覧 |
| `build_site.py` | 確認用ページ `docs/index.html` を作る |
| `.github/workflows/scrape.yml` | 自動実行の時刻と手順 |

地図:[地理院タイル](https://maps.gsi.go.jp/development/ichiran.html)、[Leaflet](https://leafletjs.com/)


## 交通量・駐車場の記録

- `data/traffic_log.csv`:国道156号(郡上市内3地点)の1時間ごとの交通量。出典:国土交通省API機能による交通量(参考値)を加工して作成(交通量API https://www.jartic-open-traffic.org/ を使用していますが、内容は国土交通省によって保証されたものではありません)
- `data/parking_log.csv`:公式サイトの駐車場欄(ウイングヒルズ・ひるがの・鷲ヶ岳)
