"""比較表のカルーセル(Instagramの複数枚投稿。1080x1350)を作る。

テーマごとの中身は THEMES_DATA に書く(数字は必ずブログ記事の確認メモ=公式サイトの確認済みの値から。投稿前に公式で再確認)。
画像は自作の図形と文字だけ。公式の写真・ロゴは使わない。

  python sns/make_carousel.py liftticket 出力フォルダ
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_post as mp
from make_post import Canvas, jp, num, INK, SUB

mp.THEMES["price"] = ((24, 40, 84), (64, 112, 196), (196, 214, 238), (238, 244, 252), (226, 104, 36))
W, H = 1080, 1350
ACC = (226, 104, 36)      # 値段の色(オレンジ)
NAVY = (24, 48, 104)

# ---------------------------------------------------------------- テーマ:岐阜のリフト券 安い順
LIFT = {
    "checked": "2026年12月7日",
    # (名前, 地域, 土日祝, 平日, ひとこと)。奥美濃8か所+奥伊吹
    "rows": [
        ("ひるがの高原", "郡上市高鷲町", 5200, 5200, "入場料込み"),
        ("白鳥高原(SWP)", "郡上市白鳥町", 5400, 3500, "平日がお値打ち"),
        ("ホワイトピアたかす", "郡上市高鷲町", 5600, 5600, "金曜は半額"),
        ("鷲ヶ岳", "郡上市高鷲町", 5900, 5900, "火曜は半額"),
        ("ダイナランド(単独券)", "郡上市高鷲町", 5900, 5900, "水曜は半額"),
        ("ウイングヒルズ白鳥", "郡上市白鳥町", 6200, 5200, "平日は1,000円安い"),
        ("めいほう", "郡上市明宝", 6300, 5300, "2月の土日祝は6,500円"),
        ("高鷲スノーパーク", "郡上市高鷲町", 6400, 6400, "ダイナとの共通券"),
        ("グランスノー奥伊吹", "滋賀県米原市", 6500, 4200, "日によって最大7,000円"),
    ],
    "from": {"グランスノー奥伊吹"},   # 日によって値段が変わる(「〜」を付ける)
    "wd_note": {"グランスノー奥伊吹": "日によって5,200円"},
    "half": [  # (曜日, スキー場, 値段, 補足)
        ("火", "鷲ヶ岳", "2,950円", "12/29・2/23を除く"),
        ("水", "ダイナランド(単独券)", "2,950円", "12/30を除く"),
        ("木", "ひるがの高原", "女性はリフト無料", "入場券1,000円が必要"),
        ("金", "ホワイトピアたかす", "2,800円", "子ども1,100円"),
    ],
}


def yen(v):
    return f"{v:,}"


def head(c, page, total, title, sub=""):
    """各ページ上の帯"""
    c.text((60, 92), title, jp(58, "Black"), (255, 255, 255))
    if sub:
        c.text((62, 182), sub, jp(30, "Medium"), (220, 230, 245))
    c.pill((W - 150, 70, W - 56, 118), (255, 255, 255, 60))
    c.text((W - 103, 94), f"{page}/{total}", num(30), (255, 255, 255), "mm")


def foot(c, note):
    c.footer()
    c.text((W - 56, H - 70), note, jp(22, "Medium"), (90, 100, 120), "rm")


def rank_rows(c, rows, start_rank, y0, row_h, vmax):
    """順位・名前・値段・棒グラフ"""
    prev, rank = None, start_rank
    for i, (name, area, we, wd, note) in enumerate(rows):
        y = y0 + i * row_h
        r = rank if we != prev else r_shown
        r_shown, prev, rank = r, we, rank + 1
        col = ACC if r <= 3 else NAVY
        c.d.ellipse(c.p(80, y + 10, 148, y + 78), fill=col)
        c.text((114, y + 44), str(r), num(44), (255, 255, 255), "mm")
        c.text((172, y + 30), name, jp(38, "Black"), INK, "lm")
        c.text((172, y + 72), f"{area}  ・  {note}", jp(24, "Medium"), SUB, "lm")
        c.text((W - (176 if name in LIFT["from"] else 150), y + 44), yen(we), num(64), col, "rm")
        c.text((W - (166 if name in LIFT["from"] else 140), y + 52), "円〜" if name in LIFT["from"] else "円", jp(28, "Bold"), col, "lm")
        bw = (W - 172 - 100) * we / vmax
        c.d.rounded_rectangle(c.p(172, y + 96, 172 + bw, y + 106), 5 * mp.S, fill=col + (90,))


def liftticket(out):
    os.makedirs(out, exist_ok=True)
    rows = LIFT["rows"]
    T = 7
    note = f"料金は{LIFT['checked']}に各公式サイトで確認"

    # 1 表紙
    c = Canvas(W, H, "price")
    c.chip(60, 70, "2026-27シーズン")
    c.text((60, 300), "奥美濃・奥伊吹", jp(76, "Black"), (255, 255, 255))
    c.text((60, 420), "リフト券が", jp(110, "Black"), (255, 255, 255))
    c.text((60, 560), "安いのはどこ?", jp(110, "Black"), (255, 222, 120))
    c.card((60, 740, W - 60, 1000))
    c.text((100, 810), "大人1日券(土日祝)の", jp(40, "Bold"), INK, "lm")
    c.text((100, 870), "安い順ランキング", jp(56, "Black"), ACC, "lm")
    c.text((100, 945), "平日の安い順・曜日の半額デーも", jp(32, "Medium"), SUB, "lm")
    c.chip(60, 1040, "保存して見比べてね")
    c.footer()
    c.save(os.path.join(out, "01.jpg"))

    # 2・3 土日祝ランキング
    vmax = max(r[2] for r in rows)
    for k, part in enumerate((rows[:5], rows[5:])):
        c = Canvas(W, H, "price")
        head(c, 2 + k, T, "土日祝の安い順", "大人1日券")
        c.card((40, 230, W - 40, 1230))
        rank_rows(c, part, 1 + 5 * k, 270, 190, vmax)
        if k == 1:  # 空いた所に共通券の案内
            c.d.rounded_rectangle(c.p(80, 1030, W - 80, 1190), 24 * mp.S, fill=(253, 240, 230))
            c.text((112, 1072), "1日で何か所も滑るなら", jp(28, "Bold"), ACC, "lm")
            c.text((112, 1122), "TAKASU MOUNTAINS共通券 6,900円", jp(36, "Black"), INK, "lm")
            c.text((112, 1166), "高鷲・ダイナ・ひるがの・鷲ヶ岳・ホワイトピアの5か所", jp(24, "Medium"), SUB, "lm")
        foot(c, note)
        c.save(os.path.join(out, f"0{2 + k}.jpg"))

    # 4 平日の安い順
    wd = sorted(rows, key=lambda r: r[3])[:5]
    c = Canvas(W, H, "price")
    head(c, 4, T, "平日なら、ここが安い", "大人1日券(平日)の安い順 上位5か所")
    c.card((40, 230, W - 40, 1230))
    rank_rows(c, [(n, a, w, w, LIFT["wd_note"].get(n, nt)) for n, a, _, w, nt in wd], 1, 270, 190, vmax)
    foot(c, note)
    c.save(os.path.join(out, "04.jpg"))

    # 5 曜日の半額デー
    c = Canvas(W, H, "price")
    head(c, 5, T, "曜日で安くなる日", "奥美濃の「半額デー」(大人1日券)")
    for i, (d, name, price, sub) in enumerate(LIFT["half"]):
        y = 240 + i * 235
        c.card((40, y, W - 40, y + 205), 30)
        c.d.ellipse(c.p(80, y + 42, 200, y + 162), fill=ACC)
        c.text((140, y + 102), d, jp(64, "Black"), (255, 255, 255), "mm")
        c.text((236, y + 64), name, jp(40, "Black"), INK, "lm")
        if price.endswith("円") and price[:-1].replace(",", "").isdigit():
            c.text((236, y + 132), price[:-1], num(76), ACC, "lm")
            c.text((236 + c.tw(price[:-1], num(76)) + 8, y + 142), "円", jp(32, "Bold"), ACC, "lm")
        else:
            c.text((236, y + 132), price, jp(52, "Black"), ACC, "lm")
        c.text((W - 80, y + 160), sub, jp(24, "Medium"), SUB, "rm")
    foot(c, note)
    c.save(os.path.join(out, "05.jpg"))

    # 6 まとめ
    picks = [("土日祝に安く", "ひるがの高原", "土日祝も5,200円(入場料込み)で一番お値打ち"),
             ("平日に行けるなら", "白鳥高原(SWP)", "平日3,500円。9か所の中で一番安い"),
             ("大きいゲレンデをお値打ちに", "曜日の半額デー", "鷲ヶ岳(火)・ダイナ(水)が2,950円")]
    c = Canvas(W, H, "price")
    head(c, 6, T, "迷ったらここ", "目的別のおすすめ")
    for i, (lab, name, why) in enumerate(picks):
        y = 240 + i * 320
        c.card((40, y, W - 40, y + 290), 30)
        c.pill((80, y + 36, 80 + c.tw(lab, jp(30, "Black")) + 48, y + 92), ACC)
        c.text((104, y + 64), lab, jp(30, "Black"), (255, 255, 255), "lm")
        c.text((84, y + 150), name, jp(54, "Black"), INK, "lm")
        c.text((86, y + 226), why, jp(30, "Medium"), SUB, "lm")
    foot(c, note)
    c.save(os.path.join(out, "06.jpg"))

    # 7 案内
    c = Canvas(W, H, "price")
    c.text((60, 260), "子ども・シニアの料金、", jp(56, "Black"), (255, 255, 255))
    c.text((60, 345), "共通券、早割は", jp(56, "Black"), (255, 255, 255))
    c.text((60, 430), "ブログにまとめています", jp(56, "Black"), (255, 222, 120))
    c.card((60, 540, W - 60, 900))
    c.text((100, 610), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    c.text((100, 690), "岐阜のスキー場", jp(48, "Black"), INK, "lm")
    c.text((100, 760), "リフト券料金一覧", jp(48, "Black"), INK, "lm")
    c.text((W - 100, 760), "奥伊吹は個別の記事", jp(26, "Medium"), SUB, "rm")
    c.text((100, 840), "プロフィールのリンクから見られます", jp(30, "Medium"), ACC, "lm")
    c.chip(60, 1040, "料金は変わることがあります")
    c.text((64, 930), "出かける前に、各スキー場の公式サイトで", jp(30, "Medium"), (230, 236, 248))
    c.text((64, 975), "最新の料金を確かめてください", jp(30, "Medium"), (230, 236, 248))
    c.footer()
    c.save(os.path.join(out, "07.jpg"))


CAPTIONS = {
    "liftticket": {
        "title": "カルーセル:奥美濃・奥伊吹のリフト券 安い順",
        "caption": """奥美濃・奥伊吹 リフト券の安い順ランキング【2026-27】

大人1日券(土日祝)で比べると…
1位 ひるがの高原 5,200円(入場料込み)
2位 白鳥高原(SWP) 5,400円
3位 ホワイトピアたかす 5,600円

平日なら白鳥高原(SWP)が3,500円、グランスノー奥伊吹が4,200円から。
鷲ヶ岳(火曜)とダイナランド(水曜)は半額デーで2,950円です。

子ども・シニア料金、共通券、早割はブログにまとめています。
プロフィールのリンクから見てください。

📌 保存しておくと、行き先を決めるときに見比べられます
※料金は{checked}に各公式サイトで確認。奥伊吹は日によって料金が変わります。出かける前に公式サイトで確かめてください

#奥美濃 #奥伊吹 #岐阜スキー場 #リフト券 #郡上 #スキー #スノボ #スノーボード #名古屋スキー #東海スキー #ひるがの高原スキー場 #鷲ヶ岳スキー場 #ダイナランド #高鷲スノーパーク #スキー場比較""",
        "threads": """奥美濃・奥伊吹、リフト券が安いのはどこ?(2026-27・大人1日券)
土日祝:ひるがの高原5,200円、白鳥高原(SWP)5,400円、ホワイトピアたかす5,600円
平日:白鳥高原3,500円、奥伊吹4,200円〜
半額デー:鷲ヶ岳(火)・ダイナランド(水)2,950円、ホワイトピアたかす(金)2,800円
一覧はブログで→ https://tokai-ski-snowboard.com/information/gifu-liftticket-price/
※料金は{checked}の確認。最新は公式サイトで""",
    },
}
BUILD = {"liftticket": (liftticket, LIFT)}


def queue(theme):
    """docs/sns/carousel/{日付}_{テーマ}/ に画像を作り、確認用Issueのための sns/carousel_queue.json を書く"""
    from datetime import datetime
    import json
    fn, data = BUILD[theme]
    key = datetime.now().strftime("%Y-%m-%d") + "_" + theme
    rel = f"docs/sns/carousel/{key}"
    out = os.path.join(mp.ROOT, rel)
    fn(out)
    files = sorted(f for f in os.listdir(out) if f.endswith(".jpg"))
    c = CAPTIONS[theme]
    q = [{"kind": "feed", "title": c["title"], "images": [f"{mp.PAGES}carousel/{key}/{f}" for f in files],
          "files": [f"{rel}/{f}" for f in files],
          "caption": c["caption"].replace("{checked}", data["checked"]),
          "threads": c["threads"].replace("{checked}", data["checked"])}]
    json.dump(q, open(os.path.join(mp.ROOT, "sns", "carousel_queue.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(rel, len(files), "枚")


if __name__ == "__main__":
    if sys.argv[2] == "--queue":
        queue(sys.argv[1])
    else:
        BUILD[sys.argv[1]][0](sys.argv[2])
