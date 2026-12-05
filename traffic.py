"""国道156号(郡上市)の1時間ごとの交通量を data/traffic_log.csv に追記する。
曜日・時間帯ごとのスキー場への行き来(混雑の目安)を調べるため。
API は過去3か月分しか残らないので、毎日、前日分までを保存しておく。
出典:国土交通省API機能による交通量(参考値)を加工して作成
(交通量API https://www.jartic-open-traffic.org/ 。内容は国土交通省によって保証されたものではない)
使い方: python traffic.py"""
import csv, datetime, json, os, time, urllib.parse, urllib.request

JST = datetime.timezone(datetime.timedelta(hours=9))
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'traffic_log.csv')
# 常時観測点コード: 地点のおおよその位置
POINTS = {
    5115630: '国道156号 郡上市八幡付近(35.736,136.952)',
    5115650: '国道156号 郡上市白鳥町付近(35.883,136.854)',
    5115680: '国道156号 郡上市高鷲町付近(35.998,136.901)',
}
HEAD = ['観測日', '曜日', '時', '常時観測点コード', '地点', '上り小型', '上り大型', '下り小型', '下り大型', '上り欠測', '下り欠測']
WD = '月火水木金土日'


def query(cql):
    p = {'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature', 'typeNames': 't_travospublic_measure_1h',
         'srsName': 'EPSG:4326', 'outputFormat': 'application/json', 'exceptions': 'application/json', 'cql_filter': cql}
    u = 'https://api.jartic-open-traffic.org/geoserver?' + urllib.parse.urlencode(p)
    req = urllib.request.Request(u, headers={'User-Agent': 'tokai-ski-snowmap/0.1 (+https://tokai-ski-snowboard.com/)'})
    return json.loads(urllib.request.urlopen(req, timeout=90).read())


def logged_days():
    if not os.path.exists(LOG):
        return set()
    with open(LOG, encoding='utf-8-sig') as f:
        return {r['観測日'] for r in csv.DictReader(f)}


def main():
    today = datetime.datetime.now(JST).date()
    done = logged_days()
    # 未保存の日を、直近85日以内でさかのぼって埋める(APIの保存期間は約3か月)
    days = [today - datetime.timedelta(days=i) for i in range(85, 0, -1)]
    days = [d for d in days if d.strftime('%Y-%m-%d') not in done]
    if not days:
        print('保存済み')
        return
    rows = []
    for pt, name in POINTS.items():
        i = 0
        while i < len(days):
            chunk = days[i:i + 10]
            i += 10
            cql = (f"道路種別=3 AND 常時観測点コード={pt} AND 時間コード>={chunk[0]:%Y%m%d}0000"
                   f" AND 時間コード<={chunk[-1]:%Y%m%d}2300")
            try:
                feats = query(cql).get('features', [])
            except Exception as e:
                print(pt, '取得失敗', e)
                continue
            want = {d.strftime('%Y%m%d') for d in chunk}
            for f in feats:
                x = f['properties']
                c = str(x['時間コード'])
                if c[:8] not in want:
                    continue
                d = datetime.date(int(c[:4]), int(c[4:6]), int(c[6:8]))
                rows.append([d.strftime('%Y-%m-%d'), WD[d.weekday()], int(c[8:10]), pt, name,
                             x['上り・小型交通量'], x['上り・大型交通量'], x['下り・小型交通量'], x['下り・大型交通量'],
                             x['上り・欠測'], x['下り・欠測']])
            time.sleep(1)
    # 3地点とも1件もない日は、まだ生成されていないとみなして保存しない(翌日に再取得)
    got = {r[0] for r in rows}
    rows = [r for r in rows if r[0] in got]
    rows.sort(key=lambda r: (r[0], r[3], r[2]))
    if not rows:
        print('新しいデータなし')
        return
    first = not os.path.exists(LOG)
    with open(LOG, 'a', encoding='utf-8-sig' if first else 'utf-8', newline='') as f:
        w = csv.writer(f)
        if first:
            w.writerow(HEAD)
        w.writerows(rows)
    print(len(got), '日分', len(rows), '行を追記')


if __name__ == '__main__':
    main()
