"""オープン日の発表・変更・営業開始・休止の流れを data/open_history.csv に記録する。

scrape.py が作った docs/snow.json を前回の状態(data/open_state.json)と比べ、
変わったところだけを1行ずつ書き足す。見間違いを避けるため、同じ変化が2回続けて見えたときに記録する。

  python open_history.py docs/snow.json

記録の「理由」は、公式のお知らせの言葉からキーワードで自動で付けた短いラベル(要確認)。
公式の文章そのものは保存しない(このリポジトリは公開のため)。
手で確かめた経緯は「記録方法=手入力」で同じCSVに書く。
変化があったときは、GitHub Actions の出力 changed=1 と、Issue 用の本文 open_change.md を作る。
"""
import csv, json, os, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, 'data', 'open_history.csv')
STATE = os.path.join(HERE, 'data', 'open_state.json')
COLS = ['記録日時', 'スキー場ID', 'スキー場', 'できごと', '変更前', '変更後', '理由', '出典', '記録方法']

REASONS = [  # (お知らせに含まれる言葉, 付けるラベル)
    (('気温', '高温', '暖か'), '気温が高い'),
    (('降雨', '雨'), '雨'),
    (('積雪不足', '雪不足', '積雪の確保', '積雪が少'), '雪が足りない'),
    (('雪づくり', '造雪', '人工降雪', '降雪機'), '雪づくりを優先'),
    (('停電',), '停電'),
    (('不具合', '故障', 'トラブル'), '設備の不具合'),
    (('大雪', '倒木'), '大雪の影響'),
    (('整備',), 'ゲレンデ整備'),
    (('強風', '荒天', '悪天'), '悪天候'),
]


def reason_of(r):
    text = ((r.get('news') or {}).get('title') or '') + ' ' + (r.get('notice') or '')
    labels = [lab for words, lab in REASONS if any(w in text for w in words)]
    return ('・'.join(dict.fromkeys(labels)) + '(自動判定・要確認)') if labels else ''


def snap(r):
    return {'open': bool(r.get('open')), 'open_date': r.get('open_date') or '',
            'postponed': bool(r.get('open_postponed'))}


def events(old, new):
    """前回(old)と今回(new)の状態から、できごとを返す。"""
    ev = []
    if old['open'] != new['open']:
        if new['open']:
            ev.append(('営業開始' if not old.get('opened_once') else '営業再開', '', ''))
        else:
            ev.append(('営業なし(一時休止・終了の可能性)', '', ''))
    if new['postponed'] and not old['postponed']:
        ev.append(('延期(新しい日は未定)', old['open_date'], ''))
    elif old['open_date'] != new['open_date'] and not new['open']:
        a, b = old['open_date'], new['open_date']
        if a and b:
            ev.append(('延期' if b > a else '前倒し', a, b))
        elif b:
            ev.append(('オープン予定日の発表', a, b))
        elif a:
            ev.append(('オープン予定日の取り消し(未定に)', a, ''))
    return ev


MAP_URL = 'https://tokai-ski-snowboard.com/okumino-snow-map/'
NEWS = os.path.join(HERE, 'sns', 'news_queue.json')
WD = '月火水木金土日'


def mdw(iso):
    try:
        d = date.fromisoformat(iso)
    except Exception:
        return iso
    return f'{d.month}/{d.day}({WD[d.weekday()]})'


def news_post(x):
    """Threads用の短い速報(文章だけ)。オーナーが公式で確かめて OK したときだけ投稿される"""
    n, k, a, b = x['スキー場'], x['できごと'], x['変更前'], x['変更後']
    if k == '延期':
        head, msg = '【オープン延期】', f'{n}のオープン予定日が{mdw(a)}から{mdw(b)}に変わりました。'
    elif k.startswith('延期'):
        head, msg = '【オープン延期】', f'{n}のオープンは延期になりました。新しい日はまだ発表されていません。'
    elif k == '前倒し':
        head, msg = '【オープン前倒し】', f'{n}のオープン予定日が{mdw(a)}から{mdw(b)}に早まりました。'
    elif k == 'オープン予定日の発表':
        head, msg = '【オープン日の発表】', f'{n}のオープン予定日は{mdw(b)}です。'
    elif k.startswith('オープン予定日の取り消し'):
        head, msg = '【オープン日は未定に】', f'{n}のオープン予定日({mdw(a)})は取り消され、未定になりました。'
    else:
        return None   # 営業開始はオープンの投稿案(make_post.py)で出す。休止は見間違いが多いので出さない
    t = head + chr(10) + msg
    if x['出典']:
        t += chr(10) * 2 + '公式のお知らせ ' + x['出典']
    t += chr(10) * 2 + '奥美濃の積雪・営業状況まとめ ' + MAP_URL
    return {'kind': 'text', 'title': f"Threads速報:{n} {k}", 'caption': '', 'threads': t[:500], 'threads_only': True,
            'notes': [f"公式サイトで{n}の{k}を確かめる(自動で見つけた変化です)"]}


def main(path):
    snow = json.load(open(path, encoding='utf-8'))
    now = snow['generated']
    state = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    rows, first = [], not state
    for r in snow['resorts'] + snow.get('extra', []):
        if not r.get('ok') or r.get('stale'):
            continue
        rid, cur = r['id'], snap(r)
        st = state.get(rid)
        if st is None:          # 初めて見るスキー場は、今の状態を覚えるだけ
            state[rid] = dict(cur, opened_once=cur['open'])
            continue
        base = {k: st[k] for k in ('open', 'open_date', 'postponed')}
        if cur == base:
            st.pop('pending', None)
            continue
        if st.get('pending') != cur:   # 1回目は保留。次も同じなら記録する
            st['pending'] = cur
            continue
        for kind, a, b in events(st, cur):
            rows.append({'記録日時': now, 'スキー場ID': rid, 'スキー場': r['name'], 'できごと': kind,
                         '変更前': a, '変更後': b, '理由': reason_of(r) if any(w in kind for w in ('延期', '未定', '休止', '前倒し', '取り消し')) else '',
                         '出典': (r.get('news') or {}).get('url') or r.get('source') or '', '記録方法': '自動'})
        st.update(cur)
        st['opened_once'] = st.get('opened_once') or cur['open']
        st.pop('pending', None)
    json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if rows:
        new = not os.path.exists(CSV)
        with open(CSV, 'a', encoding='utf-8-sig' if new else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if new:
                w.writeheader()
            w.writerows(rows)
        lines = ['公式サイトの表示から、オープン日・営業状況の変化を見つけました。記事(オープン日一覧など)の更新が必要か確認してください。', '',
                 '| スキー場 | できごと | 変更前 | 変更後 | 理由(自動) |', '|---|---|---|---|---|']
        lines += [f"| {x['スキー場']} | {x['できごと']} | {x['変更前']} | {x['変更後']} | {x['理由']} |" for x in rows]
        lines += ['', '出典:'] + [f"- {x['スキー場']}:{x['出典']}" for x in rows]
        lines += ['', '記録:data/open_history.csv(理由は手で確かめて「手入力」の行で補ってください)']
        open(os.path.join(HERE, 'open_change.md'), 'w', encoding='utf-8').write('\n'.join(lines))
        news = [q for q in map(news_post, rows) if q]
        if news:
            json.dump(news, open(NEWS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if os.environ.get('GITHUB_OUTPUT'):
            open(os.environ['GITHUB_OUTPUT'], 'a').write('changed=1\n')
        print(f'{len(rows)}件を記録しました')
    else:
        print('変化なし' + ('(初回:状態を記録)' if first else ''))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'docs', 'snow.json'))
