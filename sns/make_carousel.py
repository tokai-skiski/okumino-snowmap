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


# ---------------------------------------------------------------- テーマ:早割リフト券の締め切り
HAYA = {
    "checked": "2026年12月7日",
    # (締め切り, 曜日, スキー場, 早割, 通常, 補足)
    "rows": [
        ("12/13", "日", "ウイングヒルズ白鳥", 4200, "6,200円", "3枚セットなら1枚4,100円"),
        ("12/15", "火", "鷲ヶ岳", 4200, "5,900円", ""),
        ("12/18", "金", "めいほう", 4600, "6,300〜6,500円", "12/12から延長"),
        ("12/20", "日", "ひるがの高原", 3700, "5,200円", "スマホの電子チケット"),
    ],
}


def hayawari(out):
    os.makedirs(out, exist_ok=True)
    T = 5
    note = f"{HAYA['checked']}に各公式サイトとSURF&SNOWで確認"

    c = Canvas(W, H, "price")
    c.chip(60, 70, "2026-27シーズン")
    c.text((60, 300), "奥美濃・奥伊吹", jp(76, "Black"), (255, 255, 255))
    c.text((60, 420), "早割リフト券", jp(110, "Black"), (255, 255, 255))
    c.text((60, 560), "締め切り迫る", jp(110, "Black"), (255, 222, 120))
    c.card((60, 740, W - 60, 1000))
    c.text((100, 810), "12/13から順に販売終了", jp(40, "Bold"), INK, "lm")
    c.text((100, 870), "最大2,000円お得", jp(56, "Black"), ACC, "lm")
    c.text((100, 945), "締め切り・価格・買える場所まとめ", jp(32, "Medium"), SUB, "lm")
    c.chip(60, 1040, "買い忘れ防止に保存してね")
    c.footer()
    c.save(os.path.join(out, "01.jpg"))

    # 2 締め切りが近い順
    c = Canvas(W, H, "price")
    head(c, 2, T, "締め切りが近い順", "大人1日券の早割(通常との差)")
    c.card((40, 230, W - 40, 1230))
    for i, (d, wd, name, price, reg, sub) in enumerate(HAYA["rows"]):
        y = 262 + i * 240
        c.d.rounded_rectangle(c.p(76, y + 8, 236, y + 150), 22 * mp.S, fill=ACC if i == 0 else NAVY)
        c.text((156, y + 66), d, num(58), (255, 255, 255), "mm")
        c.text((156, y + 122), f"({wd})まで", jp(26, "Bold"), (255, 255, 255), "mm")
        c.text((268, y + 40), name, jp(40, "Black"), INK, "lm")
        c.text((268, y + 104), yen(price), num(70), ACC, "lm")
        x = 268 + c.tw(yen(price), num(70)) + 8
        c.text((x, y + 114), "円", jp(30, "Bold"), ACC, "lm")
        c.text((x + 50, y + 112), f"通常 {reg}", jp(26, "Medium"), SUB, "lm")
        if sub:
            c.text((268, y + 162), sub, jp(24, "Medium"), SUB, "lm")
        if i < 3:
            c.d.line(c.p(76, y + 205, W - 76, y + 205), fill=(225, 230, 238), width=2 * mp.S)
    foot(c, note)
    c.save(os.path.join(out, "02.jpg"))

    # 3 そのほかのスキー場
    c = Canvas(W, H, "price")
    head(c, 3, T, "そのほかのスキー場は?", "早割の案内がない・終わったところ")
    items = [("まだ間に合う", "ホワイトピアたかす", "早割3,800円(通常5,600円)。SURF&SNOWで3/28まで", ACC),
             ("終了", "高鷲スノーパーク・ダイナランド", "共通券の早割は12/4で終わりました", (140, 148, 164)),
             ("早割の案内なし", "白鳥高原(SWP)", "代わりに平日の1日券が3,500円とお値打ち", NAVY),
             ("早割の案内なし", "グランスノー奥伊吹", "12/18は女性、12/22は男性の1日券が2,500円", NAVY)]
    for i, (lab, name, why, col) in enumerate(items):
        y = 240 + i * 245
        c.card((40, y, W - 40, y + 215), 30)
        c.pill((80, y + 30, 80 + c.tw(lab, jp(28, "Black")) + 44, y + 82), col)
        c.text((102, y + 56), lab, jp(28, "Black"), (255, 255, 255), "lm")
        c.text((84, y + 128), name, jp(42, "Black"), INK, "lm")
        c.text((86, y + 182), why, jp(27, "Medium"), SUB, "lm")
    foot(c, note)
    c.save(os.path.join(out, "03.jpg"))

    # 4 どこで買える?
    c = Canvas(W, H, "price")
    head(c, 4, T, "どこで買える?", "主な買い方")
    items = [("SURF&SNOW(ネット)", "ウイング・鷲ヶ岳・めいほう・ひるがの・ホワイトピア", "紙のチケットは送料がかかる。電子チケットもある"),
             ("めいほう公式のWEBチケット", "めいほう", "公式サイトの「WEBチケット」から"),
             ("スポーツデポ・アルペンの店頭", "ウイングヒルズ白鳥(3枚セットも)", "アソビュー(ネット)でも買える")]
    for i, (lab, who, why) in enumerate(items):
        y = 240 + i * 320
        c.card((40, y, W - 40, y + 290), 30)
        c.text((84, y + 70), lab, jp(44, "Black"), INK, "lm")
        c.text((84, y + 150), who, jp(32, "Bold"), ACC, "lm")
        c.text((86, y + 222), why, jp(28, "Medium"), SUB, "lm")
    foot(c, note)
    c.save(os.path.join(out, "04.jpg"))

    # 5 案内
    c = Canvas(W, H, "price")
    c.text((60, 260), "使える日や子ども料金、", jp(56, "Black"), (255, 255, 255))
    c.text((60, 345), "早割以外の安く買う方法は", jp(56, "Black"), (255, 255, 255))
    c.text((60, 430), "ブログにまとめています", jp(56, "Black"), (255, 222, 120))
    c.card((60, 540, W - 60, 900))
    c.text((100, 610), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    c.text((100, 690), "岐阜のスキー場の", jp(48, "Black"), INK, "lm")
    c.text((100, 760), "早割リフト券まとめ", jp(48, "Black"), INK, "lm")
    c.text((100, 840), "プロフィールのリンクから見られます", jp(30, "Medium"), ACC, "lm")
    c.text((64, 930), "買う前に、使える期間や除外日を", jp(30, "Medium"), (230, 236, 248))
    c.text((64, 975), "販売ページで確かめてください", jp(30, "Medium"), (230, 236, 248))
    c.chip(60, 1040, "締め切りは延びることも早まることも")
    c.footer()
    c.save(os.path.join(out, "05.jpg"))


# ---------------------------------------------------------------- テーマ:ナイター
NIGHT = {"checked": "2026年12月7日"}


def info_card(c, y, h, title, rows, tag=None, tagcol=None):
    """見出し+「項目:内容」の行を並べたカード"""
    c.card((40, y, W - 40, y + h), 30)
    x = 84
    if tag:
        tw = c.tw(tag, jp(26, "Black")) + 40
        c.pill((x, y + 32, x + tw, y + 80), tagcol or ACC)
        c.text((x + 20, y + 56), tag, jp(26, "Black"), (255, 255, 255), "lm")
        c.text((x + tw + 18, y + 56), title, jp(42, "Black"), INK, "lm")
    else:
        c.text((x, y + 56), title, jp(42, "Black"), INK, "lm")
    for i, (k, v) in enumerate(rows):
        yy = y + 126 + i * 56
        c.text((x, yy), k, jp(27, "Bold"), SUB, "lm")
        c.text((x + 190, yy), v, jp(30, "Bold"), INK, "lm")


def night(out):
    os.makedirs(out, exist_ok=True)
    T = 6
    note = f"{NIGHT['checked']}に各公式サイトで確認"

    c = Canvas(W, H, "story")
    c.chip(60, 70, "2026-27シーズン")
    c.text((60, 300), "名古屋から行ける", jp(76, "Black"), (255, 255, 255))
    c.text((60, 420), "ナイター", jp(120, "Black"), (255, 255, 255))
    c.text((60, 560), "スキー場", jp(110, "Black"), (255, 222, 120))
    c.card((60, 740, W - 60, 1000))
    c.text((100, 810), "奥美濃でナイターがあるのは", jp(40, "Bold"), INK, "lm")
    c.text((100, 870), "ダイナと鷲ヶ岳だけ", jp(56, "Black"), ACC, "lm")
    c.text((100, 945), "時間・料金・営業日をまとめました", jp(32, "Medium"), SUB, "lm")
    c.chip(60, 1040, "保存して見比べてね")
    c.footer()
    c.save(os.path.join(out, "01.jpg"))

    # 2 一覧
    c = Canvas(W, H, "story")
    head(c, 2, T, "ナイターの5か所", "名古屋駅から車で近い順")
    rows = [("鷲ヶ岳", "岐阜・郡上", "約1時間24分", "16:00-22:30", "決まった日", "3,900円"),
            ("余呉高原YAP", "滋賀・長浜", "約1時間28分", "18:00-22:00", "1/23からの毎週土曜", "4,100円"),
            ("ダイナランド", "岐阜・郡上", "約1時間30分", "18:00-23:00", "12/26〜3/21の毎日", "3,900円"),
            ("伊那スキーリゾート", "長野・伊那", "約2時間3分", "18:00-21:00/23:00", "決まった日", "3,300円〜"),
            ("白樺湖ロイヤルヒル", "長野・茅野", "約3時間", "17:30-21:30", "12/18からの金土日など", "3,500円")]
    for i, (name, area, t, hr, days, price) in enumerate(rows):
        y = 232 + i * 199
        c.card((40, y, W - 40, y + 184), 26)
        c.text((80, y + 40), name, jp(36, "Black"), INK, "lm")
        c.text((80 + c.tw(name, jp(36, "Black")) + 16, y + 45), f"{area}  {t}", jp(23, "Medium"), SUB, "lm")
        c.text((80, y + 100), hr, num(48), NAVY, "lm")
        c.text((80, y + 152), days, jp(27, "Bold"), INK, "lm")
        c.text((W - 80, y + 148), price, jp(40, "Black"), ACC, "rm")
        c.text((W - 80, y + 98), "ナイター券(大人)", jp(21, "Medium"), SUB, "rm")
    foot(c, note)
    c.save(os.path.join(out, "02.jpg"))

    # 3 ダイナランド
    c = Canvas(W, H, "story")
    head(c, 3, T, "ダイナランド", "「ヨルダイナ」毎日23時まで")
    info_card(c, 240, 520, "毎日ナイター", [("期間", "12/26〜3/21の毎日"), ("", "(12/31・1/1は休み)"),
                                          ("時間", "18:00〜23:00"), ("", "(リフトの最終は22:30)"), ("ナイター券", "大人3,900円・子ども1,400円"),
                                          ("", "")], "毎日", ACC)
    info_card(c, 790, 400, "お得な券と花火", [("21時から", "レイトナイター券 2,500円"), ("昼から通し", "午後ナイター券 5,700円"),
                                           ("花火", "1/16(土)・2/12(金)・3/13(土)"), ("", "20時ごろから(予定)")])
    foot(c, note)
    c.save(os.path.join(out, "03.jpg"))

    # 4 鷲ヶ岳
    c = Canvas(W, H, "story")
    head(c, 4, T, "鷲ヶ岳", "2月の土曜はオールナイト")
    info_card(c, 240, 520, "決まった日にナイター", [("営業日", "公式の営業カレンダーで確認"), ("時間", "16:00〜22:30"),
                                               ("", "(第1クワッドリフトだけ)"), ("ナイター券", "大人3,900円・子ども1,200円"),
                                               ("昼から通し", "午後&ナイター券 5,400円")], "日程注意", NAVY)
    info_card(c, 790, 400, "オールナイト", [("日", "2月の毎週土曜日"), ("券", "オールナイト券 5,600円"),
                                         ("", "(16:00〜翌朝6:00)"), ("", "")], "2月", ACC)
    foot(c, note)
    c.save(os.path.join(out, "04.jpg"))

    # 5 行く前に
    c = Canvas(W, H, "story")
    head(c, 5, T, "ナイターに行く前に", "知っておくと安心")
    tips = [("夕方はリフトが止まる", "ダイナとYAPは16:30〜18:00、整備のためリフト休止"),
            ("営業日を確認", "毎日はダイナだけ。ほかは決まった日・曜日だけ"),
            ("天気で中止もある", "当日、公式サイトやSNSで確かめてから出発"),
            ("ほかはナイターなし", "高鷲・ひるがの・めいほう・ホワイトピア・白鳥高原・奥伊吹")]
    for i, (t, d) in enumerate(tips):
        y = 240 + i * 245
        c.card((40, y, W - 40, y + 215), 30)
        c.d.ellipse(c.p(80, y + 60, 156, y + 136), fill=ACC)
        c.text((118, y + 98), str(i + 1), num(48), (255, 255, 255), "mm")
        c.text((186, y + 80), t, jp(40, "Black"), INK, "lm")
        c.text((188, y + 146), d, jp(26, "Medium"), SUB, "lm")
    foot(c, "ウイングは土曜の一部だけ18時まで(ナイターではない)")
    c.save(os.path.join(out, "05.jpg"))

    # 6 案内
    c = Canvas(W, H, "story")
    c.text((60, 260), "ナイターの楽しみ方や、", jp(56, "Black"), (255, 255, 255))
    c.text((60, 345), "泊まって夜も滑れる宿は", jp(56, "Black"), (255, 255, 255))
    c.text((60, 430), "ブログにまとめています", jp(56, "Black"), (255, 222, 120))
    c.card((60, 540, W - 60, 900))
    c.text((100, 610), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    c.text((100, 690), "名古屋から行ける", jp(48, "Black"), INK, "lm")
    c.text((100, 760), "ナイタースキー場", jp(48, "Black"), INK, "lm")
    c.text((100, 840), "プロフィールのリンクから見られます", jp(30, "Medium"), ACC, "lm")
    c.text((64, 930), "夜の雪道は凍りやすいので、", jp(30, "Medium"), (230, 236, 248))
    c.text((64, 975), "帰りの運転は時間に余裕をもって", jp(30, "Medium"), (230, 236, 248))
    c.chip(60, 1040, "営業日と時間は公式サイトで確認を")
    c.footer()
    c.save(os.path.join(out, "06.jpg"))


# ---------------------------------------------------------------- テーマ:キッズパーク・雪遊び
KIDS = {
    "checked": "2026年12月7日",
    # (スキー場, エリア名, 入場料, リフト券を買うと, ソリ, 動く歩道)
    "rows": [
        ("ホワイトピアたかす", "キッズピア", "無料", "", "持ち込み", ""),
        ("白鳥高原(SWP)", "キッズエリア", "無料", "", "", ""),
        ("ひるがの高原", "キッズランド", "1,000円", "リフト券に込み", "", ""),
        ("高鷲スノーパーク", "ユキノス", "1,000円", "リフト券で無料", "無料", "あり"),
        ("鷲ヶ岳", "ホワイトアドベンチャー", "1,000円", "", "無料", ""),
        ("ダイナランド", "Baboon", "1,000円", "子どもは半額", "無料", "あり"),
        ("めいほう", "スノーランド", "1,300円", "リフト券で無料", "無料", "あり"),
        ("ウイングヒルズ白鳥", "キッズパーク", "1,500円", "リフト券で無料", "", "屋根付き"),
        ("グランスノー奥伊吹", "キッズパーク", "1,500円〜", "リフト券に込み", "無料", "トンネル付き"),
    ],
}


def kids(out):
    os.makedirs(out, exist_ok=True)
    T = 6
    note = f"{KIDS['checked']}に各公式サイトで確認"
    th = "open"

    c = Canvas(W, H, th)
    c.chip(60, 70, "2026-27シーズン")
    c.text((60, 300), "奥美濃・奥伊吹", jp(76, "Black"), (255, 255, 255))
    c.text((60, 420), "子どもと雪遊び", jp(104, "Black"), (255, 255, 255))
    c.text((60, 560), "どこがいい?", jp(110, "Black"), (255, 240, 150))
    c.card((60, 740, W - 60, 1000))
    c.text((100, 810), "キッズパーク9か所を比較", jp(40, "Bold"), INK, "lm")
    c.text((100, 870), "無料で遊べる所も", jp(56, "Black"), ACC, "lm")
    c.text((100, 945), "入場料・ソリ・動く歩道まとめ", jp(32, "Medium"), SUB, "lm")
    c.chip(60, 1040, "保存して見比べてね")
    c.footer()
    c.save(os.path.join(out, "01.jpg"))

    # 2 一覧
    c = Canvas(W, H, th)
    head(c, 2, T, "入場料の安い順", "キッズパーク・雪遊びエリア(1人)")
    c.card((40, 230, W - 40, 1225))
    for i, (name, area, fee, lift, sled, walk) in enumerate(KIDS["rows"]):
        y = 252 + i * 108
        c.text((76, y + 34), name, jp(32, "Black"), INK, "lm")
        c.text((76, y + 76), area, jp(23, "Medium"), SUB, "lm")
        col = ACC if fee == "無料" else NAVY
        c.text((W - 76, y + 38), fee, jp(36, "Black"), col, "rm")
        if lift:
            f = jp(21, "Bold")
            tw = c.tw(lift, f) + 24
            c.pill((W - 76 - tw, y + 62, W - 76, y + 92), (226, 244, 236))
            c.text((W - 76 - tw / 2, y + 77), lift, f, (20, 120, 86), "mm")
        if i < 8:
            c.d.line(c.p(76, y + 104, W - 76, y + 104), fill=(228, 232, 238), width=2 * mp.S)
    foot(c, "ダイナは昨季の料金(今季は発表待ち)")
    c.save(os.path.join(out, "02.jpg"))

    # 3 無料で遊べる
    c = Canvas(W, H, th)
    head(c, 3, T, "無料で遊べる2か所", "雪遊びだけの日にもおすすめ")
    info_card(c, 240, 450, "ホワイトピアたかす", [("エリア", "キッズピア"), ("入場料", "無料"), ("時間", "9:00〜16:00"),
                                              ("ソリ", "持ち込み(金属エッジは不可)")], "無料", ACC)
    info_card(c, 720, 330, "白鳥高原(SWP)", [("エリア", "キッズエリア"), ("入場料", "無料"), ("", "")], "無料", ACC)
    foot(c, "白鳥高原は12/10まで休業、12/11から営業再開の予定")
    c.save(os.path.join(out, "03.jpg"))

    # 4 ソリと動く歩道
    c = Canvas(W, H, th)
    head(c, 4, T, "ソリと動く歩道", "小さい子も登りがラク")
    c.card((40, 240, W - 40, 700), 30)
    c.text((84, 300), "ソリを無料で借りられる", jp(40, "Black"), INK, "lm")
    for i, t in enumerate(["高鷲スノーパーク(ユキノス)", "鷲ヶ岳(ホワイトアドベンチャー)", "ダイナランド(Baboon)", "めいほう(スノーランド)", "グランスノー奥伊吹"]):
        c.text((100, 380 + i * 62), "✓ " + t, jp(32, "Bold"), (40, 48, 64), "lm")
    c.card((40, 730, W - 40, 1190), 30)
    c.text((84, 790), "動く歩道がある", jp(40, "Black"), INK, "lm")
    for i, t in enumerate(["ウイングヒルズ白鳥(屋根付き)", "グランスノー奥伊吹(トンネル付き)", "高鷲スノーパーク", "ダイナランド", "めいほう"]):
        c.text((100, 870 + i * 62), "✓ " + t, jp(32, "Bold"), (40, 48, 64), "lm")
    foot(c, note)
    c.save(os.path.join(out, "04.jpg"))

    # 5 迷ったらここ
    picks = [("親も滑るなら", "リフト券で無料・込みの所", "高鷲・めいほう・ウイング・ひるがの・奥伊吹"),
             ("雪遊びだけなら", "無料のホワイトピア・白鳥高原", "ソリは持っていくと安心"),
             ("ソリ遊びたっぷり", "ダイナのBaboon", "6種類のソリを無料で貸し出し(昨季)")]
    c = Canvas(W, H, th)
    head(c, 5, T, "迷ったらここ", "目的別のおすすめ")
    for i, (lab, name, why) in enumerate(picks):
        y = 240 + i * 320
        c.card((40, y, W - 40, y + 290), 30)
        c.pill((80, y + 36, 80 + c.tw(lab, jp(30, "Black")) + 48, y + 92), ACC)
        c.text((104, y + 64), lab, jp(30, "Black"), (255, 255, 255), "lm")
        c.text((84, y + 150), name, jp(46, "Black"), INK, "lm")
        c.text((86, y + 226), why, jp(28, "Medium"), SUB, "lm")
    foot(c, note)
    c.save(os.path.join(out, "05.jpg"))

    # 6 案内
    c = Canvas(W, H, th)
    c.text((60, 260), "対象年齢やソリの料金、", jp(56, "Black"), (255, 255, 255))
    c.text((60, 345), "子連れにおすすめの宿は", jp(56, "Black"), (255, 255, 255))
    c.text((60, 430), "ブログにまとめています", jp(56, "Black"), (255, 240, 150))
    c.card((60, 540, W - 60, 900))
    c.text((100, 610), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    c.text((100, 690), "名古屋から日帰りで行ける", jp(48, "Black"), INK, "lm")
    c.text((100, 760), "雪遊び・ソリスポット", jp(48, "Black"), INK, "lm")
    c.text((100, 840), "プロフィールのリンクから見られます", jp(30, "Medium"), ACC, "lm")
    c.text((64, 930), "エリアの営業開始は12月下旬が多めです。", jp(30, "Medium"), (240, 250, 246))
    c.text((64, 975), "出かける前に公式サイトで確かめてください", jp(30, "Medium"), (240, 250, 246))
    c.chip(60, 1040, "防水の手袋と着替えを忘れずに")
    c.footer()
    c.save(os.path.join(out, "06.jpg"))


# ---------------------------------------------------------------- テーマ:年末年始
NEWYEAR = {
    "checked": "2026年12月7日",
    # (スキー場, 年末年始の営業時間, 補足, 早朝, ナイター)
    "rows": [
        ("ダイナランド", "6:00-16:30", "1/1は7:00から", True, True),
        ("ホワイトピアたかす", "7:00-16:30", "6日間とも早朝営業", True, False),
        ("鷲ヶ岳", "8:00-16:30", "早朝・ナイターは日による", True, True),
        ("高鷲スノーパーク", "8:00-16:30", "オープン日は未定", False, False),
        ("ひるがの高原", "8:00-16:30", "12/23オープン予定", False, False),
        ("めいほう", "8:00-16:30", "12/19オープン予定", False, False),
        ("白鳥高原(SWP)", "8:00-16:30", "", False, False),
        ("ウイングヒルズ白鳥", "8:00-", "1/2(土)は一部18時まで", False, False),
        ("グランスノー奥伊吹", "8:00-17:00", "", False, False),
    ],
    "days": [("12/29", "火"), ("12/30", "水"), ("12/31", "木"), ("1/1", "金"), ("1/2", "土"), ("1/3", "日")],
    # (スキー場, 種類, 時間, 6日分の表示。""=なし)
    "grid": [
        ("ダイナランド", "早朝", "6:00から", ["○", "○", "○", "7時", "○", "○"]),
        ("ダイナランド", "ナイター", "23:00まで", ["○", "○", "", "", "○", "○"]),
        ("鷲ヶ岳", "早朝", "6:00から", ["○", "○", "○", "", "○", "○"]),
        ("鷲ヶ岳", "ナイター", "22:30まで", ["○", "○", "", "", "○", "○"]),
        ("ホワイトピア", "早朝", "7:00から", ["○", "○", "○", "○", "○", "○"]),
    ],
    # (スキー場, 土日祝料金になる日)
    "price": [
        ("ダイナランド", "12/29〜1/3"),
        ("鷲ヶ岳", "12/29〜1/3"),
        ("ホワイトピアたかす", "12/29〜1/3"),
        ("ウイングヒルズ白鳥", "12/29〜1/3"),
        ("高鷲スノーパーク", "12/29〜1/1"),
        ("めいほう", "12/30〜1/3"),
        ("白鳥高原(SWP)", "12/28〜1/5"),  # 公式は「祝日料金」
    ],
}


def newyear(out):
    os.makedirs(out, exist_ok=True)
    T = 6
    note = f"{NEWYEAR['checked']}に各公式サイトで確認"
    th = "price"

    # 1 表紙
    c = Canvas(W, H, th)
    c.chip(60, 70, "2026-27シーズン")
    c.text((60, 300), "奥美濃・奥伊吹", jp(76, "Black"), (255, 255, 255))
    c.text((60, 420), "年末年始の", jp(110, "Black"), (255, 255, 255))
    c.text((60, 560), "スキー場どうする?", jp(100, "Black"), (255, 222, 120))
    c.card((60, 740, W - 60, 1000))
    c.text((100, 810), "12/29(火)〜1/3(日)の", jp(40, "Bold"), INK, "lm")
    c.text((100, 870), "営業時間・早朝・ナイター", jp(52, "Black"), ACC, "lm")
    c.text((100, 945), "大晦日と元日に滑れる時間もまとめました", jp(30, "Medium"), SUB, "lm")
    c.chip(60, 1040, "予定を立てるときのために保存してね")
    c.footer()
    c.save(os.path.join(out, "01.jpg"))

    # 2 営業時間の一覧
    c = Canvas(W, H, th)
    head(c, 2, T, "年末年始の営業時間", "12/29〜1/3(早朝営業がある所が上)")
    c.card((40, 230, W - 40, 1225))
    for i, (name, hr, sub, early, night) in enumerate(NEWYEAR["rows"]):
        y = 250 + i * 108
        c.text((76, y + 34), name, jp(32, "Black"), INK, "lm")
        if sub:
            c.text((76, y + 76), sub, jp(23, "Medium"), SUB, "lm")
        col = ACC if early else NAVY
        c.text((W - 76, y + 40), hr, num(46), col, "rm")
        tags = [t for t, f in (("早朝", early), ("ナイター", night)) if f]
        x = W - 76
        for t in reversed(tags):
            f = jp(21, "Bold")
            tw = c.tw(t, f) + 24
            c.pill((x - tw, y + 64, x, y + 94), (253, 232, 218) if t == "早朝" else (222, 230, 246))
            c.text((x - tw / 2, y + 79), t, f, ACC if t == "早朝" else NAVY, "mm")
            x -= tw + 10
        if i < 8:
            c.d.line(c.p(76, y + 104, W - 76, y + 104), fill=(228, 232, 238), width=2 * mp.S)
    foot(c, note)
    c.save(os.path.join(out, "02.jpg"))

    # 3 早朝とナイターの日別
    c = Canvas(W, H, th)
    head(c, 3, T, "早朝とナイターは日別に", "○=営業 ー=なし")
    c.card((40, 230, W - 40, 1060))
    x0, cw = 360, (W - 76 - 360) / 6
    for j, (d, wd) in enumerate(NEWYEAR["days"]):
        cx = x0 + cw * j + cw / 2
        hol = j in (2, 3)
        if hol:
            c.d.rounded_rectangle(c.p(x0 + cw * j + 4, 256, x0 + cw * (j + 1) - 4, 1030), 14 * mp.S, fill=(253, 240, 230))
        c.text((cx, 296), d, num(30), INK, "mm")
        c.text((cx, 336), wd, jp(24, "Bold"), ACC if hol else SUB, "mm")
    for i, (name, kind, hr, marks) in enumerate(NEWYEAR["grid"]):
        y = 380 + i * 128
        c.text((76, y + 40), name, jp(30, "Black"), INK, "lm")
        c.text((76, y + 84), f"{kind}  {hr}", jp(23, "Bold"), ACC if kind == "早朝" else NAVY, "lm")
        for j, m in enumerate(marks):
            cx = x0 + cw * j + cw / 2
            if m == "○":
                c.d.ellipse(c.p(cx - 24, y + 38, cx + 24, y + 86), outline=ACC if kind == "早朝" else NAVY, width=7 * mp.S)
            elif m:
                c.text((cx, y + 62), m, jp(28, "Black"), ACC, "mm")
            else:
                c.text((cx, y + 62), "ー", jp(28, "Bold"), (190, 196, 208), "mm")
        if i < 4:
            c.d.line(c.p(76, y + 120, W - 76, y + 120), fill=(228, 232, 238), width=2 * mp.S)
    c.d.rounded_rectangle(c.p(40, 1085, W - 40, 1225), 30 * mp.S, fill=(255, 255, 255))
    c.text((84, 1130), "大晦日と元日の夜は、ナイターなし", jp(34, "Black"), INK, "lm")
    c.text((84, 1182), "ゲレンデで年越しはできません。元日はダイナが7時から", jp(25, "Medium"), SUB, "lm")
    foot(c, note)
    c.save(os.path.join(out, "03.jpg"))

    # 4 料金
    c = Canvas(W, H, th)
    head(c, 4, T, "料金は土日祝と同じ", "土日祝の料金になる日")
    c.card((40, 230, W - 40, 1000))
    for i, (name, days) in enumerate(NEWYEAR["price"]):
        y = 256 + i * 104
        c.text((76, y + 46), name, jp(34, "Black"), INK, "lm")
        c.text((W - 76, y + 48), days, jp(36, "Black"), ACC, "rm")
        if i < 6:
            c.d.line(c.p(76, y + 96, W - 76, y + 96), fill=(228, 232, 238), width=2 * mp.S)
    c.d.rounded_rectangle(c.p(40, 1025, W - 40, 1225), 30 * mp.S, fill=(253, 240, 230))
    c.text((84, 1068), "曜日の半額デーがお休みの日", jp(28, "Bold"), ACC, "lm")
    c.text((84, 1120), "鷲ヶ岳 12/29(火)・ダイナ 12/30(水)", jp(36, "Black"), INK, "lm")
    c.text((84, 1172), "ひるがのは平日も土日も同じ料金。奥伊吹は日によって変わる", jp(24, "Medium"), SUB, "lm")
    foot(c, note)
    c.save(os.path.join(out, "04.jpg"))

    # 5 混む日のコツ
    c = Canvas(W, H, th)
    head(c, 5, T, "1年で一番混む時期", "混雑を避けるコツ")
    tips = [("朝早く着く", "駐車場はゲレンデ近くから埋まる。早朝営業も狙い目"),
            ("リフト券・レンタルは先に", "窓口は行列に。リフト券はネット、レンタルは予約を"),
            ("雪道と渋滞に備える", "スタッドレスとチェーン。出発前に道路情報を確認"),
            ("泊まりなら宿は早めに", "年末年始はゲレンデ近くの宿から埋まります")]
    for i, (t, d) in enumerate(tips):
        y = 240 + i * 245
        c.card((40, y, W - 40, y + 215), 30)
        c.d.ellipse(c.p(80, y + 60, 156, y + 136), fill=ACC)
        c.text((118, y + 98), str(i + 1), num(48), (255, 255, 255), "mm")
        c.text((186, y + 80), t, jp(40, "Black"), INK, "lm")
        c.text((188, y + 146), d, jp(26, "Medium"), SUB, "lm")
    foot(c, note)
    c.save(os.path.join(out, "05.jpg"))

    # 6 案内
    c = Canvas(W, H, th)
    c.text((60, 260), "大晦日・元日の過ごし方や、", jp(56, "Black"), (255, 255, 255))
    c.text((60, 345), "年末年始に泊まれる宿は", jp(56, "Black"), (255, 255, 255))
    c.text((60, 430), "ブログにまとめています", jp(56, "Black"), (255, 222, 120))
    c.card((60, 540, W - 60, 900))
    c.text((100, 610), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    c.text((100, 690), "年末年始に営業する", jp(48, "Black"), INK, "lm")
    c.text((100, 760), "スキー場まとめ", jp(48, "Black"), INK, "lm")
    c.text((100, 840), "プロフィールのリンクから見られます", jp(30, "Medium"), ACC, "lm")
    c.text((64, 930), "雪の量や天気で時間が変わることがあります。", jp(30, "Medium"), (230, 236, 248))
    c.text((64, 975), "出かける前に公式サイトで確かめてください", jp(30, "Medium"), (230, 236, 248))
    c.chip(60, 1040, "オープン前のスキー場もあります")
    c.footer()
    c.save(os.path.join(out, "06.jpg"))


CAPTIONS = {
    "newyear": {
        "title": "カルーセル:年末年始のスキー場 営業時間(奥美濃・奥伊吹)",
        "caption": """年末年始のスキー場、何時から滑れる?奥美濃・奥伊吹の営業時間【2026-27】

12/29(火)〜1/3(日)の営業時間をまとめました。
🌅朝が早いのは
ダイナランド 6:00〜(1/1は7:00〜)
ホワイトピアたかす 7:00〜(6日間とも)
鷲ヶ岳 6:00〜(1/1を除く)
🌙ナイターはダイナ(〜23:00)と鷲ヶ岳(〜22:30)。大晦日と元日の夜はどちらもお休みです。

料金は多くのスキー場で土日祝と同じになります。1年で一番混む時期なので、朝早く着く、リフト券とレンタルを先に用意する、のがおすすめです。

大晦日・元日の過ごし方や、年末年始に泊まれる宿はブログにまとめています。プロフィールのリンクから見てください。

📌 保存しておくと、予定を立てるときに便利です
※{checked}に各公式サイトで確認。高鷲スノーパークはオープン日が未定です。雪や天気で時間が変わることがあるので、出かける前に公式サイトで確かめてください

#年末年始 #年末年始スキー #大晦日 #元旦 #奥美濃 #奥伊吹 #岐阜スキー場 #郡上 #ダイナランド #鷲ヶ岳スキー場 #ホワイトピアたかす #スキー #スノボ #名古屋スキー #東海スキー""",
        "threads": """年末年始(12/29〜1/3)の奥美濃・奥伊吹、何時から滑れる?
朝が早いのはダイナ6:00〜(1/1は7:00)、鷲ヶ岳6:00〜(1/1除く)、ホワイトピアたかす7:00〜(6日間とも)
ナイターはダイナ〜23時・鷲ヶ岳〜22:30。大晦日と元日の夜はお休み
料金は多くのスキー場で土日祝と同じ。高鷲はオープン日が未定
まとめ→ https://tokai-ski-snowboard.com/information/new-year-ski/
※{checked}の確認。出かける前に公式で確かめてください""",
    },
    "kids": {
        "title": "カルーセル:子どもと雪遊び キッズパーク比較(奥美濃・奥伊吹)",
        "caption": """子どもと雪遊び、どこがいい?奥美濃・奥伊吹のキッズパーク比較【2026-27】

入場料の安い順に9か所を比べました。
⛄無料:ホワイトピアたかす(キッズピア)、白鳥高原(キッズエリア)
⛄1,000円:ひるがの高原、高鷲スノーパーク、鷲ヶ岳、ダイナランド(昨季)
⛄1,300円:めいほう
⛄1,500円:ウイングヒルズ白鳥、グランスノー奥伊吹(1,500円〜)

親も滑るなら、リフト券を買うと無料・込みになる高鷲・めいほう・ウイング・ひるがの・奥伊吹がお得です。

対象年齢やソリの料金、子連れにおすすめの宿はブログにまとめています。プロフィールのリンクから見てください。

📌 保存しておくと、家族で行き先を決めるときに便利です
※{checked}に各公式サイトで確認。ダイナランドは昨季の料金です。エリアの営業開始は12月下旬が多いので、出かける前に公式サイトで確かめてください

#雪遊び #キッズパーク #子連れスキー #ソリ遊び #奥美濃 #奥伊吹 #岐阜スキー場 #郡上 #名古屋子連れ #東海スキー #ファミリースキー #スキー #スノボ""",
        "threads": """子どもと雪遊び、奥美濃・奥伊吹のキッズパーク入場料(1人)
無料:ホワイトピアたかす、白鳥高原
1,000円:ひるがの、高鷲、鷲ヶ岳、ダイナ(昨季)
1,300円:めいほう/1,500円:ウイング、奥伊吹(1,500円〜)
親も滑るなら、リフト券で無料・込みの高鷲・めいほう・ウイング・ひるがの・奥伊吹がお得
まとめ→ https://tokai-ski-snowboard.com/information/snow-play-nagoya/
※{checked}の確認。営業開始は公式で確かめてください""",
    },
    "night": {
        "title": "カルーセル:名古屋から行けるナイタースキー場",
        "caption": """名古屋から行けるナイタースキー場【2026-27】

奥美濃でナイターがあるのは、ダイナランドと鷲ヶ岳の2か所だけです。

🌙余呉高原YAP(滋賀):1/23からの毎週土曜 18:00〜22:00(ナイター券4,100円)
🌙ダイナランド:12/26〜3/21の毎日 18:00〜23:00(ナイター券3,900円)
🌙鷲ヶ岳:決まった日 16:00〜22:30(ナイター券3,900円)。2月の土曜はオールナイト
🌙伊那スキーリゾート(長野):決まった日 18:00〜21:00/23:00(3,300円〜)
🌙白樺湖ロイヤルヒル(長野):12/18からの金土日と年末年始など 17:30〜21:30(3,500円)

ダイナは1/16・2/12・3/13に花火もあります(予定)。

ナイターの楽しみ方や、泊まって夜も滑れる宿はブログにまとめています。プロフィールのリンクから見てください。

📌 保存しておくと、行く日を決めるときに便利です
※{checked}に各公式サイトで確認。営業日や時間は変わることがあり、天気で中止になることもあるので、出かける前に公式サイトで確かめてください

#ナイタースキー #ナイター #ダイナランド #鷲ヶ岳スキー場 #伊那スキーリゾート #余呉高原リゾートYAP #白樺湖ロイヤルヒル #奥美濃 #岐阜スキー場 #郡上 #スキー #スノボ #スノーボード #名古屋スキー #東海スキー""",
        "threads": """名古屋から行けるナイタースキー場(2026-27)
奥美濃でナイターがあるのはダイナランドと鷲ヶ岳だけ。
ダイナ:12/26〜3/21の毎日18〜23時、3,900円
鷲ヶ岳:決まった日16〜22:30、3,900円。2月の土曜はオールナイト
YAP(滋賀):1/23からの土曜18〜22時、4,100円
伊那(長野):決まった日18〜21時/23時、3,300円〜
白樺湖ロイヤルヒル(長野):12/18からの金土日など17:30〜21:30、3,500円
まとめ→ https://tokai-ski-snowboard.com/ski-area/night_skiing/
※{checked}の確認。営業日は公式で確かめてください""",
    },
    "hayawari": {
        "title": "カルーセル:早割リフト券の締め切り(奥美濃・奥伊吹)",
        "caption": """【締め切り迫る】奥美濃の早割リフト券まとめ 2026-27

大人1日券の早割、締め切りが近い順です。
12/13(日)ウイングヒルズ白鳥 4,200円(通常6,200円)
12/15(火)鷲ヶ岳 4,200円(通常5,900円)
12/18(金)めいほう 4,600円(12/12から延長)
12/20(日)ひるがの高原 3,700円(スマホの電子チケット)

ホワイトピアたかすは3/28まで3,800円。高鷲・ダイナの共通券の早割は12/4で終了しました。

使える期間や除外日、早割以外で安く買う方法はブログにまとめています。プロフィールのリンクから見てください。

📌 買い忘れ防止に保存しておくと便利です
※{checked}に各公式サイトとSURF&SNOWで確認。締め切りや価格は変わることがあるので、購入前に販売ページで確かめてください

#早割リフト券 #リフト券 #奥美濃 #岐阜スキー場 #郡上 #スキー #スノボ #スノーボード #名古屋スキー #東海スキー #ウイングヒルズ #鷲ヶ岳スキー場 #めいほうスキー場 #ひるがの高原スキー場""",
        "threads": """奥美濃の早割リフト券、締め切りが近い順(大人1日券)
12/13 ウイングヒルズ白鳥 4,200円
12/15 鷲ヶ岳 4,200円
12/18 めいほう 4,600円(延長)
12/20 ひるがの高原 3,700円(電子チケット)
ホワイトピアたかすは3/28まで3,800円。高鷲・ダイナは12/4で終了
まとめ→ https://tokai-ski-snowboard.com/information/liftticket-hayawari/
※{checked}の確認。購入前に販売ページで確かめてください""",
    },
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
BUILD = {"newyear": (newyear, NEWYEAR), "liftticket": (liftticket, LIFT), "hayawari": (hayawari, HAYA), "night": (night, NIGHT), "kids": (kids, KIDS)}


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
