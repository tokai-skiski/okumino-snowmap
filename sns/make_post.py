"""Instagram投稿の画像と本文を、公式の実データ(docs/snow.json と data/snow_log.csv)から作る。

作るもの(docs/sns/ に保存。GitHub Pagesで公開され、InstagramのAPIはそのURLから画像を取りに来る)
- 毎朝:ストーリーズ「今日の奥美濃」(1080x1920)
- 起きたときだけ:フィード「オープン」(スキー場が営業を始めた)、フィード「新雪」(まとまった雪)
混雑予想は載せない(予測の精度を確かめるまで。2026-12-06 オーナー決定)。
画像はすべて自作の図形と文字だけ(写真・他者の素材は使わない)。

使い方: python sns/make_post.py  → 作ったものの一覧を sns/queue.json に書く
"""
import csv
import json, re
import math
import os
import random
import sys
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "sns", "fonts")
OUT_DIR = os.path.join(ROOT, "docs", "sns")
STATE = os.path.join(ROOT, "sns", "state.json")
QUEUE = os.path.join(ROOT, "sns", "queue.json")
PAGES = "https://tokai-skiski.github.io/okumino-snowmap/sns/"
JST = timezone(timedelta(hours=9))

S = 2
HANDLE = "@tokai_ski_snowboard"
SHORT = {"takasu": "高鷲", "dyna": "ダイナ", "washi": "鷲ヶ岳", "hirugano": "ひるがの", "whitepia": "ホワイトピア",
         "meiho": "めいほう", "wing": "ウイング", "swp": "白鳥高原", "okuibuki": "奥伊吹"}
TAG = {"takasu": "高鷲スノーパーク", "dyna": "ダイナランド", "washi": "鷲ヶ岳スキー場", "hirugano": "ひるがの高原スキー場",
       "whitepia": "ホワイトピアたかす", "meiho": "めいほうスキー場", "wing": "ウイングヒルズ白鳥リゾート", "swp": "スノーウェーブパーク白鳥高原", "okuibuki": "グランスノー奥伊吹"}
HOLIDAYS = {"2027-01-01", "2027-01-11", "2027-02-11", "2027-02-23", "2027-03-21", "2027-03-22"}
WD = "月火水木金土日"
INK, SUB = (30, 36, 48), (104, 112, 128)
THEMES = {
    "story": ((20, 44, 92), (78, 140, 214), (190, 214, 240), (236, 244, 252), (30, 80, 170)),
    "snow": ((34, 92, 196), (132, 196, 245), (205, 228, 250), (245, 250, 255), (30, 96, 200)),
    "open": ((22, 132, 110), (120, 214, 170), (206, 240, 224), (240, 252, 246), (20, 130, 96)),
}
# 公式のゲレンデ情報が「動いているリフト・コースだけ」を載せるスキー場。総数が分からないので「○本」とだけ出す
OPEN_ONLY = set()  # 鷲ヶ岳は2026-12-06から総数をコースマップで補うので空
NEW_SNOW_CM = 10      # アメダスの24時間降雪がこれ以上なら「新雪」
MAX_GAIN = 60         # 24時間でこれより多く増えたら、表示の切り替わりなどの誤りとみなす
NEW_SNOW_RESORT = 15  # またはスキー場の積雪が24時間でこれ以上増えたら


def jp(size, weight="Bold"):
    f = ImageFont.truetype(os.path.join(FONT_DIR, "NotoSansJP-VF.ttf"), size * S)
    f.set_variation_by_name(weight)
    return f


def num(size):
    return ImageFont.truetype(os.path.join(FONT_DIR, "BarlowSemiCondensed-Bold.ttf"), size * S)


class Canvas:
    def __init__(self, w, h, theme):
        self.w, self.h, self.t = w, h, THEMES[theme]
        self.im = Image.new("RGB", (w * S, h * S))
        self.d = ImageDraw.Draw(self.im, "RGBA")
        self._bg()

    def p(self, *v):
        return [x * S for x in v]

    def _bg(self):
        top, bot, far, near, _ = self.t
        W, H = self.w * S, self.h * S
        for y in range(H):
            k = y / H
            self.d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))
        rnd = random.Random(7)
        for _ in range(38):
            x, y, r = rnd.uniform(0, W), rnd.uniform(0, H * 0.75), rnd.uniform(6, 18) * S
            a = rnd.randint(40, 110)
            for k in range(6):
                ang = math.pi / 3 * k
                self.d.line([(x, y), (x + r * math.cos(ang), y + r * math.sin(ang))], fill=(255, 255, 255, a), width=max(2, int(r / 6)))

        def ridge(base, amp, seed, col):
            r = random.Random(seed)
            pts, x, y = [(0, H)], 0, base
            while x <= W:
                y = max(base - amp, min(base + amp * 0.3, y + r.uniform(-amp * 0.35, amp * 0.35)))
                pts.append((x, y))
                x += W / r.randint(6, 9)
            pts += [(W, base), (W, H)]
            self.d.polygon(pts, fill=col)
        ridge(H * 0.80, H * 0.10, 3, far + (255,))
        ridge(H * 0.88, H * 0.06, 11, near + (255,))

    def card(self, box, r=36):
        x0, y0, x1, y1 = self.p(*box)
        sh = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 8 * S, x1, y1 + 8 * S), r * S, fill=(10, 30, 60, 50))
        sh = sh.filter(ImageFilter.GaussianBlur(14 * S))
        self.im.paste(sh, (0, 0), sh)
        self.d = ImageDraw.Draw(self.im, "RGBA")
        self.d.rounded_rectangle((x0, y0, x1, y1), r * S, fill=(255, 255, 255, 250))

    def text(self, xy, s, font, fill=INK, anchor="la"):
        self.d.text(self.p(*xy), s, font=font, fill=fill, anchor=anchor)

    def tw(self, s, font):
        return self.d.textlength(s, font=font) / S

    def pill(self, box, fill):
        self.d.rounded_rectangle(self.p(*box), (box[3] - box[1]) / 2 * S, fill=fill)

    def date_block(self, x, y, day):
        f1 = num(160)
        s = f"{day.month}/{day.day}"
        self.text((x, y), s, f1, (255, 255, 255), "ls")
        wd = day.weekday()
        hol = day.strftime("%Y-%m-%d") in HOLIDAYS
        wc = (60, 120, 230) if wd == 5 and not hol else (226, 60, 60) if (wd == 6 or hol) else (90, 100, 120)
        cx, cy, r = x + self.tw(s, f1) + 58, y - 56, 46
        self.d.ellipse(self.p(cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255))
        self.text((cx, cy), "祝" if hol and wd < 5 else WD[wd], jp(50, "Black"), wc, "mm")

    def chip(self, x, y, s):
        f = jp(34, "Black")
        self.pill((x, y, x + self.tw(s, f) + 56, y + 64), (255, 255, 255))
        self.text((x + 28, y + 32), s, f, self.t[4], "lm")

    def footer(self, note=""):
        y = self.h - 70
        self.d.ellipse(self.p(56, y - 22, 100, y + 22), fill=(255, 255, 255, 230))
        for k in range(6):  # 雪の結晶マーク(自作)
            a = math.pi / 3 * k
            self.d.line(self.p(78, y, 78 + 13 * math.cos(a), y + 13 * math.sin(a)), fill=self.t[4], width=3 * S)
        self.text((116, y), HANDLE, num(32), INK, "lm")
        if note:
            self.text((self.w - 56, y), note, jp(24, "Medium"), SUB, "rm")

    def save(self, path):
        self.im.resize((self.w, self.h), Image.LANCZOS).save(path, "JPEG", quality=90, optimize=True, progressive=True)


def weather_icon(c, cx, cy, kind, r=34):
    d, p = c.d, c.p
    if kind in ("sun", "suncloud"):
        d.ellipse(p(cx - r * .55, cy - r * .55, cx + r * .55, cy + r * .55), fill=(255, 196, 40))
        for k in range(8):
            a = math.pi / 4 * k
            d.line(p(cx + r * .75 * math.cos(a), cy + r * .75 * math.sin(a), cx + r * math.cos(a), cy + r * math.sin(a)), fill=(255, 196, 40), width=4 * S)
    if kind in ("cloud", "suncloud", "rain", "snow"):
        ox = r * .3 if kind == "suncloud" else 0
        col = (176, 186, 204) if kind != "cloud" else (196, 204, 218)
        for dx, dy, rr in ((-.45, .1, .45), (0, -.15, .6), (.5, .1, .42)):
            d.ellipse(p(cx + ox + dx * r - rr * r, cy + dy * r - rr * r, cx + ox + dx * r + rr * r, cy + dy * r + rr * r), fill=col)
        d.rounded_rectangle(p(cx + ox - r * .9, cy, cx + ox + r * .9, cy + r * .5), r * .25 * S, fill=col)
    if kind == "rain":
        for dx in (-.4, 0, .4):
            d.line(p(cx + dx * r, cy + r * .7, cx + dx * r - 6, cy + r * 1.05), fill=(60, 140, 230), width=5 * S)
    if kind == "snow":
        for dx in (-.4, 0, .4):
            d.ellipse(p(cx + dx * r - 5, cy + r * .8 - 5, cx + dx * r + 5, cy + r * .8 + 5), fill=(120, 170, 240))


def kind_of(t):
    t = t or ""
    if "雪" in t:
        return "snow"
    if "雨" in t:
        return "rain"
    if "晴" in t and "くもり" in t:
        return "suncloud"
    return "sun" if "晴" in t else "cloud"


def short_weather(t):
    t = (t or "").split("所により")[0].replace(" ", "")
    return t if len(t) <= 11 else t[:10] + "…"


def jdate(s):
    """'2026-12-11' → '12月11日'。日付でなければそのまま"""
    try:
        d = datetime.strptime(s, "%Y-%m-%d")
        return f"{d.month}月{d.day}日"
    except (TypeError, ValueError):
        return s or "未定"


def val(x):
    return None if x in (None, "", 0, 0.0) else x


# ---------------------------------------------------------------- ストーリーズ
def make_story(data, today, path):
    R = data["resorts"]
    X = data.get("extra") or []   # 奥伊吹(滋賀)。2026-12-15 「奥美濃・奥伊吹」を基本のセットに(オーナー決定)
    c = Canvas(1080, 1920, "story")
    c.chip(56, 60, "毎朝の定期便")
    c.date_block(56, 300, today)
    c.text((60, 310), "今日の奥美濃・奥伊吹" if X else "今日の奥美濃", jp(84 if X else 92, "Black"), (255, 255, 255))
    fc = data["jma"]["forecast"]["days"]
    day = next((x for x in fc if x["date"] == today.strftime("%Y-%m-%d")), fc[0])
    c.card((40, 480, 1040, 650))
    weather_icon(c, 130, 555, kind_of(day.get("text")), 44)
    c.text((210, 530), "美濃地方の天気(気象庁)", jp(28, "Medium"), SUB, "lm")
    c.text((210, 588), short_weather(day.get("text")) or "—", jp(42, "Black"), INK, "lm")
    if day.get("pop") is not None:
        c.text((1000, 530), "降水確率", jp(26, "Medium"), SUB, "rm")
        c.text((1000, 592), f"{day['pop']}%", num(68), c.t[4], "rm")

    c.card((40, 680, 1040, 1700))
    for x, lab in ((80, "スキー場"), (440, "積雪"), (630, "リフト"), (830, "コース")):
        c.text((x, 730), lab, jp(26, "Medium"), SUB, "lm")
    y = 770
    try:  # 一度営業を始めたスキー場(白鳥高原など)は「再開予定」と書く
        import csv as _csv
        begun = {row[1] for row in _csv.reader(open(os.path.join(ROOT, "data", "open_history.csv"), encoding="utf-8-sig")) if len(row) > 3 and row[3] == "営業開始"}
    except Exception:
        begun = set()
    order = sorted(R, key=lambda r: (not r["open"], r.get("open_date") or "9999")) + [r for r in X if r.get("ok")]
    RH = 116 if len(order) <= 8 else 103
    for i, r in enumerate(order):
        if i:
            c.d.line(c.p(80, y, 1000, y), fill=(225, 230, 238), width=2 * S)
        cy = y + RH // 2
        c.text((80, cy), SHORT.get(r["id"], r["name"]), jp(44, "Black"), INK, "lm")
        if r.get("region"):
            c.text((80 + c.tw(SHORT.get(r["id"], r["name"]), jp(44, "Black")) + 10, cy + 6), f"({r['region']})", jp(26, "Bold"), SUB, "lm")
        if r["open"]:
            sn = val(r.get("snow_cm"))
            if sn:
                s = f"{int(sn)}"
                c.text((440, cy), s, num(58), INK, "lm")
                c.text((440 + c.tw(s, num(58)) + 6, cy + 10), "cm", num(30), SUB, "lm")
            else:
                c.text((440, cy), "—", num(58), SUB, "lm")
            for x, a, b in ((630, r.get("lifts_open"), r.get("lifts_total")), (830, r.get("courses_open"), r.get("courses_total"))):
                if b and r["id"] in OPEN_ONLY:
                    s = f"{a or 0}"
                    c.text((x, cy), s, num(54), INK, "lm")
                    c.text((x + c.tw(s, num(54)) + 6, cy + 6), "本", jp(28, "Bold"), SUB, "lm")
                elif b:
                    c.text((x, cy), f"{a or 0}/{b}", num(54), INK, "lm")
                else:
                    c.text((x, cy), "—", num(54), SUB, "lm")
        else:
            c.pill((440, cy - 28, 1000, cy + 28), (238, 242, 248))
            od = r.get("open_date")
            if od and od < today.strftime("%Y-%m-%d"):   # 予定日を過ぎても営業していない=一時休止など(12/7 白鳥高原は12/10まで一時クローズ)
                lab = "休止中(再開日は公式で)"
            else:
                later = "〜" if re.search(r"以降|頃|ごろ", r.get("notice") or "") else ""
                lab = (f"{'再開予定' if r['id'] in begun else 'オープン予定'} {jdate(od)}{later}") if od else "オープン日 未発表"
            c.text((720, cy), lab, jp(30, "Bold"), SUB, "mm")
        y += RH
    upd = max((r.get("fetched") or "") for r in R)
    c.text((540, 1732), "リフト・コースは「動いている数 / 全体の数」", jp(22, "Medium"), (70, 80, 100), "mm")
    c.text((540, 1766), f"積雪・リフト・コースは各スキー場の公式サイトの発表({upd[5:].replace('-', '/')}に取得)", jp(23, "Medium"), (70, 80, 100), "mm")
    c.card((220, 1798, 860, 1866), r=34)
    c.text((540, 1832), "詳しくは プロフィールのリンクから", jp(30, "Black"), c.t[4], "mm")
    c.save(path)


# ---------------------------------------------------------------- オープン
def make_open(r, today, path):
    c = Canvas(1080, 1350, "open")
    c.chip(56, 60, "オープン")
    c.date_block(56, 290, today)
    name = TAG[r["id"]]
    c.text((60, 310), name if len(name) <= 11 else SHORT[r["id"]], jp(80 if len(name) <= 9 else 66, "Black"), (255, 255, 255))
    c.text((64, 410), "営業がスタートしました", jp(44, "Bold"), (255, 255, 255))
    c.card((40, 500, 1040, 1220))
    rows = []
    if val(r.get("snow_cm")):
        rows.append(("積雪", f"{int(r['snow_cm'])}cm"))
    oo = r["id"] in OPEN_ONLY
    if r.get("lifts_total"):
        rows.append(("動いているリフト", f"{r.get('lifts_open') or 0}本" if oo else f"{r.get('lifts_open') or 0} / {r['lifts_total']}"))
    if r.get("courses_total"):
        rows.append(("滑れるコース", f"{r.get('courses_open') or 0}本" if oo else f"{r.get('courses_open') or 0} / {r['courses_total']}"))
    if r.get("status_text"):
        rows.append(("営業の状況", r["status_text"]))
    y = 520
    for i, (a, b) in enumerate(rows[:5]):
        if i:
            c.d.line(c.p(80, y, 1000, y), fill=(220, 236, 228), width=2 * S)
        cy = y + 62
        c.text((80, cy), a, jp(32, "Medium"), SUB, "lm")
        c.text((1000, cy), b, num(66) if b.replace(" ", "").replace("/", "").replace("cm", "").isdigit() else jp(40, "Black"), INK, "rm")
        y += 124
    c.text((540, 1170), "料金・営業時間は公式サイトで確認してください", jp(28, "Bold"), c.t[4], "mm")
    c.footer(f"出典:{TAG[r['id']]}公式")
    c.save(path)
    lines = [f"【オープン】{TAG[r['id']]}が営業を始めました({today.month}/{today.day})", ""]
    lines += [f"・{a}:{b}" for a, b in rows[:5]]
    lines += ["", "料金・営業時間・最新の状況は公式サイトで確認してください。",
              "奥美濃の積雪とオープン状況は、プロフィールのリンク「奥美濃 積雪マップ」で毎日更新しています。", "",
              f"#{TAG[r['id']]} #奥美濃 #岐阜スキー場 #スノーボード #名古屋から日帰り"]
    return "\n".join(lines)


# ---------------------------------------------------------------- 新雪
def make_snow(data, gains, top, today, path):
    c = Canvas(1080, 1350, "snow")
    c.chip(56, 60, "新雪のお知らせ")
    c.date_block(56, 290, today)
    c.text((60, 310), "奥美濃に新しい雪", jp(80, "Black"), (255, 255, 255))
    c.card((40, 450, 1040, 760))
    label, cm = top
    c.text((540, 505), label, jp(32, "Bold"), SUB, "mm")
    s = f"{int(cm)}"
    f = num(240)
    w = c.tw(s, f)
    c.text((540 - 40, 650), s, f, c.t[4], "mm")
    c.text((540 - 40 + w / 2 + 10, 690), "cm", num(74), c.t[4], "lm")
    c.card((40, 790, 1040, 1230))
    y = 800
    for i, (rid, g, now) in enumerate(gains[:4]):
        if i:
            c.d.line(c.p(80, y, 1000, y), fill=(225, 230, 238), width=2 * S)
        cy = y + 54
        c.text((80, cy), SHORT[rid], jp(42, "Black"), INK, "lm")
        if g:
            c.text((560, cy), f"+{int(g)}", num(60), c.t[4], "rm")
            c.text((566, cy + 10), "cm", num(30), c.t[4], "lm")
        c.text((1000, cy), f"積雪 {int(now)}cm", jp(30, "Medium"), SUB, "rm")
        y += 106
    c.footer("出典:気象庁・各スキー場公式")
    c.save(path)
    lines = [f"【新雪】{today.month}/{today.day} 奥美濃に新しい雪が積もりました", "", f"・{label}:{int(cm)}cm"]
    lines += [f"・{TAG[rid]}:積雪{int(now)}cm" + (f"(24時間で+{int(g)}cm)" if g else "") for rid, g, now in gains[:4]]
    lines += ["", "雪道の運転には冬用タイヤとチェーンを。", "奥美濃の積雪は、プロフィールのリンク「奥美濃 積雪マップ」で毎日更新しています。", "",
              "#奥美濃 #新雪 #パウダー #岐阜スキー場 #スノーボード"]
    return "\n".join(lines)


def jma_new_snow(now):
    """気象庁の推定で、24時間に10cm以上降ったスキー場。人工の雪で増えた分を「新雪」と間違えないため(12/24 白鳥高原 30→50cm の誤判定)"""
    last = {}
    try:
        with open(os.path.join(ROOT, "data", "jma_snow_log.csv"), encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                t = datetime.strptime(row["analysis_time"], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
                if timedelta(0) <= now - t < timedelta(hours=6):
                    last[row["resort"]] = row["fall24h_max"]
    except (OSError, ValueError, KeyError) as e:
        print("気象庁の推定降雪を読めませんでした:", e)
    return {k for k, v in last.items() if v not in ("", "0", "10cm未満")}


def snow_gains(data, now):
    """各スキー場の積雪の24時間の増え方(snow_log.csv の約24時間前の値と比べる)"""
    past = {}
    t0 = now - timedelta(hours=24)
    with open(os.path.join(ROOT, "data", "snow_log.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            try:
                t = datetime.strptime(row["generated"], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
            except ValueError:
                continue
            if abs((t - t0).total_seconds()) < 3 * 3600 and row["snow_cm"] and float(row["snow_cm"]) > 0:
                past[row["id"]] = float(row["snow_cm"])   # 0は「サイトに積雪の表示がない」ことが多いので比べない(12/7 ホワイトピア 0→80cm の誤判定)
    out, fell = [], jma_new_snow(now)
    for r in data["resorts"]:
        sn = val(r.get("snow_cm"))
        if r["open"] and sn:
            g = sn - past[r["id"]] if r["id"] in past else None
            out.append((r["id"], g if g and 0 < g <= MAX_GAIN and r["id"] in fell else None, sn))   # 1日で増えすぎた値は読み取りの誤りとみなす
    out.sort(key=lambda x: -(x[1] or 0))
    return out


MAP_URL = "https://tokai-ski-snowboard.com/okumino-snow-map/"


def threads_story_text(data, today):
    """Threads用の文章(ストーリーズの代わりに、毎朝の画像を普通の投稿として出す)。500文字以内"""
    X = data.get("extra") or []
    lines = [f"今日の奥美濃{'・奥伊吹' if X else ''}({today.month}/{today.day})"]
    opened = [r for r in data["resorts"] + [x for x in X if x.get("ok")] if r["open"]]
    for r in opened:
        snow = f"積雪{r['snow_cm']:g}cm" if r.get("snow_cm") is not None else "積雪—"
        lift = f"リフト{r['lifts_open']}/{r['lifts_total']}" if r.get("lifts_open") is not None and r.get("lifts_total") else ""
        lines.append("・" + TAG[r["id"]] + " " + " ".join(x for x in (snow, lift) if x))
    if not opened:
        lines.append("営業中のスキー場はまだありません")
    lines += ["", "数字は各スキー場の公式サイトから。奥美濃8か所の積雪とオープン予定は積雪マップで", MAP_URL]
    return chr(10).join(lines)[:500]


def threads_text(caption):
    """Instagramの本文からハッシュタグの行を外し、積雪マップのリンクを足す(Threadsはリンクが押せる)"""
    body = [ln for ln in caption.split(chr(10)) if not ln.strip().startswith("#")]
    t = chr(10).join(body).strip()
    tail = chr(10) * 2 + "積雪マップ " + MAP_URL
    return t[:500 - len(tail)].rstrip() + tail


def fill_unread(data, today):
    """公式サイトが読めなかった回(ok=False)は数字がない。営業中かどうかだけ記録(open_history.csv)から補い、積雪・リフトは「—」のまま出す(2026-12-19)"""
    import csv as _csv
    last, plan = {}, {}
    try:
        for row in _csv.reader(open(os.path.join(ROOT, "data", "open_history.csv"), encoding="utf-8-sig")):
            if len(row) > 3 and row[3] in ("営業開始", "営業再開", "一時休止"):
                d = row[0][:10]
                if d >= last.get(row[1], ("",))[0]:
                    last[row[1]] = (d, row[3] != "一時休止")
            if len(row) > 5 and re.match(r"\d{4}-\d\d-\d\d", row[5]) and row[0][:10] >= plan.get(row[1], ("",))[0]:
                plan[row[1]] = (row[0][:10], row[5][:10])     # いちばん新しい予定日(snow.json の planned は延期前のまま)
    except OSError:
        pass
    for r in data["resorts"] + list(data.get("extra") or []):
        if "open" in r:
            continue
        r["open"] = last.get(r["id"], ("", False))[1]
        if not r.get("open_date") and r["id"] in plan:
            r["open_date"] = plan[r["id"]][1]
        print("公式サイトを読めなかったので記録から補いました:", r["id"], "営業中" if r["open"] else "営業前・休止")


def main():
    now = datetime.now(JST)
    today = now.date()
    ds = today.strftime("%Y-%m-%d")
    data = json.load(open(os.path.join(ROOT, "docs", "snow.json"), encoding="utf-8"))
    fill_unread(data, today)
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    os.makedirs(OUT_DIR, exist_ok=True)
    queue = []
    only = sys.argv[1] if len(sys.argv) > 1 else "all"

    if only in ("all", "story"):
        fn = f"{ds}_story.jpg"
        make_story(data, today, os.path.join(OUT_DIR, fn))
        queue.append({"kind": "story", "title": f"{today.month}/{today.day} ストーリーズ「今日の奥美濃・奥伊吹」", "image": PAGES + fn, "file": "docs/sns/" + fn, "caption": "", "threads": threads_story_text(data, today)})
        # 2枚目「オープン状況」。9か所すべてが営業中になるまで(2026-12-15 オーナー了承)。Threadsには出さない
        try:
            from make_status_story import make_status_story, needed
            if needed(data, today):
                fn2 = f"{ds}_story2.jpg"
                make_status_story(data, today, os.path.join(OUT_DIR, fn2))
                queue.append({"kind": "story", "title": f"{today.month}/{today.day} ストーリーズ2「オープン状況」", "image": PAGES + fn2, "file": "docs/sns/" + fn2, "caption": ""})
        except Exception as e:
            print("オープン状況のストーリーズを作れませんでした:", e)

    if only in ("all", "event"):
        announced = set(state.get("announced_open", []))
        for r in data["resorts"]:
            if r.get("open") and r["id"] not in announced:
                fn = f"{ds}_open_{r['id']}.jpg"
                cap = make_open(r, today, os.path.join(OUT_DIR, fn))
                queue.append({"kind": "feed", "title": f"{today.month}/{today.day} オープン:{TAG[r['id']]}", "image": PAGES + fn, "file": "docs/sns/" + fn, "caption": cap, "threads": threads_text(cap)})
                announced.add(r["id"])
        state["announced_open"] = sorted(announced)

        made = os.path.join(ROOT, "sns", "snow_day_made.json")   # オーナーのパソコンで雪のリールができた日は、画像の案を作らない(2026-12-23〜)
        if os.path.exists(made) and json.load(open(made, encoding="utf-8")).get("day") == ds:
            state["last_snow_post"] = ds
        if state.get("last_snow_post") != ds:
            am = [(a["name"].split("(")[0], a.get("snow24h")) for a in data["jma"].get("amedas_all", []) if a.get("snow24h")]
            am.sort(key=lambda x: -x[1])
            gains = snow_gains(data, now)
            g_top = max((g or 0) for _, g, _ in gains) if gains else 0
            if (am and am[0][1] >= NEW_SNOW_CM) or g_top >= NEW_SNOW_RESORT:
                top = (f"{am[0][0]}(アメダス)24時間の降雪", am[0][1]) if am and am[0][1] >= NEW_SNOW_CM else \
                      (f"{TAG[gains[0][0]]} 24時間で増えた雪", g_top)
                fn = f"{ds}_snow.jpg"
                cap = make_snow(data, gains, top, today, os.path.join(OUT_DIR, fn))
                queue.append({"kind": "feed", "title": f"{today.month}/{today.day} 新雪", "image": PAGES + fn, "file": "docs/sns/" + fn, "caption": cap, "threads": threads_text(cap)})
                state["last_snow_post"] = ds

    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(queue, open(QUEUE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps([q["title"] for q in queue], ensure_ascii=False))


if __name__ == "__main__":
    main()
