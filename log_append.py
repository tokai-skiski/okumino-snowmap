"""snow.json の内容を、記録用のCSVに1回分ずつ書き足す。

使い方:
  python log_append.py docs/snow.json            # 最新の1回分を追記
  python log_append.py --backfill                # git の履歴から過去分をまとめて追記

出力(data/ の下、UTF-8 BOM付きでExcelでも開ける):
  snow_log.csv : スキー場ごとの積雪・天気・営業状況(更新1回につき8行)
  jma_log.csv  : 気象庁アメダス(長滝)の観測値と、その日の天気予報(更新1回につき1行)
  amedas_log.csv : アメダス3か所(長滝・ひるがの・六厩)の観測値(観測時刻が変わったときだけ)
  park_log.csv : パーク状況(スキー場ごとに、内容が変わったときだけ)
  road_log.csv : 公式サイトの道路状況の文章(内容が変わったときだけ)
"""
import csv, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
SNOW = os.path.join(DATA, 'snow_log.csv')
JMA = os.path.join(DATA, 'jma_log.csv')
AMD = os.path.join(DATA, 'amedas_log.csv')
PARK = os.path.join(DATA, 'park_log.csv')
ROAD = os.path.join(DATA, 'road_log.csv')
AMD_COLS = ['generated', 'code', 'name', 'time', 'temp', 'humidity', 'wind', 'windDirection', 'sun1h',
            'precipitation1h', 'precipitation24h', 'snow', 'snow1h', 'snow24h']
PARK_COLS = ['generated', 'id', 'name', 'park', 'status', 'info']
ROAD_COLS = ['generated', 'id', 'name', 'road']

SNOW_COLS = ['generated', 'id', 'name', 'open', 'status_text', 'weather', 'snow_cm', 'temp_c',
             'lifts_open', 'lifts_total', 'courses_open', 'courses_total', 'site_updated', 'open_date', 'ok']
JMA_COLS = ['generated', 'amedas_name', 'amedas_time', 'amedas_temp_c', 'amedas_snow_cm',
            'forecast_report', 'today_text', 'today_pop', 'tomorrow_text', 'tomorrow_pop']


def seen_keys(path):
    if not os.path.exists(path):
        return set()
    with open(path, encoding='utf-8-sig', newline='') as f:
        return {r['generated'] for r in csv.DictReader(f)}


def append(path, cols, rows):
    new = not os.path.exists(path)
    with open(path, 'a', encoding='utf-8-sig' if new else 'utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        if new:
            w.writeheader()
        w.writerows(rows)


def rows_from(d):
    g = d.get('generated')
    # 前回の値を使い回した回(stale)は、記録では「読めなかった」として残す
    snow = [{**{k: r.get(k) for k in (('id', 'name') if r.get('stale') else SNOW_COLS)}, 'generated': g,
             'ok': bool(r.get('ok')) and not r.get('stale')} for r in d.get('resorts', []) + d.get('extra', [])]
    j = d.get('jma') or {}
    a = j.get('amedas') or {}
    days = (j.get('forecast') or {}).get('days') or []
    jr = {'generated': g, 'amedas_name': a.get('name'), 'amedas_time': a.get('time'),
          'amedas_temp_c': a.get('temp_c'), 'amedas_snow_cm': a.get('snow_cm'),
          'forecast_report': (j.get('forecast') or {}).get('report')}
    if days:
        jr['today_text'] = days[0].get('text'); jr['today_pop'] = days[0].get('pop')
    if len(days) > 1:
        jr['tomorrow_text'] = days[1].get('text'); jr['tomorrow_pop'] = days[1].get('pop')
    return g, snow, [jr]


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def add_changes(d):
    """アメダス3か所・パーク・道路を、前回から変わった分だけ書き足す。"""
    g = d.get('generated')
    amd_seen = {(r['code'], r['time']) for r in read(AMD)}
    rows = [{**a, 'generated': g} for a in (d.get('jma') or {}).get('amedas_all') or []
            if (a.get('code'), a.get('time')) not in amd_seen]
    if rows:
        append(AMD, AMD_COLS, rows)
    last_park = {}
    for r in read(PARK):
        last_park.setdefault(r['id'], {})[r['park']] = (r['status'], r['info'])
    last_road = {r['id']: r['road'] for r in read(ROAD)}
    prow, rrow = [], []
    for res in d.get('resorts', []) + d.get('extra', []):
        if not res.get('ok') or res.get('stale'):
            continue
        now = {p['park']: (p['status'], p['info']) for p in res.get('parks') or []}
        old = last_park.get(res['id'], {})
        for k, (st, info) in now.items():
            if old.get(k) != (st, info):
                prow.append({'generated': g, 'id': res['id'], 'name': res['name'], 'park': k, 'status': st, 'info': info})
        for k in old:
            if k not in now and old[k] != ('(掲載なし)', ''):
                prow.append({'generated': g, 'id': res['id'], 'name': res['name'], 'park': k, 'status': '(掲載なし)', 'info': ''})
        road = res.get('road') or ''
        if road and road != last_road.get(res['id']):
            rrow.append({'generated': g, 'id': res['id'], 'name': res['name'], 'road': road})
    if prow:
        append(PARK, PARK_COLS, prow)
    if rrow:
        append(ROAD, ROAD_COLS, rrow)
    return len(rows), len(prow), len(rrow)


def add(d, done_snow, done_jma):
    g, snow, jma = rows_from(d)
    if not g:
        return 0
    n = 0
    if g not in done_snow:
        append(SNOW, SNOW_COLS, snow); done_snow.add(g); n += 1
    if g not in done_jma:
        append(JMA, JMA_COLS, jma); done_jma.add(g)
    return n


def main():
    os.makedirs(DATA, exist_ok=True)
    done_snow, done_jma = seen_keys(SNOW), seen_keys(JMA)
    if len(sys.argv) > 1 and sys.argv[1] == '--backfill':
        revs = subprocess.run(['git', 'log', '--reverse', '--format=%H', '--', 'docs/snow.json'],
                              cwd=HERE, capture_output=True, text=True, check=True).stdout.split()
        n = 0
        for h in revs:
            try:
                raw = subprocess.run(['git', 'show', f'{h}:docs/snow.json'], cwd=HERE,
                                     capture_output=True, check=True).stdout.decode('utf-8')
                n += add(json.loads(raw), done_snow, done_jma)
            except Exception as e:
                print('skip', h[:7], e)
        print('backfilled', n)
    else:
        path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'docs', 'snow.json')
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        print('added', add(d, done_snow, done_jma), 'amedas/park/road', add_changes(d))


if __name__ == '__main__':
    main()
