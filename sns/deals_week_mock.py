"""毎週のお得情報リールのデザイン案(A〜D)を作る試作。
使い方: python sns/deals_week_mock.py 出力フォルダ
中身は data/deals.csv(2026-12-16確認)の 12/21〜12/27 を手で短くしたもの。
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "fonts")
W, H = 1080, 1920


def jp(size, weight="Bold"):
    f = ImageFont.truetype(os.path.join(FD, "NotoSansJP-VF.ttf"), size)
    f.set_variation_by_name(weight)
    return f


def num(size):
    return ImageFont.truetype(os.path.join(FD, "BarlowSemiCondensed-Bold.ttf"), size)


NAVY = (22, 40, 84)
INK = (30, 36, 52)
SUB = (96, 106, 128)
BG = (240, 244, 250)
KIND = {  # 濃い色, 薄い色
    "毎週": ((84, 72, 186), (232, 229, 250)),
    "この日だけ": ((226, 96, 24), (253, 234, 220)),
    "期間限定": ((22, 140, 96), (220, 243, 233)),
}
TAG = {"毎週": "毎週", "この日だけ": "この日", "期間限定": "期間"}
DAYS = [21, 22, 23, 24, 25, 26, 27]
WD = "月火水木金土日"
WDCOL = {5: (40, 100, 210), 6: (210, 50, 60)}

# (スキー場, 内容, 金額など, 種類, 日, 短い1行目, 短い2行目, まとめて出すときの添え書き)
ITEMS = [
    ("ウイング", "平日レディス", "女性3,500円", "毎週", [21, 22, 23, 24, 25], "女性", "3,500円", "平日は毎日"),
    ("ウイング", "オープニング", "大人1,000円引き", "期間限定", [21, 22, 23, 24], "大人", "1,000円引", "〜12/24"),
    ("鷲ヶ岳", "半額デー", "2,950円", "毎週", [22], "半額", "2,950円", "毎週火曜"),
    ("ウイング", "レンタル半額", "", "毎週", [22, 24], "レンタル", "半額", "毎週火・木"),
    ("奥伊吹", "イケメンDAY", "男性2,500円", "この日だけ", [22], "男性", "2,500円", ""),
    ("ダイナ", "半額デー", "2,950円", "毎週", [23], "半額", "2,950円", "毎週水曜"),
    ("ひるがの", "レディースデー", "女性リフト無料", "毎週", [24], "女性", "リフト無料", "毎週木曜"),
    ("奥伊吹", "コスプレパーティー", "", "この日だけ", [24], "コスプレ", "パーティー", ""),
    ("ホワイトピア", "半額デー", "2,800円", "毎週", [25], "半額", "2,800円", "毎週金曜"),
    ("奥伊吹", "米原駅からのバス", "無料", "この日だけ", [25], "バス", "無料", ""),
    ("ウイング", "こどもの日", "小学生以下1,500円", "期間限定", [26, 27], "こども", "1,500円", "〜1/3"),
    ("ウイング", "トワイライト", "18時まで", "毎週", [26], "〜18時", "営業", "毎週土曜"),
    ("鷲ヶ岳", "ナイター", "〜22:30", "毎週", [26, 27], "ナイター", "〜22:30", "毎週土日"),
    ("鷲ヶ岳", "雪ごいチャレンジ", "", "この日だけ", [26], "雪ごい", "チャレンジ", ""),
]
RESORT_ORDER = ["鷲ヶ岳", "ダイナ", "ホワイトピア", "ひるがの", "ウイング", "奥伊吹"]
RCOL = {"鷲ヶ岳": (123, 79, 214), "ダイナ": (15, 157, 138), "ホワイトピア": (217, 72, 143),
        "ひるがの": (224, 122, 16), "ウイング": (192, 57, 43), "奥伊吹": (138, 109, 31)}


# ---------- 天気(気象庁の週間天気予報をそのまま使う。自分で予想はしない) ----------
JMA_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/210000.json"   # 岐阜県
JMA_AREA = "210010"   # 美濃地方(郡上市を含む)


def jma_week():
    """{日(int): (天気コード, 降水確率%)}。今日は短期予報、明日以降は週間予報"""
    import json, urllib.request, datetime as dt
    D = json.load(urllib.request.urlopen(urllib.request.Request(JMA_URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
    out = {}
    ts = D[1]["timeSeries"][0]
    a = next(x for x in ts["areas"] if x["area"]["code"] == JMA_AREA)
    for t, c, pp in zip(ts["timeDefines"], a["weatherCodes"], a["pops"]):
        out[dt.date.fromisoformat(t[:10])] = (c, pp)
    t0 = D[0]["timeSeries"][0]
    a0 = next(x for x in t0["areas"] if x["area"]["code"] == JMA_AREA)
    pops = next(x for x in D[0]["timeSeries"][1]["areas"] if x["area"]["code"] == JMA_AREA)["pops"]
    today = dt.date.fromisoformat(t0["timeDefines"][0][:10])
    pt = [int(p) for tdef, p in zip(D[0]["timeSeries"][1]["timeDefines"], pops) if tdef[:10] == today.isoformat() and p != ""]
    out.setdefault(today, (a0["weatherCodes"][0], str(max(pt)) if pt else ""))
    for k, (c, pp) in list(out.items()):
        if not pp and k in out and k != today:
            pass
    return out


def wx_kind(code):
    """天気コード → (主な天気, 時々・のちの天気 または None)。種類は sun/cloud/rain/snow"""
    c = int(code)
    main = {1: "sun", 2: "cloud", 3: "rain", 4: "snow"}.get(c // 100, "cloud")
    r = c % 100
    sub = None
    if r:
        if main == "sun": sub = {1: "cloud", 2: "rain", 3: "rain", 4: "snow", 5: "snow"}.get(r % 10 if r < 10 else 0)
        if main == "cloud": sub = {1: "sun", 2: "rain", 3: "rain", 4: "snow", 5: "snow", 6: "snow", 7: "snow", 8: "rain"}.get(r)
        if main == "rain": sub = {1: "sun", 2: None, 3: "snow", 4: "snow", 9: "snow", 11: "sun", 13: "cloud", 14: "snow"}.get(r)
        if main == "snow": sub = {1: "sun", 2: "cloud", 3: "rain", 11: "sun", 13: "cloud", 14: "rain"}.get(r)
        if sub is None and main == "sun" and r >= 10: sub = {10: "cloud", 11: "cloud", 12: "rain", 13: "rain", 14: "rain", 15: "snow", 16: "snow"}.get(r)
    return main, sub


def wx_icon(d, cx, cy, kind, r):
    if kind == "sun":
        import math
        for k in range(8):
            a = k * math.pi / 4
            d.line([cx + math.cos(a) * r * 0.75, cy + math.sin(a) * r * 0.75, cx + math.cos(a) * r, cy + math.sin(a) * r],
                   fill=(245, 150, 30), width=max(2, int(r / 7)))
        d.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], fill=(250, 170, 40))
    elif kind == "cloud":
        g = (150, 160, 178)
        d.ellipse([cx - r * 0.95, cy - r * 0.15, cx - r * 0.15, cy + r * 0.6], fill=g)
        d.ellipse([cx - r * 0.55, cy - r * 0.65, cx + r * 0.35, cy + r * 0.3], fill=g)
        d.ellipse([cx - r * 0.05, cy - r * 0.35, cx + r * 0.95, cy + r * 0.6], fill=g)
        d.rectangle([cx - r * 0.6, cy + r * 0.1, cx + r * 0.6, cy + r * 0.6], fill=g)
    elif kind == "rain":
        b = (40, 120, 220)
        d.pieslice([cx - r, cy - r * 0.9, cx + r, cy + r * 0.9], 180, 360, fill=b)
        d.line([cx, cy, cx, cy + r * 0.75], fill=b, width=max(2, int(r / 7)))
        d.arc([cx - r * 0.3, cy + r * 0.5, cx + r * 0.05, cy + r * 0.95], 0, 180, fill=b, width=max(2, int(r / 7)))
    elif kind == "snow":
        import math
        b = (60, 150, 230)
        for k in range(3):
            a = k * math.pi / 3 + math.pi / 2
            d.line([cx - math.cos(a) * r * 0.9, cy - math.sin(a) * r * 0.9, cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.9],
                   fill=b, width=max(2, int(r / 6)))
        d.ellipse([cx - r * 0.2, cy - r * 0.2, cx + r * 0.2, cy + r * 0.2], fill=b)


def draw_wx(d, cx, cy, code, r=22):
    main, sub = wx_kind(code)
    wx_icon(d, cx, cy, main, r)
    if sub:
        d.ellipse([cx + r * 0.25, cy + r * 0.25, cx + r * 1.25, cy + r * 1.25], fill=(255, 255, 255))
        wx_icon(d, cx + r * 0.75, cy + r * 0.75, sub, r * 0.45)


def tw(d, s, f):
    return d.textlength(s, font=f)


def header(d, name, sub="12/21(月)〜12/27(日)"):
    d.rectangle([0, 0, W, 300], fill=NAVY)
    d.text((60, 70), "奥美濃・奥伊吹", font=jp(40), fill=(200, 214, 240))
    d.text((60, 120), "今週のお得とイベント", font=jp(78, "Black"), fill=(255, 255, 255))
    d.text((60, 222), sub, font=jp(38), fill=(255, 214, 120))
    f = jp(26)
    wl = tw(d, name, f) + 40
    d.rounded_rectangle([W - 40 - wl, 40, W - 40, 84], 22, fill=(255, 255, 255))
    d.text((W - 40 - wl / 2, 62), name, font=f, fill=NAVY, anchor="mm")


def legend(d, y, x=60):
    f = jp(30)
    for k in ["毎週", "この日だけ", "期間限定"]:
        dark, light = KIND[k]
        d.rounded_rectangle([x, y, x + 30, y + 30], 8, fill=dark)
        d.text((x + 42, y + 15), k, font=f, fill=INK, anchor="lm")
        x += 42 + tw(d, k, f) + 50


def footer(d, wx=False):
    f = jp(24, "Medium")
    s = "各スキー場の公式サイト(12/16確認)から。変わることがあります"
    if wx:
        s = "天気は気象庁の週間天気予報(岐阜県美濃地方)、数字は降水確率"
        d.text((60, H - 156), s, font=f, fill=SUB, anchor="lm")
        s = "お得は各スキー場の公式サイト(12/16確認)から。変わることがあります"
    d.text((60, H - 120), s, font=f, fill=SUB, anchor="lm")
    d.text((60, H - 66), "@tokai_ski_snowboard", font=num(40), fill=NAVY, anchor="lm")


def day_label(d, x, y, day, f1, f2, center=False):
    i = DAYS.index(day)
    col = WDCOL.get(i, INK)
    a = "mm" if center else "lm"
    d.text((x, y), f"12/{day}", font=f1, fill=col, anchor=a)
    return col


# ---------- 案A:日を縦に、項目はチップで横に流す(毎日すべて出す) ----------
def design_a():
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "案A"); legend(d, 330)
    f = jp(29); fb = jp(29, "Black")
    y = 400
    long = [it for it in ITEMS if it[7] in ("平日は毎日", "〜12/24")]
    h = len(long) * 62 + 76
    d.rounded_rectangle([40, y, W - 40, y + h], 20, fill=(255, 255, 255))
    d.text((70, y + 36), "今週ずっと", font=jp(30, "Black"), fill=NAVY, anchor="lm")
    for k, it in enumerate(long):
        yy = y + 62 + k * 62
        dark, light = KIND[it[3]]
        s1 = it[0] + " "; s2 = it[1] + " " + it[2] + "(" + it[7] + ")"
        wch = 24 + tw(d, s1, fb) + tw(d, s2, f) + 20
        d.rounded_rectangle([70, yy, 70 + wch, yy + 52], 14, fill=light)
        d.rounded_rectangle([70, yy, 80, yy + 52], 5, fill=dark)
        d.text((94, yy + 26), s1, font=fb, fill=dark, anchor="lm")
        d.text((94 + tw(d, s1, fb), yy + 26), s2, font=f, fill=INK, anchor="lm")
    y += h + 14
    for i, day in enumerate(DAYS):
        its = [it for it in ITEMS if day in it[4] and it not in long]
        # チップの配置を先に計算
        x0, x1 = 230, W - 50
        x, rows, cur = x0, [], []
        for it in its:
            s1, s2 = it[0] + " ", it[1] + (" " + it[2] if it[2] else "")
            wch = 24 + tw(d, s1, fb) + tw(d, s2, f) + 20
            if cur and x + wch > x1:
                rows.append(cur); cur = []; x = x0
            cur.append((x, wch, it, s1, s2)); x += wch + 12
        if cur: rows.append(cur)
        h = max(96, max(1, len(rows)) * 64 + 24)
        d.rounded_rectangle([40, y, W - 40, y + h], 20, fill=(255, 255, 255))
        col = WDCOL.get(i, INK)
        d.text((70, y + 42), f"12/{day}", font=num(46), fill=col, anchor="lm")
        d.text((70, y + 80), WD[i] + "曜", font=jp(26, "Black"), fill=col, anchor="lm")
        if not rows:
            d.text((230, y + h / 2), "上の「今週ずっと」だけ", font=jp(28, "Medium"), fill=SUB, anchor="lm")
        for r, row in enumerate(rows):
            yy = y + 14 + r * 64
            for x, wch, it, s1, s2 in row:
                dark, light = KIND[it[3]]
                d.rounded_rectangle([x, yy, x + wch, yy + 52], 14, fill=light)
                d.rounded_rectangle([x, yy, x + 10, yy + 52], 5, fill=dark)
                d.text((x + 24, yy + 26), s1, font=fb, fill=dark, anchor="lm")
                d.text((x + 24 + tw(d, s1, fb), yy + 26), s2, font=f, fill=INK, anchor="lm")
        y += h + 12
    footer(d)
    return im


# ---------- 案B:日を横に7列(カレンダー)、続くものは横の帯 ----------
def design_b():
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "案B"); legend(d, 330)
    X0, X1 = 40, W - 40
    cw = (X1 - X0) / 7
    y0 = 400
    d.rounded_rectangle([X0, y0, X1, H - 170], 20, fill=(255, 255, 255))
    for i, day in enumerate(DAYS):
        cx = X0 + cw * i + cw / 2
        col = WDCOL.get(i, INK)
        if i in (5, 6):
            d.rectangle([X0 + cw * i, y0 + 10, X0 + cw * (i + 1), H - 180], fill=(246, 248, 253))
        d.text((cx, y0 + 50), str(day), font=num(56), fill=col, anchor="mm")
        d.text((cx, y0 + 100), WD[i], font=jp(30, "Black"), fill=col, anchor="mm")
        if i:
            d.line([X0 + cw * i, y0 + 20, X0 + cw * i, H - 190], fill=(226, 230, 240), width=2)
    # 2日以上続くものは帯にする(重ならないように段を割り当て)
    multi = [it for it in ITEMS if len(it[4]) > 1 and it[4] == list(range(it[4][0], it[4][-1] + 1))]
    single = [it for it in ITEMS if it not in multi]
    lanes = []
    for it in multi:
        for ln in lanes:
            if all(o[4][-1] < it[4][0] or o[4][0] > it[4][-1] for o in ln):
                ln.append(it); break
        else:
            lanes.append([it])
    y = y0 + 140
    f = jp(26); fb = jp(26, "Black")
    for ln in lanes:
        for it in ln:
            a, b = DAYS.index(it[4][0]), DAYS.index(it[4][-1])
            dark, light = KIND[it[3]]
            xa, xb = X0 + cw * a + 6, X0 + cw * (b + 1) - 6
            d.rounded_rectangle([xa, y, xb, y + 76], 14, fill=light)
            d.rounded_rectangle([xa, y, xa + 10, y + 76], 5, fill=dark)
            t1 = it[0]; t2 = it[1] + " " + it[2] if (b - a) >= 3 else it[5] + " " + it[6]
            d.text((xa + 22, y + 22), t1, font=fb, fill=dark, anchor="lm")
            d.text((xa + 22, y + 54), t2, font=f, fill=INK, anchor="lm")
        y += 88
    # 1日ずつのもの:日の列に縦に積む
    ys = {day: y + 6 for day in DAYS}
    for it in single:
        for day in it[4]:
            i = DAYS.index(day)
            dark, light = KIND[it[3]]
            xa, xb = X0 + cw * i + 6, X0 + cw * (i + 1) - 6
            yy = ys[day]
            d.rounded_rectangle([xa, yy, xb, yy + 150], 14, fill=light)
            d.rounded_rectangle([xa, yy, xb, yy + 10], 5, fill=dark)
            cx = (xa + xb) / 2
            rn = it[0] if len(it[0]) <= 4 else it[0][:3] + "…" if False else it[0]
            fr = jp(24, "Black") if tw(d, rn, jp(24, "Black")) < xb - xa - 8 else jp(19, "Black")
            d.text((cx, yy + 42), rn, font=fr, fill=dark, anchor="mm")
            for k, s in enumerate([it[5], it[6]]):
                fs = jp(24) if tw(d, s, jp(24)) < xb - xa - 8 else jp(19)
                d.text((cx, yy + 82 + k * 34), s, font=fs, fill=INK, anchor="mm")
            ys[day] = yy + 162
    footer(d)
    return im


# ---------- 案C:日を縦に、1行1件。続くものは最初の日に1回だけ ----------
def design_c(wx=None):
    import datetime as dt
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "案C" if wx is None else "案C+天気"); legend(d, 330)
    groups = [[21], [22], [23], [24], [25], [26, 27]]
    shown = set()
    f = jp(30); fb = jp(30, "Black"); ft = jp(24, "Black"); fn = jp(23)
    y = 400
    for days in groups:
        its = []
        for it in ITEMS:
            if any(dd in it[4] for dd in days) and (it[1], it[0]) not in shown:
                its.append(it)
                if it[7] and len(it[4]) > 1 and it[3] != "毎週" or it[7] == "平日は毎日":
                    shown.add((it[1], it[0]))
        h = max(110 * len(days), len(its) * 70 + 22)
        d.rounded_rectangle([40, y, W - 40, y + h], 20, fill=(255, 255, 255))
        for j, day in enumerate(days):
            i = DAYS.index(day); col = WDCOL.get(i, INK); yb = y + j * 104
            d.text((66, yb + 40), f"12/{day}", font=num(46), fill=col, anchor="lm")
            d.text((66, yb + 82), WD[i] + "曜", font=jp(24, "Black"), fill=col, anchor="lm")
            if wx is not None:
                w = wx.get(dt.date(2026, 12, day))
                if w:
                    draw_wx(d, 208, yb + 38, w[0], 25)
                    if w[1]:
                        d.text((212, yb + 86), w[1] + "%", font=num(30), fill=(40, 120, 220), anchor="mm")
                else:
                    d.text((210, yb + 56), "予報\nまだ", font=jp(20), fill=SUB, anchor="mm", align="center")
        for k, it in enumerate(its):
            yy = y + 11 + k * 70
            dark, light = KIND[it[3]]
            x = 258
            d.rounded_rectangle([x, yy + 10, x + 92, yy + 58], 24, fill=dark)
            d.text((x + 46, yy + 34), TAG[it[3]], font=ft, fill=(255, 255, 255), anchor="mm")
            x += 106
            d.text((x, yy + 34), it[0], font=fb, fill=INK, anchor="lm")
            x += tw(d, it[0], fb) + 12
            s = it[1] + (" " + it[2] if it[2] else "")
            d.text((x, yy + 34), s, font=f, fill=INK, anchor="lm")
            x += tw(d, s, f) + 10
            note = it[7] if it[7] and (len(it[4]) > 1 and it[3] != "毎週" or it[7] == "平日は毎日") else ""
            if note:
                d.text((x, yy + 36), note, font=fn, fill=dark, anchor="lm")
            if k:
                d.line([258, yy, W - 70, yy], fill=(232, 235, 242), width=2)
        y += h + 14
    footer(d, wx is not None)
    return im


# ---------- 案D:縦にスキー場、横に日(表)。続くものは横の帯 ----------
def design_d():
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "案D"); legend(d, 330)
    X0, LX = 40, 200
    cw = (W - 40 - LX) / 7
    y = 400
    d.rounded_rectangle([X0, y, W - 40, H - 170], 20, fill=(255, 255, 255))
    for i, day in enumerate(DAYS):
        cx = LX + cw * i + cw / 2
        col = WDCOL.get(i, INK)
        d.text((cx, y + 44), str(day), font=num(50), fill=col, anchor="mm")
        d.text((cx, y + 90), WD[i], font=jp(28, "Black"), fill=col, anchor="mm")
    y += 125
    f = jp(24); fb = jp(25, "Black")
    for r in RESORT_ORDER:
        its = [it for it in ITEMS if it[0] == r]
        lanes = []
        for it in its:
            span = (it[4][0], it[4][-1])
            for ln in lanes:
                if all(o[4][-1] < span[0] or o[4][0] > span[1] for o in ln):
                    ln.append(it); break
            else:
                lanes.append([it])
        h = len(lanes) * 104 + 24
        d.line([X0 + 20, y, W - 60, y], fill=(226, 230, 240), width=2)
        d.rounded_rectangle([X0 + 20, y + 22, X0 + 30, y + h - 22], 5, fill=RCOL[r])
        fr = jp(30, "Black") if len(r) <= 4 else jp(24, "Black")
        d.text((X0 + 44, y + h / 2), r, font=fr, fill=INK, anchor="lm")
        for k, ln in enumerate(lanes):
            yy = y + 14 + k * 104
            for it in ln:
                dark, light = KIND[it[3]]
                # 毎週で離れた日(火・木)は1日ずつ描く
                spans = [[it[4][0], it[4][0]]]
                for dd in it[4][1:]:
                    if dd == spans[-1][1] + 1: spans[-1][1] = dd
                    else: spans.append([dd, dd])
                for a, b in spans:
                    ia, ib = DAYS.index(a), DAYS.index(b)
                    xa, xb = LX + cw * ia + 4, LX + cw * (ib + 1) - 4
                    d.rounded_rectangle([xa, yy, xb, yy + 92], 12, fill=light)
                    d.rounded_rectangle([xa, yy, xa + 8, yy + 92], 4, fill=dark)
                    cx = (xa + 8 + xb) / 2
                    if ib - ia >= 2:
                        d.text((cx, yy + 30), it[1], font=fb, fill=dark, anchor="mm")
                        d.text((cx, yy + 64), it[2] or it[6], font=f, fill=INK, anchor="mm")
                    else:
                        for kk, s in enumerate([it[5], it[6]]):
                            ff = (fb if kk == 0 else f)
                            if tw(d, s, ff) > xb - xa - 12: ff = jp(18, "Black" if kk == 0 else "Bold")
                            d.text((cx, yy + 30 + kk * 34), s, font=ff, fill=dark if kk == 0 else INK, anchor="mm")
        y += h
    footer(d)
    return im


if __name__ == "__main__":
    out = next((a for a in sys.argv[1:] if not a.startswith("--")), ".")
    os.makedirs(out, exist_ok=True)
    if "--wx" in sys.argv:
        im = design_c(jma_week()); p = os.path.join(out, "deals_week_C_wx.png"); im.save(p); print(p); sys.exit()
    ims = []
    for n, fn in zip("ABCD", [design_a, design_b, design_c, design_d]):
        im = fn(); p = os.path.join(out, f"deals_week_{n}.png"); im.save(p); ims.append(im); print(p)
    sheet = Image.new("RGB", (W * 4 + 60, H), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * (W + 20), 0))
    sheet.resize((sheet.width // 2, H // 2)).save(os.path.join(out, "deals_week_sheet.png"))
