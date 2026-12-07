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


BUILD = {"kids": KIDS_QA}

if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "--video":
        video(BUILD[sys.argv[1]], sys.argv[2])
    else:
        build(BUILD[sys.argv[1]], sys.argv[2])
