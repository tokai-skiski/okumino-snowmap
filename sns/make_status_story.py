"""毎朝のストーリーズの2枚目「オープン状況」(1080x1920)。
奥美濃8か所+奥伊吹の営業期間・オープン(再開)予定日・延期の経緯・今日の線を描く。
ブログの docs/stats/open_status.html と同じ考え方(snow.json と data/open_history.csv から作る)。
9か所すべてが営業中になったら作らない(2026-12-15 オーナー了承:全部オープンするまでの期間だけ自動投稿)。"""
import csv
import os
import re
from datetime import date, timedelta

from make_post import Canvas, jp, num, INK, SUB, ROOT, S

ORDER = ["washi", "whitepia", "dyna", "swp", "wing", "takasu", "meiho", "hirugano", "okuibuki"]
SHORT = {"takasu": "高鷲", "dyna": "ダイナ", "washi": "鷲ヶ岳", "hirugano": "ひるがの", "whitepia": "ホワイトピア",
         "meiho": "めいほう", "wing": "ウイング", "swp": "白鳥高原", "okuibuki": "奥伊吹"}
WD = "月火水木金土日"
BLUE, PALE, ORANGE, RED, GRAY, TODAY = (20, 95, 200), (143, 166, 200), (255, 90, 60), (210, 60, 30), (150, 160, 180), (224, 36, 94)


def d_of(s):
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s or "")
    return date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def rows(data, today):
    path = os.path.join(ROOT, "data", "open_history.csv")
    H = [r for r in csv.reader(open(path, encoding="utf-8-sig"))][1:] if os.path.exists(path) else []
    allr = {r["id"]: r for r in data["resorts"] + (data.get("extra") or [])}
    out = []
    for rid in ORDER:
        x = allr.get(rid)
        if not x or not x.get("ok"):
            continue
        h = [r for r in H if len(r) >= 6 and r[1] == rid]
        opens = [d for d in (d_of(r[5]) for r in h if r[3] == "営業開始") if d]
        pre = []
        for r in h:
            if re.search("プレオープン|限定営業", r[3]):
                m = re.search(r"(\d+)/(\d+)(?:・(\d+))?", r[3])
                if m:
                    y = today.year - (1 if int(m.group(1)) > today.month + 1 else 0)
                    pre.append(date(y, int(m.group(1)), int(m.group(2))))
                    if m.group(3):
                        pre.append(date(y, int(m.group(1)), int(m.group(3))))
        pauses = [d for d in (d_of(r[0]) for r in h if r[3] == "一時休止") if d]
        first = opens[0] if opens else None
        target = d_of(x.get("open_date"))
        plans = []
        for r in h:
            if re.search("発表|確認|延期|再開日|一時休止", r[3]):
                for v in (r[4], r[5]):
                    d = d_of(v)
                    if d and d not in opens and d not in plans:
                        plans.append(d)
        st = "open" if x["open"] else ("closed" if first and first <= today else "plan")
        cur = None if st == "open" else (target if target and target >= today else None)
        old = [p for p in plans if p != cur and not (st == "open" and p == first) and (p < cur if cur else (p < first if first else True))]
        out.append(dict(id=rid, short=SHORT[rid], region=x.get("region"), st=st, first=first or (target if x["open"] else None),
                        pre=pre, pause=pauses[-1] if pauses else None, cur=cur, old=old,
                        after=bool(re.search("以降|頃|ごろ", x.get("notice") or "")) and not x["open"],
                        lifts=(x.get("lifts_open"), x.get("lifts_total"))))
    return out


def needed(data, today):
    """9か所すべてが営業中なら、もう出さない。"""
    rs = rows(data, today)
    return bool(rs) and any(r["st"] != "open" for r in rs)


def make_status_story(data, today, path):
    R = rows(data, today)
    c = Canvas(1080, 1920, "story")
    c.chip(56, 60, "オープンまでの流れ")
    c.date_block(56, 300, today)
    c.text((60, 318), "奥美濃・奥伊吹のオープン状況", jp(66, "Black"), (255, 255, 255))
    top, bot = 450, 1720
    c.card((40, top, 1040, bot))
    # 凡例
    y = top + 44
    x = 76
    c.d.rounded_rectangle(c.p(x, y - 10, x + 40, y + 10), 6 * S, fill=BLUE); x += 52
    c.text((x, y), "営業期間", jp(24, "Bold"), INK, "lm"); x += c.tw("営業期間", jp(24, "Bold")) + 28
    c.d.ellipse(c.p(x, y - 13, x + 26, y + 13), outline=ORANGE, width=5 * S); x += 36
    c.text((x, y), "オープン予定", jp(24, "Bold"), INK, "lm"); x += c.tw("オープン予定", jp(24, "Bold")) + 28
    c.d.ellipse(c.p(x, y - 11, x + 22, y + 11), outline=GRAY, width=3 * S); x += 32
    c.text((x, y), "延期前の予定", jp(24, "Bold"), INK, "lm"); x += c.tw("延期前の予定", jp(24, "Bold")) + 28
    c.d.rectangle(c.p(x, y - 14, x + 5, y + 14), fill=TODAY); x += 14
    c.text((x, y), "今日", jp(24, "Bold"), INK, "lm")
    # 期間と座標
    D0 = date(today.year if today.month >= 6 else today.year - 1, 11, 10)
    D1 = max(date(D0.year, 12, 31), today + timedelta(days=21), *[r["cur"] + timedelta(days=5) for r in R if r["cur"]])
    PX0, PX1 = 230, 700
    X = lambda d: PX0 + (PX1 - PX0) * (d - D0).days / (D1 - D0).days
    ax = top + 150
    gap = 30 if any(r["region"] for r in R) else 0
    RH = (bot - 40 - ax - 14 - gap) / max(1, len(R))
    ex = next((i for i, r in enumerate(R) if r["region"]), None)
    RY = lambda i: ax + 14 + i * RH + (gap if ex is not None and i >= ex else 0)
    yb = RY(len(R) - 1) + RH
    for i in range(len(R)):
        if i % 2 == 0:
            c.d.rectangle(c.p(60, RY(i), 1020, RY(i) + RH), fill=(244, 247, 251))
    d = D0
    while d <= D1:
        xx = X(d)
        if d.day == 1:
            c.d.line(c.p(xx, ax - 40, xx, yb), fill=(170, 184, 204), width=2 * S)
            c.text((xx + 6, ax - 44), f"{d.month}月", jp(26, "Black"), INK, "ls")
        if d.day in (1, 8, 15, 22):
            if d.day != 1:
                c.d.line(c.p(xx, ax - 6, xx, yb), fill=(226, 231, 239), width=1 * S)
            c.text((xx, ax - 10), str(d.day), num(24), SUB, "ms")
        d += timedelta(days=1)
    c.text((PX0 + 4, ax - 44), f"{D0.month}月", jp(26, "Black"), INK, "ls")
    if ex is not None:
        yy = RY(ex) - gap / 2
        xs = 60
        while xs < 1020:
            c.d.line(c.p(xs, yy, min(xs + 12, 1020), yy), fill=(170, 184, 204), width=2 * S)
            xs += 22
    xt = X(today) + (PX1 - PX0) / (D1 - D0).days / 2
    c.d.line(c.p(xt, ax - 6, xt, yb), fill=TODAY, width=4 * S)
    for i, r in enumerate(R):
        yc = RY(i) + RH / 2
        c.text((76, yc - (12 if r["region"] else 0)), r["short"], jp(36, "Black"), INK, "lm")
        if r["region"]:
            c.text((76, yc + 26), r["region"], jp(22, "Bold"), SUB, "lm")
        for p in r["pre"]:
            c.d.rounded_rectangle(c.p(X(p), yc - 9, max(X(p) + 5, X(p + timedelta(days=1)) - 2), yc + 9), 3 * S, fill=BLUE + (110,))
        if r["first"]:
            end = today + timedelta(days=1) if r["st"] == "open" else (r["pause"] if r["pause"] and r["pause"] > r["first"] else r["first"] + timedelta(days=1))
            c.d.rounded_rectangle(c.p(X(r["first"]), yc - 13, max(X(r["first"]) + 8, X(end)), yc + 13), 7 * S, fill=BLUE if r["st"] == "open" else PALE)
        to = r["cur"] or (r["first"] if r["st"] == "open" else None)
        if r["old"] and to:
            x0, x1 = X(r["old"][0]) + 10, X(to) - 16
            xs = x0
            while xs < x1:
                c.d.line(c.p(xs, yc, min(xs + 6, x1), yc), fill=GRAY, width=2 * S)
                xs += 11
            c.d.line(c.p(x1 - 8, yc - 7, x1, yc, x1 - 8, yc + 7), fill=GRAY, width=2 * S)
        for p in r["old"]:
            c.d.ellipse(c.p(X(p) - 10, yc - 10, X(p) + 10, yc + 10), fill=(255, 255, 255), outline=GRAY, width=3 * S)
        if r["cur"]:
            c.d.ellipse(c.p(X(r["cur"]) - 14, yc - 14, X(r["cur"]) + 14, yc + 14), fill=(255, 255, 255), outline=ORANGE, width=6 * S)
        # 右の説明
        md = lambda d: f"{d.month}/{d.day}({WD[d.weekday()]})"
        if r["st"] == "open":
            a, col = "営業中", BLUE
            b = f"リフト{r['lifts'][0]}/{r['lifts'][1]}" if r["lifts"][1] else ""
        elif r["st"] == "closed":
            a, col = "一時クローズ", (100, 110, 130)
            b = f"{md(r['cur'])}再開予定" if r["cur"] else "再開日は未定"
        else:
            a, col = (f"{md(r['cur'])}{'〜' if r['after'] else ''}" if r["cur"] else "オープン日未定"), RED
            b = f"延期{len(r['old'])}回(当初{r['old'][0].month}/{r['old'][0].day})" if r["old"] else "オープン予定"
        c.text((726, yc - (16 if b else 0)), a, jp(30, "Black"), col, "lm")
        if b:
            c.text((726, yc + 24), b, jp(23, "Bold"), SUB, "lm")
    upd = max((r.get("fetched") or "") for r in data["resorts"])
    c.text((540, bot + 30), f"各スキー場の公式サイトの発表から作成({upd[5:].replace('-', '/')}に取得)", jp(23, "Medium"), (70, 80, 100), "mm")
    c.card((220, 1792, 860, 1860), r=34)
    c.text((540, 1826), "詳しくは プロフィールのリンクから", jp(30, "Black"), c.t[4], "mm")
    c.save(path)
