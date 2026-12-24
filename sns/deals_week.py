"""毎週のお得とイベントのリール(金〜木の7日分)を作る。2026-12-16〜

元データ: data/deals.csv(公式で確かめて手で書く)、天気: 気象庁の週間天気予報(岐阜県美濃地方。予想はしない)
使い方:
  python sns/deals_week.py                 次の金曜から7日分(木曜に作る想定)
  python sns/deals_week.py 2026-12-18      開始日を指定
  python sns/deals_week.py 2026-12-18 --caption   キャプション原稿に節を足す(同じ節があれば置き換え)
出力: データ/動画/deals_week/deals_week_YYYYMMDD.mp4(無音AAC入り)と .jpg、場面の画像 deals_week_YYYYMMDD_N.png
デザインは案C+天気(sns/deals_week_mock.py の design_c をもとに一般化)
"""
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import deals_week_mock as M  # noqa: E402  描画の部品(色・天気アイコン)
import build_deals as B      # noqa: E402  曜日・日付の展開

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))          # データ/
OUTDIR = os.path.join(ROOT, "動画", "deals_week")
MD = os.path.join(ROOT, "動画", "reel", "2026-12-07_リールのキャプション.md")
CAL = "https://tokai-ski-snowboard.com/okumino-deals-calendar/"
SHORT = {"takasu": "高鷲", "dyna": "ダイナ", "washi": "鷲ヶ岳", "whitepia": "ホワイトピア", "hirugano": "ひるがの",
         "meiho": "めいほう", "wing": "ウイング", "swp": "白鳥高原", "okuibuki": "奥伊吹", "shop": "名古屋"}
FULL = {"takasu": "高鷲スノーパーク", "dyna": "ダイナランド", "washi": "鷲ヶ岳", "whitepia": "ホワイトピアたかす",
        "hirugano": "ひるがの高原", "meiho": "めいほう", "wing": "ウイングヒルズ", "swp": "白鳥高原", "okuibuki": "奥伊吹", "shop": "名古屋"}
WD = "月火水木金土日"
W, H = M.W, M.H
TOP, BOTTOM = 400, H - 200
ROW = 70   # 1件の行の高さ。1枚に入りきらない週は paginate が62まで詰める(2026-12-24)


def md(d):
    return f"{d.month}/{d.day}"


def open_dates():
    """まだ開いていないスキー場の予定日 {id: date}(snow.json)"""
    try:
        D = json.load(urllib.request.urlopen("https://tokai-skiski.github.io/okumino-snowmap/snow.json", timeout=30))
    except Exception:
        return {}
    out = {}
    for r in D.get("resorts", []) + D.get("extra", []):
        if not r.get("open") and r.get("open_date"):
            out[r["id"]] = dt.date.fromisoformat(r["open_date"])
    return out


def collect(start):
    days = [start + dt.timedelta(i) for i in range(7)]
    rows = list(csv.DictReader(open(B.SRC, encoding="utf-8")))
    od = open_dates()
    items = []   # 1件 = 1つの割引・イベント(この週の日の一覧つき)
    for r in rows:
        ds = B.expand(r)
        inweek = [d for d in ds if d in days]
        if not inweek:
            continue
        if r["resort"] in od:   # まだ開いていない日は出さない
            inweek = [d for d in inweek if d >= od[r["resort"]]]
            if not inweek:
                continue
        if r["weekdays"]:
            kind, note = "毎週", ""
            if r["weekdays"] == "平日":   # 祝日・年末年始などの対象外の日がある週は、使える日を書く(2026-12-24)
                full = all(d in inweek for d in days if d.weekday() < 5)
                note = "平日は毎日" if full else "・".join(str(d.day) for d in inweek) + "日だけ"
        else:
            # その日を含む連続期間が4日以上なら期間限定
            run_end = inweek[0]
            while run_end + dt.timedelta(1) in ds:
                run_end += dt.timedelta(1)
            run_start = inweek[0]
            while run_start - dt.timedelta(1) in ds:
                run_start -= dt.timedelta(1)
            if (run_end - run_start).days >= 3:
                kind, note = "期間限定", f"〜{md(run_end)}"
            else:
                kind, note = "この日だけ", ""
        soon = od.get(r["resort"])
        items.append(dict(open=soon if soon and soon in days else None, r=r["resort"], short=r["short"] or r["title"], title=r["title"], detail=r["detail"],
                          kind=kind, note=note, days=inweek, src=r["src"], checked=r["checked"], wd=r["weekdays"]))
    # 名古屋のショップ・展示会は週に1つだけ(早く始まるもの)。2026-12-17 オーナー了承
    shop = sorted((it for it in items if it['r'] == 'shop'), key=lambda x: x['days'][0])[:1]
    items = [it for it in items if it['r'] != 'shop'] + shop
    return days, items


def groups_of(days):
    g = []
    for d in days:
        if d.weekday() == 6 and g and g[-1][-1].weekday() == 5:
            g[-1].append(d)
        else:
            g.append([d])
    return g


def plan_rows(days, items):
    """[(日の組, [件])]。期間限定と「平日は毎日」は週の最初の日に1回だけ、土日は1つにまとめる"""
    out, shown = [], set()
    for grp in groups_of(days):
        its = []
        for k, it in enumerate(items):
            if not any(d in it["days"] for d in grp) or k in shown:
                continue
            its.append(it)
            if it["kind"] == "期間限定" or it["wd"] == "平日":
                shown.add(k)
        order = {"この日だけ": 0, "期間限定": 1, "毎週": 2}
        its.sort(key=lambda x: order[x["kind"]])
        out.append((grp, its))
    return out


def day_color(d):
    if d.weekday() == 6 or d.isoformat() in B.HOLIDAYS:
        return (210, 50, 60)
    if d.weekday() == 5:
        return (40, 100, 210)
    return M.INK


def group_h(grp, its):
    return max(110 * len(grp), len(its) * ROW + 22)


ALL = []


def render(days, rows, wx, checked, page, pages):
    im = Image.new("RGB", (W, H), M.BG)
    d = ImageDraw.Draw(im)
    sub = f"{md(days[0])}({WD[days[0].weekday()]})〜{md(days[-1])}({WD[days[-1].weekday()]})"
    M.header(d, f"{page}/{pages}" if pages > 1 else "毎週木曜", sub)
    M.legend(d, 330)
    f = M.jp(30); fb = M.jp(30, "Black"); ft = M.jp(24, "Black"); fn = M.jp(23)
    y = TOP
    opened = set()
    for grp, its in rows:
        h = group_h(grp, its)
        d.rounded_rectangle([40, y, W - 40, y + h], 20, fill=(255, 255, 255))
        for j, day in enumerate(grp):
            col = day_color(day); yb = y + j * 104
            d.text((66, yb + 40), md(day), font=M.num(46), fill=col, anchor="lm")
            d.text((66, yb + 82), WD[day.weekday()] + "曜", font=M.jp(24, "Black"), fill=col, anchor="lm")
            w = wx.get(day)
            if w:
                M.draw_wx(d, 208, yb + 38, w[0], 25)
                if w[1]:
                    d.text((212, yb + 86), w[1] + "%", font=M.num(30), fill=(40, 120, 220), anchor="mm")
            else:
                d.text((210, yb + 56), "予報\nまだ", font=M.jp(20), fill=M.SUB, anchor="mm", align="center")
        if not its:
            cont = [it for it in ALL if any(dd in it["days"] for dd in grp)]
            if cont:
                t = "上のつづき:" + "、".join(SHORT[it["r"]] + " " + it["short"].split()[0] for it in cont)
            else:
                t = "お得・イベントの予定なし"
            ff = M.jp(26, "Medium")
            while M.tw(d, t, ff) > W - 70 - 258 and ff.size > 18:
                ff = M.jp(ff.size - 2, "Medium")
            d.text((258, y + h / 2), t, font=ff, fill=M.SUB, anchor="lm")
        for k, it in enumerate(its):
            yy = y + 11 + k * ROW
            cy = yy + ROW // 2 - 1   # 行の中心
            dark, light = M.KIND[it["kind"]]
            x = 258
            d.rounded_rectangle([x, cy - 24, x + 92, cy + 24], 24, fill=dark)
            d.text((x + 46, cy), M.TAG[it["kind"]], font=ft, fill=(255, 255, 255), anchor="mm")
            x += 106
            rn = SHORT[it["r"]]
            d.text((x, cy), rn, font=fb, fill=M.INK, anchor="lm")
            x += M.tw(d, rn, fb) + 12
            s = it["short"]
            note = it["note"]
            if it["open"] and it["r"] not in opened and it["kind"] != "期間限定":
                opened.add(it["r"])
                first = [dd for dd in grp if dd in it["days"]][0]
                note = (note + " " if note else "") + ("この日から営業予定" if first == it["open"] else f"{md(it['open'])}から営業予定")
            if len(grp) == 2 and it["kind"] != "期間限定":
                inn = [dd for dd in grp if dd in it["days"]]
                if len(inn) == 1:
                    note = (WD[inn[0].weekday()] + ("曜から " if re.search("開始|オープン予定", it["short"]) else "曜だけ ") + note).strip()
            room = W - 66 - x
            ff, fnn = f, fn
            while M.tw(d, s, ff) + (M.tw(d, note, fnn) + 10 if note else 0) > room:
                if ff.size > 25: ff = M.jp(ff.size - 1)
                elif note and fnn.size > 17: fnn = M.jp(fnn.size - 1)
                elif ff.size > 22: ff = M.jp(ff.size - 1)  # まだはみ出すときは本文をもう少し小さく
                elif note and fnn.size > 15: fnn = M.jp(fnn.size - 1)
                else: break
            d.text((x, cy), s, font=ff, fill=M.INK, anchor="lm")
            x += M.tw(d, s, ff) + 10
            if note:
                d.text((x, cy + 2), note, font=fnn, fill=dark, anchor="lm")
            if k:
                d.line([258, yy, W - 70, yy], fill=(232, 235, 242), width=2)
        y += h + 14
    fo = M.jp(24, "Medium")
    d.text((60, H - 156), "天気は気象庁の週間天気予報(岐阜県美濃地方)、数字は降水確率", font=fo, fill=M.SUB, anchor="lm")
    d.text((60, H - 120), f"お得は各スキー場の公式サイト({md(dt.date.fromisoformat(checked))}確認)から。変わることがあります",
           font=fo, fill=M.SUB, anchor="lm")
    d.text((60, H - 66), "@tokai_ski_snowboard", font=M.num(40), fill=M.NAVY, anchor="lm")
    return im


def paginate(rows):
    """行を詰めれば1枚に入る週は1枚に。入らなければ元の高さで分ける"""
    global ROW
    for ROW in range(70, 61, -1):
        pages = _paginate(rows)
        if len(pages) <= 1:
            return pages
    ROW = 70
    return _paginate(rows)


def _paginate(rows):
    pages, cur, y = [], [], TOP
    for grp, its in rows:
        h = group_h(grp, its) + 14
        if cur and y + h > BOTTOM:
            pages.append(cur); cur, y = [], TOP
        cur.append((grp, its)); y += h
    if cur:
        pages.append(cur)
    return pages


def make_video(pngs, out):
    per = 12.0 if len(pngs) == 1 else 7.0
    args = ["ffmpeg", "-v", "error", "-y"]
    for p in pngs:
        args += ["-loop", "1", "-t", str(per), "-framerate", "30", "-i", p]
    args += ["-f", "lavfi", "-t", str(per * len(pngs)), "-i", "anullsrc=r=44100:cl=stereo"]
    n = len(pngs)
    if n == 1:
        fc = "[0:v]fade=t=in:st=0:d=0.4,format=yuv420p[v]"
    else:
        parts = "".join(f"[{i}:v]format=yuv420p[s{i}];" for i in range(n))
        chain, last, off = "", "s0", per - 0.4
        for i in range(1, n):
            chain += f"[{last}][s{i}]xfade=transition=slideleft:duration=0.4:offset={off:.2f}[x{i}];"
            last, off = f"x{i}", off + per - 0.4
        fc = parts + chain + f"[{last}]null[v]"
    args += ["-filter_complex", fc, "-map", "[v]", "-map", f"{n}:a", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-r", "30", "-c:a", "aac", "-b:a", "64k", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(args, check=True)


def caption(days, items):
    a, b = days[0], days[-1]
    def when(it):
        if it["kind"] == "毎週":
            return "平日" if it["note"].startswith("平日は毎日") else "・".join(f"{md(d)}({WD[d.weekday()]})" for d in it["days"]) if it["wd"] == "平日" else "・".join(WD[d.weekday()] for d in it["days"])
        if it["kind"] == "期間限定":
            if it["note"].split()[0] == f"〜{md(it['days'][0])}":   # 今週の初日が最終日
                return f"{md(it['days'][0])}まで"
            return f"{md(it['days'][0])}{it['note'].split()[0]}"
        return "・".join(f"{md(d)}({WD[d.weekday()]})" for d in it["days"])
    lines = [f"今週のお得とイベント【奥美濃・奥伊吹 {md(a)}〜{md(b)}】", ""]
    for kind, head in [("この日だけ", "📅 この日だけ"), ("期間限定", "🟩 期間限定"), ("毎週", "🔁 毎週")]:
        its = sorted((it for it in items if it["kind"] == kind), key=lambda x: x["days"][0])
        if not its:
            continue
        lines.append(head)
        for it in its:
            lines.append(f"・{when(it)} {FULL[it['r']]} {it['short']}")
        lines.append("")
    soon = sorted({f"{FULL[it['r']]}は{md(it['open'])}から営業予定" for it in items if it["open"]})
    lines.append("天気は気象庁の週間天気予報(岐阜県美濃地方)です。")
    lines.append("日付順のお得情報カレンダーは、プロフィールのリンクのブログから見られます。")
    lines.append("")
    chk = md(dt.date.fromisoformat(max(it["checked"] for it in items)))
    lines.append(f"※{chk}に各スキー場の公式サイトで確認。" + ("、".join(soon) + "。" if soon else "")
                 + "内容は変わることがあるので、出かける前に公式サイトで確かめてください")
    lines.append("")
    lines.append("#スキー場割引 #リフト券 #スキー場イベント #奥美濃 #岐阜スキー場")
    return "\n".join(lines)


def add_caption(start, cap, n_items):
    key = start.strftime("%Y%m%d")
    s = open(MD, encoding="utf-8").read()
    head = f"(deals_week_{key}.mp4)"
    body = (f"{start.isoformat()}〜 毎週のお得とイベント(sns/deals_week.py が data/deals.csv と気象庁の週間天気予報から作成。{n_items}件)。"
            f"投稿は前日の木曜の夜。\n\nここから\n{cap}\nここまで\n")
    m = re.search(r"## (\d+)\. [^\n]*" + re.escape(head) + r"\n.*?ここまで\n", s, re.S)
    title = f"今週のお得とイベント {md(start)}〜{md(start + dt.timedelta(6))}"
    if m:
        s = s[:m.start()] + f"## {m.group(1)}. {title}{head}\n\n{body}" + s[m.end():]
    else:
        nums = [int(x) for x in re.findall(r"^## (\d+)\. ", s, re.M)]
        s = s.rstrip("\n") + f"\n\n## {max(nums) + 1}. {title}{head}\n\n{body}"
    open(MD, "w", encoding="utf-8").write(s)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args:
        start = dt.date.fromisoformat(args[0])
    else:
        t = dt.date.today()
        start = t + dt.timedelta((4 - t.weekday()) % 7 or 7)
    days, items = collect(start)
    ALL[:] = items
    rows = plan_rows(days, items)
    try:
        wx = M.jma_week()
    except Exception as e:
        print("天気を取れませんでした", e); wx = {}
    checked = max(it["checked"] for it in items) if items else dt.date.today().isoformat()
    pages = paginate(rows)
    os.makedirs(OUTDIR, exist_ok=True)
    key = start.strftime("%Y%m%d")
    pngs = []
    for i, pg in enumerate(pages):
        im = render(days, pg, wx, checked, i + 1, len(pages))
        p = os.path.join(OUTDIR, f"deals_week_{key}_{i + 1}.png"); im.save(p); pngs.append(p)
    Image.open(pngs[0]).convert("RGB").save(os.path.join(OUTDIR, f"deals_week_{key}.jpg"), quality=90)
    out = os.path.join(OUTDIR, f"deals_week_{key}.mp4")
    make_video(pngs, out)
    # 自作の曲を入れる(2026-12-22 オーナー決定。データ/動画/bgm.py)
    bgm = os.path.join(os.path.dirname(OUTDIR), "bgm.py")
    subprocess.run([sys.executable, "-X", "utf8", bgm, out, out + ".tmp.mp4", "bright"], check=True)
    os.replace(out + ".tmp.mp4", out)
    cap = caption(days, items)
    print(out, len(items), "件", len(pages), "場面")
    print(cap)
    if "--caption" in sys.argv:
        add_caption(start, cap, len(items))
        print("キャプション原稿に追加しました")


if __name__ == "__main__":
    main()
