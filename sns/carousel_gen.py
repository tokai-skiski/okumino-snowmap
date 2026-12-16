"""データだけでカルーセル(1080x1350)を作る共通部品。テーマの中身は carousel_themes.py に書く。

スライドの型:
  cover   表紙          verdict 結論(迷ったらここ。2枚目に置く)
  rank    数字の順位    list    9行までの一覧(右に値)
  cards   4枚までのカード  tips  4つまでのコツ   cta  ブログへの案内
文字は枠の幅に合わせて自動で縮める(はみ出し防止)。縮めた箇所は WARN に記録する。

  python sns/carousel_gen.py テーマ 出力フォルダ
  python sns/carousel_gen.py テーマ --queue        docs/sns/carousel/ に作り、queue を書く
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_post as mp
from make_post import Canvas, jp, num, INK, SUB

mp.THEMES.setdefault("price", ((24, 40, 84), (64, 112, 196), (196, 214, 238), (238, 244, 252), (226, 104, 36)))
W, H = 1080, 1350
ACC = (226, 104, 36)
NAVY = (24, 48, 104)
GREEN = (20, 120, 86)
LINE = (228, 232, 238)
WHITE = (255, 255, 255)
YEL = {"open": (255, 240, 150)}
WARN = []


def fit(c, xy, s, size, weight, maxw, fill, anchor="la", isnum=False, minsize=18):
    """maxw に収まるまで文字を小さくして書く"""
    if isnum and not all(ch in "0123456789,.:-+/ %" for ch in s):   # Barlow にない文字(〜・円など)は日本語の書体で
        isnum, weight = False, "Black"
        size = int(size * 0.8)
    sz = size
    while sz > minsize:
        f = num(sz) if isnum else jp(sz, weight)
        if c.tw(s, f) <= maxw:
            break
        sz -= 2
    if sz < size * 0.8:
        WARN.append(f"縮小 {size}->{sz}: {s}")
    if c.tw(s, num(sz) if isnum else jp(sz, weight)) > maxw:
        WARN.append(f"はみ出し: {s}")
    c.text(xy, s, num(sz) if isnum else jp(sz, weight), fill, anchor)
    return sz


def yel(th):
    return YEL.get(th, (255, 222, 120))


def head(c, page, total, title, sub=""):
    fit(c, (60, 92), title, 58, "Black", W - 260, WHITE)
    if sub:
        fit(c, (62, 182), sub, 30, "Medium", W - 120, (220, 230, 245))
    c.pill((W - 150, 70, W - 56, 118), (255, 255, 255, 60))
    c.text((W - 103, 94), f"{page}/{total}", num(30), WHITE, "mm")


def foot(c, note):
    c.footer()
    if note:
        fit(c, (W - 56, H - 70), note, 22, "Medium", 560, (90, 100, 120), "rm")


def s_cover(c, th, d, page, total):
    c.chip(60, 70, d.get("chip_top", "2026-27シーズン"))
    fit(c, (60, 300), d["top"], 76, "Black", W - 120, WHITE)
    fit(c, (60, 420), d["l1"], 110, "Black", W - 120, WHITE)
    fit(c, (60, 560), d["l2"], 110, "Black", W - 120, yel(th))
    c.card((60, 740, W - 60, 1000))
    fit(c, (100, 810), d["c1"], 40, "Bold", W - 200, INK, "lm")
    fit(c, (100, 870), d["c2"], 56, "Black", W - 200, ACC, "lm")
    fit(c, (100, 945), d["c3"], 32, "Medium", W - 200, SUB, "lm")
    c.chip(60, 1040, d.get("chip", "保存して見比べてね"))
    c.footer()


def s_verdict(c, th, d, page, total):
    head(c, page, total, d.get("title", "迷ったらここ"), d.get("sub", "目的別のおすすめ"))
    picks = d["picks"]
    hh = 290 if len(picks) <= 3 else 225
    for i, (lab, name, why) in enumerate(picks):
        y = 240 + i * (hh + 30)
        c.card((40, y, W - 40, y + hh), 30)
        f = jp(30, "Black")
        c.pill((80, y + 32, 80 + min(c.tw(lab, f), W - 260) + 48, y + 88), ACC)
        fit(c, (104, y + 60), lab, 30, "Black", W - 260, WHITE, "lm")
        fit(c, (84, y + (140 if hh > 250 else 128)), name, 50, "Black", W - 170, INK, "lm")
        fit(c, (86, y + (220 if hh > 250 else 188)), why, 29, "Medium", W - 170, SUB, "lm")
    foot(c, d.get("note"))


def s_rank(c, th, d, page, total):
    """rows: (名前, 補足, 値の文字, 単位, 棒の長さ用の数値 or None)"""
    head(c, page, total, d["title"], d.get("sub", ""))
    rows = d["rows"]
    c.card((40, 230, W - 40, 1230))
    rh = min(190, 960 // max(len(rows), 1))
    vals = [r[4] for r in rows if r[4] is not None]
    vmax = max(vals) if vals else None
    start = d.get("start", 1)
    for i, (name, sub, val, unit, bar) in enumerate(rows):
        y = 270 + i * rh
        r = start + i if not d.get("ranks") else d["ranks"][i]
        col = ACC if (isinstance(r, int) and r <= 3) else NAVY
        if d.get("noring"):
            col = NAVY
        c.d.ellipse(c.p(80, y + 10, 148, y + 78), fill=col)
        c.text((114, y + 44), str(r), num(40) if isinstance(r, int) else jp(24, "Black"), WHITE, "mm")
        uw = c.tw(unit, jp(28, "Bold")) if unit else 0
        vw = c.tw(val, num(60)) if val else 0
        right = W - 80
        if unit:
            c.text((right, y + 52), unit, jp(28, "Bold"), col, "rm")
        if val:
            fit(c, (right - uw - 6, y + 44), val, 60, None, 330, col, "rm", isnum=True)
        maxname = W - 172 - 80 - min(vw + uw, 340) - 30
        fit(c, (172, y + 30), name, 38, "Black", maxname, INK, "lm")
        if sub:
            fit(c, (172, y + 72), sub, 24, "Medium", W - 172 - 80, SUB, "lm")
        if bar is not None and vmax:
            bw = (W - 172 - 100) * bar / vmax
            c.d.rounded_rectangle(c.p(172, y + 96, 172 + bw, y + 106), 5 * mp.S, fill=col + (90,))
    foot(c, d.get("note"))


def s_list(c, th, d, page, total):
    """rows: (名前, 補足, 右の文字, 右下のバッジ or "")"""
    head(c, page, total, d["title"], d.get("sub", ""))
    rows = d["rows"]
    rh = min(150, 975 // max(len(rows), 1))
    c.card((40, 230, W - 40, min(1225, 250 + rh * len(rows) + 16)))   # 行が少ないときは表を短く
    for i, (name, sub, right, badge) in enumerate(rows):
        y = 250 + i * rh
        hl = d.get("hl") and right in d["hl"]
        rw = c.tw(right, jp(34, "Black")) if right else 0
        fit(c, (76, y + rh * 0.33), name, 32, "Black", W - 152 - min(rw, 420) - 30, INK, "lm")
        if sub:
            fit(c, (76, y + rh * 0.72), sub, 23, "Medium", W - 152 - (c.tw(badge, jp(21, "Bold")) + 40 if badge else 0), SUB, "lm")
        if right:
            fit(c, (W - 76, y + rh * 0.35), right, 34, "Black", 420, ACC if hl else NAVY, "rm")
        if badge:
            f = jp(21, "Bold")
            tw = c.tw(badge, f) + 24
            c.pill((W - 76 - tw, y + rh * 0.58, W - 76, y + rh * 0.58 + 30), (226, 244, 236))
            c.text((W - 76 - tw / 2, y + rh * 0.58 + 15), badge, f, GREEN, "mm")
        if i < len(rows) - 1:
            c.d.line(c.p(76, y + rh - 4, W - 76, y + rh - 4), fill=LINE, width=2 * mp.S)
    foot(c, d.get("note"))


def s_cards(c, th, d, page, total):
    """items: (タグ, 名前, 説明1, 説明2 or "")。4枚まで"""
    head(c, page, total, d["title"], d.get("sub", ""))
    items = d["items"]
    hh = {1: 900, 2: 470, 3: 300, 4: 215}[len(items)]
    for i, it in enumerate(items):
        tag, name, l1 = it[0], it[1], it[2]
        l2 = it[3] if len(it) > 3 else ""
        y = 240 + i * (hh + 30)
        c.card((40, y, W - 40, y + hh), 30)
        yy = y + 30
        x = 84
        if tag and hh <= 215:   # 低いカードはタグを名前の左に並べる
            f = jp(26, "Black")
            tw = min(c.tw(tag, f), 300) + 36
            c.pill((80, yy + 8, 80 + tw, yy + 56), ACC)
            fit(c, (98, yy + 32), tag, 26, "Black", 300, WHITE, "lm")
            x = 80 + tw + 18
            fit(c, (x, yy + 32), name, 40, "Black", W - 80 - x, INK, "lm")
            fit(c, (86, yy + 100), l1, 27, "Medium", W - 170, SUB, "lm")
            if l2:
                fit(c, (86, yy + 146), l2, 27, "Medium", W - 170, SUB, "lm")
            continue
        if tag:
            f = jp(28, "Black")
            c.pill((80, yy, 80 + min(c.tw(tag, f), W - 220) + 44, yy + 52), ACC)
            fit(c, (102, yy + 26), tag, 28, "Black", W - 220, WHITE, "lm")
            yy += 72
        fit(c, (84, yy + 36), name, 42, "Black", W - 170, INK, "lm")
        fit(c, (86, yy + 92), l1, 27, "Medium", W - 170, SUB, "lm")
        if l2:
            fit(c, (86, yy + 136), l2, 27, "Medium", W - 170, SUB, "lm")
    foot(c, d.get("note"))


def s_tips(c, th, d, page, total):
    head(c, page, total, d.get("title", "行く前に"), d.get("sub", "知っておくと安心"))
    for i, (t, desc) in enumerate(d["tips"]):
        y = 240 + i * 245
        c.card((40, y, W - 40, y + 215), 30)
        c.d.ellipse(c.p(80, y + 60, 156, y + 136), fill=ACC)
        c.text((118, y + 98), str(i + 1), num(48), WHITE, "mm")
        fit(c, (186, y + 80), t, 40, "Black", W - 186 - 80, INK, "lm")
        fit(c, (188, y + 146), desc, 26, "Medium", W - 188 - 70, SUB, "lm")
    foot(c, d.get("note"))


def s_cta(c, th, d, page, total):
    fit(c, (60, 260), d["l1"], 56, "Black", W - 120, WHITE)
    fit(c, (60, 345), d["l2"], 56, "Black", W - 120, WHITE)
    fit(c, (60, 430), d.get("l3", "ブログにまとめています"), 56, "Black", W - 120, yel(th))
    c.card((60, 540, W - 60, 900))
    c.text((100, 610), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    fit(c, (100, 690), d["b1"], 48, "Black", W - 200, INK, "lm")
    fit(c, (100, 760), d["b2"], 48, "Black", W - 200, INK, "lm")
    c.text((100, 840), "プロフィールのリンクから見られます", jp(30, "Medium"), ACC, "lm")
    fit(c, (64, 930), d.get("n1", "内容は変わることがあります。"), 30, "Medium", W - 128, (230, 236, 248))
    fit(c, (64, 975), d.get("n2", "出かける前に公式サイトで確かめてください"), 30, "Medium", W - 128, (230, 236, 248))
    c.chip(60, 1040, d.get("chip", "保存して見比べてね"))
    c.footer()


def s_chart(c, th, d, page, total):
    """図(PNG)をカードに貼る。d: img(パス), big(下の大きい一言), small(補足)"""
    from PIL import Image
    head(c, page, total, d.get("title", "結論"), d.get("sub", ""))
    im = Image.open(d["img"]).convert("RGB")
    w = W - 140
    h = int(im.height * w / im.width)
    c.card((40, 236, W - 40, 236 + h + 30), 30)
    c.im.paste(im.resize((w * mp.S, h * mp.S), Image.LANCZOS), c.p(70, 251))
    y = 236 + h + 30 + 20
    if d.get("big"):
        c.card((40, y, W - 40, y + 150), 30)
        fit(c, (80, y + 52), d["big"], 44, "Black", W - 160, ACC, "lm")
        if d.get("small"):
            fit(c, (82, y + 110), d["small"], 28, "Medium", W - 164, SUB, "lm")
    foot(c, d.get("note"))


TYPES = {"cover": s_cover, "verdict": s_verdict, "rank": s_rank, "list": s_list, "cards": s_cards,
         "tips": s_tips, "cta": s_cta, "chart": s_chart}


def build(spec, out):
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".jpg"):
            os.remove(os.path.join(out, f))
    th = spec.get("theme", "price")
    slides = spec["slides"]
    total = len(slides)
    del WARN[:]
    for i, s in enumerate(slides):
        c = Canvas(W, H, th)
        d = dict(s)
        if "note" not in d and s["type"] not in ("cover", "cta"):
            d["note"] = spec.get("note")
        TYPES[s["type"]](c, th, d, i + 1, total)
        c.save(os.path.join(out, f"{i + 1:02d}.jpg"))
    return list(WARN)


def sheet(out):
    from PIL import Image
    fs = sorted(f for f in os.listdir(out) if f[:2].isdigit() and f.endswith(".jpg"))
    w, h, cols = 360, 450, 4
    rows = (len(fs) + cols - 1) // cols
    s = Image.new("RGB", (w * cols, h * rows), "white")
    for k, f in enumerate(fs):
        s.paste(Image.open(os.path.join(out, f)).resize((w, h)), ((k % cols) * w, (k // cols) * h))
    s.save(os.path.join(out, "一覧.jpg"), quality=85)


if __name__ == "__main__":
    import carousel_themes as T
    spec = T.THEMES[sys.argv[1]]
    if sys.argv[2] == "--queue":
        import json
        key = spec.get("key_date", "2026-12-08") + "_" + sys.argv[1]
        rel = f"docs/sns/carousel/{key}"
        warn = build(spec, os.path.join(mp.ROOT, rel))
        files = sorted(f for f in os.listdir(os.path.join(mp.ROOT, rel)) if f.endswith(".jpg"))
        q = [{"kind": "feed", "title": spec["title"], "images": [f"{mp.PAGES}carousel/{key}/{f}" for f in files],
              "files": [f"{rel}/{f}" for f in files], "caption": spec["caption"], "threads": spec["threads"]}]
        json.dump(q, open(os.path.join(mp.ROOT, "sns", "carousel_queue.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(rel, len(files), "枚", warn)
    else:
        warn = build(spec, sys.argv[2])
        sheet(sys.argv[2])
        print("\n".join(warn) or "ok")
