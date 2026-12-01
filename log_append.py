"""snow.json の内容を、記録用のCSVに1回分ずつ書き足す。

使い方:
  python log_append.py docs/snow.json            # 最新の1回分を追記
  python log_append.py --backfill                # git の履歴から過去分をまとめて追記

出力(data/ の下、UTF-8 BOM付きでExcelでも開ける):
  snow_log.csv : スキー場ごとの積雪・天気・営業状況(更新1回につき8行)
  jma_log.csv  : 気象庁アメダス(長滝)の観測値と、その日の天気予報(更新1回につき1行)
"""
import csv, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
SNOW = os.path.join(DATA, 'snow_log.csv')
JMA = os.path.join(DATA, 'jma_log.csv')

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
    snow = [{**{k: r.get(k) for k in SNOW_COLS}, 'generated': g} for r in d.get('resorts', [])]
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
            print('added', add(json.load(f), done_snow, done_jma))


if __name__ == '__main__':
    main()
