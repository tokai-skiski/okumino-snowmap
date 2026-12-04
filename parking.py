"""公式サイトの「駐車場状況」を読み取り、data/parking_log.csv に追記する。
曜日・時間帯ごとの混み具合(何時に満車になるか)を、シーズンを通して記録するためのもの。
表示が空のとき(シーズン前・夜間など)は記録しない。推測で埋めない。
使い方: python parking.py [--dry]"""
import csv, datetime, os, re, sys, time, urllib.request
from bs4 import BeautifulSoup

JST = datetime.timezone(datetime.timedelta(hours=9))
UA = {'User-Agent': 'Mozilla/5.0 (compatible; tokai-ski-snowmap/0.1; +https://tokai-ski-snowboard.com/)'}
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'parking_log.csv')
HEAD = ['取得時刻', '曜日', 'スキー場', '項目', '状況', 'ページの更新表示', 'URL']
WD = '月火水木金土日'


def get(url):
    for i in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception:
            if i == 2:
                raise
            time.sleep(10)


def clean(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def rows_of(table):
    out = []
    for tr in table.find_all('tr'):
        th, td = tr.find('th'), tr.find('td')
        if th and td:
            out.append((clean(th.get_text(' ')), clean(td.get_text(' '))))
        else:
            cells = [clean(c.get_text(' ')) for c in tr.find_all(['th', 'td'])]
            cells = [c for c in cells if c]
            if len(cells) >= 2:
                out.append((cells[0], ' / '.join(cells[1:])))
            elif cells:
                out.append(('駐車場', cells[0]))
    return out


def wing(s):
    box = s.select_one('#access_today')
    if not box:
        return [], ''
    up = box.select_one('.update')
    t = box.select_one('table.driveinfo')
    rows = [r for r in rows_of(t) if '駐車' in r[0]] if t else []
    return rows, clean(up.get_text()) if up else ''


def hirugano(s):
    sec = s.find(id='car')
    t = sec.find('table') if sec else None
    return (rows_of(t) if t else []), ''


def washi(s):
    h = s.find(lambda x: x.name in ('h2', 'h3', 'h4') and '駐車場案内' in x.get_text())
    if not h:
        return [], ''
    parts = []
    for el in h.find_all_next():
        if el.name in ('h2', 'h3', 'h4') and el is not h:
            break
        if el.name in ('p', 'li', 'td', 'dd', 'span', 'div') and not el.find(['p', 'li', 'td', 'dd', 'div']):
            tx = clean(el.get_text(' '))
            if tx and tx not in parts:
                parts.append(tx)
    text = ' '.join(parts)[:300]
    return ([('駐車場案内', text)] if text else []), ''


SOURCES = [
    ('ウイングヒルズ白鳥リゾート', 'https://winghills.net/access/', wing),
    ('ひるがの高原スキー場', 'https://www.hiruganokogen.com/condition/', hirugano),
    ('鷲ヶ岳スキー場', 'https://ski.washigatake.jp/condition/', washi),
]


def main(dry=False):
    now = datetime.datetime.now(JST)
    stamp, wd = now.strftime('%Y-%m-%d %H:%M'), WD[now.weekday()]
    new = []
    for name, url, fn in SOURCES:
        try:
            s = BeautifulSoup(get(url), 'html.parser')
            for x in s(['script', 'style', 'noscript', 'svg']):
                x.decompose()
            rows, up = fn(s)
        except Exception as e:
            print(name, '読み取り失敗', e)
            continue
        for item, status in rows:
            if status:
                new.append([stamp, wd, name, item, status, up, url])
        print(name, len(rows), '件', up)
    if dry:
        for r in new:
            print(r)
        return
    if not new:
        return
    first = not os.path.exists(LOG)
    with open(LOG, 'a', encoding='utf-8-sig' if first else 'utf-8', newline='') as f:
        w = csv.writer(f)
        if first:
            w.writerow(HEAD)
        w.writerows(new)


if __name__ == '__main__':
    main('--dry' in sys.argv)
