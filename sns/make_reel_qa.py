"""問いと答えのリール(1080x1920)の場面画像を作る。まずは画像のサンプル(動画にする前に確認用)。

1場面=問い1つ+答え。動画では「問い → 1秒後に答え」を出す想定なので、場面ごとに
  NN_q.jpg(問いだけ)と NN_a.jpg(答えつき)の2枚を作る。

  python sns/make_reel_qa.py kids 出力フォルダ
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_post as mp
from make_post import Canvas, jp, num, INK, SUB

W, H = 1080, 1920
ACC = (226, 104, 36)
GREEN = (20, 120, 86)
SAFE_TOP, SAFE_BOTTOM = 250, 1500   # リールの上の文字・下のボタンにかぶらない範囲

KIDS_QA = {
    "checked": "2026年12月7日",
    "theme": "open",
    "hook": ("子どもと雪遊び", "どこがいい?", "奥美濃・奥伊吹のキッズパーク9か所"),
    # (問い, 答えの行[(名前, ひとこと)], 補足)
    "qa": [
        ("無料で遊べるのは?", [("ホワイトピアたかす", "キッズピア"), ("白鳥高原(SWP)", "キッズエリア")],
         "ソリは持っていくと安心"),
        ("ソリを無料で\n借りられるのは?", [("高鷲スノーパーク", "ユキノス"), ("鷲ヶ岳", "ホワイトアドベンチャー"),
                                    ("ダイナランド", "Baboon"), ("めいほう", "スノーランド"), ("グランスノー奥伊吹", "キッズパーク")],
         "入場料は別にかかります"),
        ("動く歩道が\nあるのは?", [("ウイングヒルズ白鳥", "屋根付き"), ("グランスノー奥伊吹", "トンネル付き"),
                              ("高鷲スノーパーク", ""), ("ダイナランド", ""), ("めいほう", "")],
         "小さい子も登りがラク"),
        ("親がリフト券を買うと\n入場料が無料・込みなのは?", [("高鷲スノーパーク", "1,000円→無料"), ("めいほう", "1,300円→無料"),
                                                ("ウイングヒルズ白鳥", "1,500円→無料"), ("ひるがの高原", "リフト券に込み"),
                                                ("グランスノー奥伊吹", "リフト券に込み")],
         "親も滑る日はここがお得"),
    ],
    "end": ("入場料の一覧は", "前の投稿とブログに", "保存して家族で見比べてね"),
}


def base(th, page, total):
    c = Canvas(W, H, th)
    c.pill((W - 170, SAFE_TOP - 40, W - 60, SAFE_TOP + 14), (255, 255, 255, 60))
    c.text((W - 115, SAFE_TOP - 13), f"{page}/{total}", num(32), (255, 255, 255), "mm")
    return c


def hook(d, out, total):
    a, b, sub = d["hook"]
    c = base(d["theme"], 1, total)
    c.chip(60, SAFE_TOP - 40, "2026-27シーズン")
    c.text((60, 560), a, jp(112, "Black"), (255, 255, 255))
    c.text((60, 720), b, jp(150, "Black"), (255, 240, 150))
    c.card((60, 980, W - 60, 1200))
    c.text((100, 1060), sub, jp(40, "Bold"), INK, "lm")
    c.text((100, 1130), f"{len(d['qa'])}つの質問で比べます", jp(36, "Medium"), ACC, "lm")
    c.footer()
    c.save(os.path.join(out, "01.jpg"))


def qa(d, out, i, total, shown=None):
    """shown=None:問い・答えの2枚を保存。shown=k(0=問いだけ, 1..n=答えをk行まで)ならその1枚の画像を返す"""
    q, rows, note = d["qa"][i]
    page = i + 2
    for ans in ((False, True) if shown is None else (shown > 0,)):
        k = len(rows) if shown is None else shown
        c = base(d["theme"], page, total)
        c.chip(60, SAFE_TOP - 40, f"Q{i + 1}")
        y = SAFE_TOP + 120
        for li, line in enumerate(q.split("\n")):
            c.text((60, y + li * 110), line, jp(84 if len(line) <= 10 else 70, "Black"), (255, 255, 255))
        top = y + len(q.split("\n")) * 110 + 60
        if ans:
            rh = 128
            c.card((40, top, W - 40, top + 50 + rh * len(rows)), 36)
            for j, (name, sub) in enumerate(rows[:k]):
                yy = top + 25 + j * rh
                c.d.ellipse(c.p(80, yy + 34, 132, yy + 86), fill=GREEN)
                c.text((106, yy + 60), "✓", jp(34, "Black"), (255, 255, 255), "mm")
                c.text((160, yy + 60), name, jp(46, "Black"), INK, "lm")
                if sub:
                    c.text((W - 80, yy + 62), sub, jp(30, "Bold"), ACC if "→" in sub or "込み" in sub else SUB, "rm")
            if k == len(rows):
                c.text((60, top + 50 + rh * len(rows) + 70), note, jp(38, "Bold"), (255, 255, 255))
        else:
            c.card((40, top, W - 40, top + 300), 36)
            c.text((W / 2, top + 150), "答えは…?", jp(72, "Black"), (190, 198, 212), "mm")
        c.footer()
        if shown is not None:
            return image_of(c)
        c.save(os.path.join(out, f"{page:02d}_{'a' if ans else 'q'}.jpg"))


def image_of(c):
    """Canvasを保存して読み直す(save と同じ縮小・JPEG化を通す)"""
    from PIL import Image
    import tempfile
    p = os.path.join(tempfile.gettempdir(), "reel_qa_tmp.jpg")
    c.save(p)
    return Image.open(p).convert("RGB").copy()


def end(d, out, total):
    a, b, chip = d["end"]
    c = base(d["theme"], total, total)
    c.text((60, 560), a, jp(80, "Black"), (255, 255, 255))
    c.text((60, 680), b, jp(80, "Black"), (255, 240, 150))
    c.card((60, 860, W - 60, 1180))
    c.text((100, 930), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    c.text((100, 1010), "名古屋から日帰りで行ける", jp(46, "Black"), INK, "lm")
    c.text((100, 1080), "雪遊び・ソリスポット", jp(46, "Black"), INK, "lm")
    c.text((100, 1140), "プロフィールのリンクから", jp(30, "Medium"), ACC, "lm")
    c.chip(60, 1240, chip)
    c.text((64, 1360), f"{d['checked']}に各公式サイトで確認", jp(28, "Medium"), (240, 250, 246))
    c.footer()
    c.save(os.path.join(out, f"{total:02d}.jpg"))


def build(d, out):
    os.makedirs(out, exist_ok=True)
    total = len(d["qa"]) + 2
    hook(d, out, total)
    for i in range(len(d["qa"])):
        qa(d, out, i, total)
    end(d, out, total)


FPS = 30
FADE = 0.2        # 切り替えのフェード(秒)
T_HOOK, T_Q, T_ROW, T_HOLD, T_END = 2.2, 1.4, 0.45, 1.8, 2.8


def video(d, mp4):
    """状態ごとの画像を作り、間をフェードでつないで mp4 にする(音なし。音楽はアプリで付ける)"""
    import shutil
    import subprocess
    import tempfile
    from PIL import Image
    work = tempfile.mkdtemp(prefix="reel_qa_")
    total = len(d["qa"]) + 2
    hook(d, work, total)
    end(d, work, total)
    seq = [(Image.open(os.path.join(work, "01.jpg")).convert("RGB"), T_HOOK)]
    for i, (_, rows, _) in enumerate(d["qa"]):
        seq.append((qa(d, work, i, total, 0), T_Q))
        for k in range(1, len(rows) + 1):
            seq.append((qa(d, work, i, total, k), T_ROW if k < len(rows) else T_ROW + T_HOLD))
    seq.append((Image.open(os.path.join(work, f"{total:02d}.jpg")).convert("RGB"), T_END))
    fdir = os.path.join(work, "f")
    os.makedirs(fdir)
    n, nf = 0, int(FADE * FPS)
    for s, (img, dur) in enumerate(seq):
        frames = int(dur * FPS)
        for f in range(frames):
            if s > 0 and f < nf:   # 前の状態からフェード
                out = Image.blend(seq[s - 1][0], img, (f + 1) / (nf + 1))
            else:
                out = img
            out.save(os.path.join(fdir, f"f{n:05d}.jpg"), quality=92)
            n += 1
    ff = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "f%05d.jpg"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", mp4], check=True)
    shutil.rmtree(work, ignore_errors=True)
    print("ok", mp4, f"{n / FPS:.1f}秒")


# ---------------------------------------------------------------- 結論を先に出す型(2026-12-07〜。クイズ型より先にこちら)
KIDS_PICK = {
    "checked": "2026年12月7日",
    "theme": "open",
    "chip": "子連れの雪遊び",
    "title": ("子連れの雪遊び、迷ったら", "この3か所"),
    # (表の見出し, 名前, 地域)
    "picks": [("高鷲", "高鷲スノーパーク", "岐阜・郡上市"), ("めいほう", "めいほう", "岐阜・郡上市"),
              ("奥伊吹", "グランスノー奥伊吹", "滋賀・米原市")],
    "why_title": "3つともそろっています",
    # (項目, ひとこと, 3か所の値)
    "why": [("ソリが無料", "借りて遊べる", ["○", "○", "○"]),
            ("動く歩道", "登りがラク", ["○", "○", "○"]),
            ("親が滑る日", "リフト券があれば親の入場は無料", ["○", "○", "○"])],
    "fee": ("子どもの入場料", ["1,000円", "1,300円", "1,500円〜"]),
    "fee_note": "高鷲・めいほうは2歳以上。ダイナのBaboonは今季の発表待ち",
    "free_title": ("雪遊びだけの日は", "無料の2か所"),
    "free": [("ホワイトピアたかす", "キッズピア"), ("白鳥高原(SWP)", "キッズエリア")],
    "free_note": "ソリは持っていくと安心",
    "end": ("対象年齢やソリの料金、", "子連れの宿はブログに", "保存して家族で見比べてね"),
    "blog": ("名古屋から日帰りで行ける", "雪遊び・ソリスポット"),
}


def pick_states(d):
    """(画像, 秒) の並びを返す"""
    th = d["theme"]
    seq = []
    total = 4

    # 1 結論
    c = base(th, 1, total)
    c.chip(60, SAFE_TOP - 40, "奥美濃・奥伊吹 2026-27")
    c.text((60, SAFE_TOP + 120), d["title"][0], jp(70, "Black"), (255, 255, 255))
    c.text((60, SAFE_TOP + 240), d["title"][1], jp(140, "Black"), (255, 240, 150))
    for i, (_, name, area) in enumerate(d["picks"]):
        y = SAFE_TOP + 470 + i * 200
        c.card((40, y, W - 40, y + 175), 36)
        c.d.ellipse(c.p(80, y + 45, 166, y + 131), fill=ACC)
        c.text((123, y + 89), str(i + 1), num(56), (255, 255, 255), "mm")
        c.text((200, y + 70), name, jp(56, "Black"), INK, "lm")
        c.text((202, y + 132), area, jp(30, "Medium"), SUB, "lm")
    c.footer()
    seq.append((image_of(c), 3.2))

    # 2 理由の表(1行ずつ出す)
    def table(k, fee):
        c = base(th, 2, total)
        c.chip(60, SAFE_TOP - 40, "理由")
        c.text((60, SAFE_TOP + 110), d["why_title"], jp(72, "Black"), (255, 255, 255))
        top = SAFE_TOP + 240
        x0, cw = 470, (W - 60 - 470) / 3
        c.card((40, top, W - 40, top + 140 + 170 * len(d["why"]) + 190), 36)
        for j, (short, _, _) in enumerate(d["picks"]):
            c.text((x0 + cw * j + cw / 2, top + 75), short, jp(40, "Black"), INK, "mm")
        for r, (lab, sub, vals) in enumerate(d["why"]):
            y = top + 140 + r * 170
            c.d.line(c.p(76, y, W - 76, y), fill=(228, 232, 238), width=2 * mp.S)
            if r >= k:
                continue
            c.text((80, y + 68), lab, jp(44, "Black"), INK, "lm")
            c.text((80, y + 124), sub, jp(25, "Medium"), SUB, "lm")
            for j, v in enumerate(vals):
                cx = x0 + cw * j + cw / 2
                c.d.ellipse(c.p(cx - 42, y + 43, cx + 42, y + 127), outline=GREEN, width=12 * mp.S)
        y = top + 140 + 170 * len(d["why"])
        c.d.line(c.p(76, y, W - 76, y), fill=(228, 232, 238), width=2 * mp.S)
        if fee:
            c.text((80, y + 70), d["fee"][0], jp(36, "Black"), INK, "lm")
            for j, v in enumerate(d["fee"][1]):
                c.text((x0 + cw * j + cw / 2, y + 72), v, jp(34, "Black"), ACC, "mm")
            c.text((80, y + 140), d["fee_note"], jp(24, "Medium"), SUB, "lm")
        c.footer()
        return image_of(c)
    seq.append((table(0, False), 0.9))
    for k in range(1, len(d["why"]) + 1):
        seq.append((table(k, False), 1.0))
    seq.append((table(len(d["why"]), True), 3.0))

    # 3 例外
    c = base(th, 3, total)
    c.chip(60, SAFE_TOP - 40, "ほかに")
    c.text((60, SAFE_TOP + 110), d["free_title"][0], jp(80, "Black"), (255, 255, 255))
    c.text((60, SAFE_TOP + 230), d["free_title"][1], jp(110, "Black"), (255, 240, 150))
    for i, (name, area) in enumerate(d["free"]):
        y = SAFE_TOP + 430 + i * 200
        c.card((40, y, W - 40, y + 175), 36)
        c.text((80, y + 70), name, jp(52, "Black"), INK, "lm")
        c.text((82, y + 132), area, jp(30, "Medium"), SUB, "lm")
        c.text((W - 80, y + 88), "無料", jp(52, "Black"), ACC, "rm")
    c.text((60, SAFE_TOP + 870), d["free_note"], jp(38, "Bold"), (255, 255, 255))
    c.footer()
    seq.append((image_of(c), 3.0))

    # 4 締め
    a, b, chip = d["end"]
    c = base(th, 4, total)
    c.text((60, SAFE_TOP + 150), a, jp(72, "Black"), (255, 255, 255))
    c.text((60, SAFE_TOP + 260), b, jp(72, "Black"), (255, 240, 150))
    c.card((60, SAFE_TOP + 430, W - 60, SAFE_TOP + 750))
    c.text((100, SAFE_TOP + 500), "東海地方スキー・スノボ情報局", jp(34, "Bold"), SUB, "lm")
    c.text((100, SAFE_TOP + 580), d["blog"][0], jp(46, "Black"), INK, "lm")
    c.text((100, SAFE_TOP + 650), d["blog"][1], jp(46, "Black"), INK, "lm")
    c.text((100, SAFE_TOP + 710), "プロフィールのリンクから", jp(30, "Medium"), ACC, "lm")
    c.chip(60, SAFE_TOP + 810, chip)
    c.text((64, SAFE_TOP + 930), f"{d['checked']}に各公式サイトで確認", jp(28, "Medium"), (240, 250, 246))
    c.footer()
    seq.append((image_of(c), 2.8))
    return seq


def encode(seq, mp4):
    import shutil
    import subprocess
    import tempfile
    from PIL import Image
    work = tempfile.mkdtemp(prefix="reel_qa_")
    n, nf = 0, int(FADE * FPS)
    for s, (img, dur) in enumerate(seq):
        for f in range(int(dur * FPS)):
            out = Image.blend(seq[s - 1][0], img, (f + 1) / (nf + 1)) if s > 0 and f < nf else img
            out.save(os.path.join(work, f"f{n:05d}.jpg"), quality=92)
            n += 1
    ff = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(work, "f%05d.jpg"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", mp4], check=True)
    shutil.rmtree(work, ignore_errors=True)
    print("ok", mp4, f"{n / FPS:.1f}秒")


PICK = {"kids": KIDS_PICK}


def pick_main(theme, out, as_video):
    seq = pick_states(PICK[theme])
    if as_video:
        encode(seq, out)
        return
    os.makedirs(out, exist_ok=True)
    keep = [0, len(seq) - 4, len(seq) - 3, len(seq) - 2, len(seq) - 1]   # 結論・表(全部)・例外・締め
    for k, i in enumerate(keep):
        seq[i][0].save(os.path.join(out, f"{k + 1:02d}.jpg"), quality=90)



BUILD = {"kids": KIDS_QA}

if __name__ == "__main__":
    if sys.argv[1] == "pick":    # python sns/make_reel_qa.py pick kids 出力 [--video]
        pick_main(sys.argv[2], sys.argv[3], "--video" in sys.argv)
    elif len(sys.argv) > 3 and sys.argv[3] == "--video":
        video(BUILD[sys.argv[1]], sys.argv[2])
    else:
        build(BUILD[sys.argv[1]], sys.argv[2])
