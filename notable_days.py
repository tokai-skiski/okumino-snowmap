"""カメラ画像を間引かずに残す「注目日」を決めて docs/notable_days.json に書く。

エックスサーバーの camera_maintain.sh が毎晩これを読み、注目日の画像は5分おきのまま永久保存する
(注目日以外は2週間たったら30分おきに間引く)。

注目日:
  - オープン・営業再開・営業終了の日と、その前後1日(data/open_history.csv)
  - 大雪の日と翌日(アメダスの24時間降雪20cm以上、またはスキー場の積雪が1日で20cm以上増えた日)
  - 年末年始(12/27〜1/4)、1〜2月の土日祝、3連休
  - data/notable_manual.csv に書いた日(イベントなど。列:日付,理由)
"""
import csv, json, os
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')
HOLIDAYS = {'2026-11-23', '2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03', '2027-01-11', '2027-02-11',
            '2027-02-23', '2027-03-21', '2027-03-22'}   # 2026-27シーズンの祝日など(毎シーズン足す)
days = {}


def add(d, why):
    if isinstance(d, (date, datetime)):
        d = d.strftime('%Y-%m-%d')
    if d:
        days.setdefault(d[:10], set()).add(why)


def rows(name):
    p = os.path.join(D, name)
    return list(csv.DictReader(open(p, encoding='utf-8-sig'))) if os.path.exists(p) else []


# オープン・再開・終了
for r in rows('open_history.csv'):
    k = r['できごと']
    if any(w in k for w in ('営業開始', '営業再開', 'プレオープン', '限定営業', '営業なし', '一時休止', '営業終了')) and '未確定' not in k:
        d0 = datetime.strptime(r['記録日時'][:10], '%Y-%m-%d').date()
        for i in (-1, 0, 1):
            add(d0 + timedelta(days=i), f"{r['スキー場']} {k}")

# 大雪(アメダス)
for r in rows('amedas_log.csv'):
    try:
        v = float(r['snow24h'])
    except (TypeError, ValueError):
        continue
    if v >= 20:
        d0 = datetime.strptime(r['time'][:10], '%Y-%m-%d').date()
        add(d0, f"大雪({r['name']} 24時間降雪{v:.0f}cm)")
        add(d0 + timedelta(days=1), '大雪の翌日')

# 大雪(スキー場の積雪の増え方。0cmからの切り替わりと1日60cm超は読み違いとして無視)
last = {}
for r in rows('snow_log.csv'):
    try:
        v = float(r['snow_cm'])
    except (TypeError, ValueError):
        continue
    t = datetime.strptime(r['generated'][:16], '%Y-%m-%d %H:%M')
    p = last.get(r['id'])
    if p and p[1] > 0 and timedelta(hours=12) <= t - p[0] <= timedelta(hours=30) and 20 <= v - p[1] <= 60:
        add(t.date(), f"大雪({r['name']} 積雪+{v - p[1]:.0f}cm)")
        add(t.date() + timedelta(days=1), '大雪の翌日')
    if not p or t - p[0] >= timedelta(hours=20):
        last[r['id']] = (t, v)

# ハイシーズン
today = date.today()
season = today.year if today.month >= 7 else today.year - 1
d = date(season, 12, 1)
while d <= date(season + 1, 3, 31):
    s = d.strftime('%Y-%m-%d')
    if date(season, 12, 27) <= d <= date(season + 1, 1, 4):
        add(d, '年末年始')
    elif d.month in (1, 2) and (d.weekday() >= 5 or s in HOLIDAYS):
        add(d, '1〜2月の土日祝')
    elif s in HOLIDAYS and d.weekday() in (0, 4):
        add(d, '3連休')
    d += timedelta(days=1)

# 手で足す日(イベントなど)
for r in rows('notable_manual.csv'):
    add(r.get('日付'), r.get('理由') or '手入力')

out = {'generated': datetime.now().strftime('%Y-%m-%d %H:%M'),
       'days': sorted(days), 'reasons': {k: sorted(v) for k, v in sorted(days.items())}}
json.dump(out, open(os.path.join(HERE, 'docs', 'notable_days.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(days), '日')
