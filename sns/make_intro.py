"""一度だけ使う画像:自己紹介の投稿(1080x1350)と、プロフィールのアイコン(1080x1080)
使い方: python sns/make_intro.py
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_post import Canvas, jp, num, INK, SUB, S, ROOT, OUT_DIR, PAGES, QUEUE  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def icon_mark(d, cx, cy, r, s=1):
    """山と雪の結晶のマーク(自作)"""
    p = lambda *v: [x * s for x in v]
    d.polygon(p(cx - r, cy + r * .55, cx - r * .25, cy - r * .45, cx + r * .1, cy + r * .05, cx + r * .4, cy - r * .25, cx + r, cy + r * .55), fill=(255, 255, 255))
    d.polygon(p(cx - r * .25, cy - r * .45, cx - r * .45, cy - r * .18, cx - r * .33, cy - r * .1, cx - r * .25, cy - r * .2, cx - r * .12, cy - r * .08, cx - r * .05, cy - r * .2), fill=(190, 214, 240))
    sx, sy, sr = cx + r * .45, cy - r * .7, r * .2
    for k in range(6):
        a = math.pi / 3 * k + math.pi / 6
        d.line(p(sx, sy, sx + sr * math.cos(a), sy + sr * math.sin(a)), fill=(229, 83, 26), width=int(r * .06 * s))


def make_intro(path):
    c = Canvas(1080, 1350, "story")
    c.chip(56, 60, "はじめまして")
    c.text((60, 170), "名古屋から行く", jp(84, "Black"), (255, 255, 255))
    c.text((60, 280), "東海のスキー場情報", jp(84, "Black"), (255, 255, 255))
    c.text((64, 400), "ブログ「東海地方スキー・スノボ情報局」の公式アカウントです", jp(30, "Bold"), (220, 232, 248))
    c.card((40, 470, 1040, 1180))
    rows = [
        ("毎朝", "今日の奥美濃", "積雪・リフト・コースとオープン予定を\nストーリーズで毎朝お届け"),
        ("速報", "オープン情報", "スキー場が営業を始めた日に\nその日の状況をまとめて投稿"),
        ("速報", "新雪のお知らせ", "まとまった雪が降った朝に\nアメダスと各スキー場の積雪を投稿"),
    ]
    y = 500
    for i, (tag, head, body) in enumerate(rows):
        if i:
            c.d.line(c.p(80, y, 1000, y), fill=(225, 230, 238), width=2 * S)
        c.pill((80, y + 40, 200, y + 96), (30, 80, 170) if tag == "毎朝" else (229, 83, 26))
        c.text((140, y + 68), tag, jp(30, "Black"), (255, 255, 255), "mm")
        c.text((236, y + 66), head, jp(46, "Black"), INK, "lm")
        for k, line in enumerate(body.split("\n")):
            c.text((236, y + 128 + k * 44), line, jp(30, "Medium"), SUB, "lm")
        y += 205
    c.text((540, 1138), "数字は各スキー場の公式サイトと気象庁の発表から", jp(26, "Bold"), (30, 80, 170), "mm")
    c.card((140, 1205, 940, 1275), r=35)
    c.text((540, 1240), "奥美濃 積雪マップは プロフィールのリンクから", jp(30, "Black"), (30, 80, 170), "mm")
    c.save(path)


def make_icon(path):
    W = 1080
    im = Image.new("RGB", (W * S, W * S))
    d = ImageDraw.Draw(im)
    for y in range(W * S):  # 紺のグラデーション
        k = y / (W * S)
        d.line([(0, y), (W * S, y)], fill=(int(20 + 30 * k), int(44 + 60 * k), int(92 + 90 * k)))
    icon_mark(d, 540, 470, 300, S)
    f = jp(118, "Black")
    d.text((540 * S, 850 * S), "東海スキー", font=f, fill=(255, 255, 255), anchor="mm")
    im.resize((W, W), Image.LANCZOS).save(path, "JPEG", quality=92)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    make_intro(os.path.join(OUT_DIR, "intro.jpg"))
    make_icon(os.path.join(ROOT, "sns", "profile_icon.jpg"))
    cap = "\n".join([
        "はじめまして。ブログ「東海地方スキー・スノボ情報局」の公式アカウントです。",
        "",
        "名古屋から日帰り・1泊で行ける、奥美濃(郡上・高鷲・白鳥)を中心とした東海地方のスキー場の情報を発信します。",
        "",
        "・毎朝:ストーリーズ「今日の奥美濃」(積雪・リフト・コース・オープン予定)",
        "・スキー場がオープンした日:その日の状況",
        "・まとまった雪が降った朝:新雪のお知らせ",
        "",
        "数字は各スキー場の公式サイトと気象庁の発表をもとにしています。最新の情報は公式サイトでも確認してください。",
        "",
        "8つのスキー場の積雪とオープン状況をまとめた「奥美濃 積雪マップ」は、プロフィールのリンクから見られます。",
        "",
        "#奥美濃 #岐阜スキー場 #郡上 #高鷲 #スキー #スノーボード #名古屋から日帰り #東海スキー",
    ])
    json.dump([{"kind": "feed", "title": "自己紹介の投稿(最初の1枚)", "image": PAGES + "intro.jpg", "file": "docs/sns/intro.jpg", "caption": cap}],
              open(QUEUE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok")
