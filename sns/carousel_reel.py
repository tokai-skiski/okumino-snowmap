"""カルーセルのテーマをリール(1080x1920、約15秒)にする(2026-12-09〜 リール中心の方針)。

カルーセルの画像(1080x1350)を今のテーマのデータから作り直し、縦長の画面の中央に置いて
1枚ずつゆっくり寄りながらフェードでつなぐ。表(2枚目の結論など)は長めに見せる。

  python sns/carousel_reel.py walkhotel newyear …   → データ/動画/reel_car/reel_car_{テーマ}.mp4 と .jpg
  python sns/carousel_reel.py all                    → まだ投稿していない全テーマ
  --caption を付けると、リールのキャプション原稿(2026-12-07_リールのキャプション.md)に節を足す(既にあれば足さない)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import carousel_gen as G  # noqa: E402
import carousel_themes as T  # noqa: E402
import make_carousel as MC  # noqa: E402
from tags import limit  # noqa: E402

DATA = os.path.abspath(os.path.join(G.mp.ROOT, "..", ".."))           # .../データ
OUT = os.path.join(DATA, "動画", "reel_car")
MD = os.path.join(DATA, "動画", "reel", "2026-12-07_リールのキャプション.md")
W, H, FPS = 1080, 1920, 30
SW = 1000                     # カルーセル画像の幅(リールの中では少し小さく置く)
SH = SW * 1350 // 1080
TOP = 250                     # 上の「リール」表示にかからない位置
FADE = 0.3
ZOOM = 0.035                  # 1枚のあいだに寄る割合
# 投稿済み(カレンダー・リール化の対象外)
POSTED = {"snowdata", "liftticket", "hayawari", "night", "kids", "furusato"}
OLD = {"newyear", "hayawari", "furusato", "liftticket", "night", "kids"}   # make_carousel.py のテーマ


def slides_of(name, work):
    if name in OLD:
        fn, data = MC.BUILD[name]
        fn(work)
        c = MC.CAPTIONS[name]
        cap = c["caption"].replace("{checked}", data["checked"])
        title = c["title"]
    else:
        spec = T.THEMES[name]
        G.build(spec, work)
        cap, title = spec["caption"], spec["title"]
    files = sorted(f for f in os.listdir(work) if f[:2].isdigit() and f.endswith(".jpg"))
    return [Image.open(os.path.join(work, f)).convert("RGB") for f in files], cap, title.replace("カルーセル:", "")


def durations(n):
    # 表紙2.0秒、2枚目(結論)3.6秒、中の表2.8秒、最後2.2秒
    return [2.0] + [3.6] + [2.8] * (n - 3) + [2.2]


def backdrop(first):
    """表紙の上端と下端の色で縦のグラデーションを作る"""
    top = first.getpixel((10, 10))
    bot = first.getpixel((10, first.height - 10))
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = min(1, max(0, (y - TOP) / (SH + 200)))
        d.line([(0, y), (W, y)], fill=tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3)))
    return bg


def frame(bg, img, t, dur, idx, n):
    z = 1 + ZOOM * (t / dur)
    w, h = int(SW * z), int(SH * z)
    im = img.resize((w, h), Image.LANCZOS)
    f = bg.copy()
    f.paste(im, ((W - w) // 2, TOP + (SH - h) // 2))
    # 下に進み具合のバー(どこまで見たか分かるように)
    d = ImageDraw.Draw(f)
    y = TOP + SH + 40
    seg = (SW - 12 * (n - 1)) / n
    for k in range(n):
        x0 = (W - SW) / 2 + k * (seg + 12)
        d.rounded_rectangle([x0, y, x0 + seg, y + 8], 4, fill=(24, 48, 104) if k <= idx else (190, 200, 215))
    return f


def make(name):
    work = tempfile.mkdtemp(prefix="carreel_")
    imgs, cap, title = slides_of(name, work)
    bg = backdrop(imgs[0])
    durs = durations(len(imgs))
    fdir = os.path.join(work, "f")
    os.makedirs(fdir)
    n, nf, prev = 0, int(FADE * FPS), None
    for i, (img, dur) in enumerate(zip(imgs, durs)):
        for k in range(int(dur * FPS)):
            fr = frame(bg, img, k / FPS, dur, i, len(imgs))
            if prev is not None and k < nf:
                fr = Image.blend(prev, fr, (k + 1) / (nf + 1))
            fr.save(os.path.join(fdir, f"f{n:05d}.jpg"), quality=92)
            n += 1
        prev = frame(bg, img, dur, dur, i, len(imgs))
    os.makedirs(OUT, exist_ok=True)
    mp4 = os.path.join(OUT, f"reel_car_{name}.mp4")
    subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", os.path.join(fdir, "f%05d.jpg"), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-map", "0:v", "-map", "1:a", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", mp4], check=True)
    frame(bg, imgs[0], 0, 1, 0, len(imgs)).save(mp4[:-4] + ".jpg", quality=90)
    # 確認用:各場面の1コマを並べた一覧
    sheet = Image.new("RGB", (W // 4 * len(imgs), H // 4), "white")
    for i, img in enumerate(imgs):
        sheet.paste(frame(bg, img, durs[i] / 2, durs[i], i, len(imgs)).resize((W // 4, H // 4)), (i * W // 4, 0))
    sheet.save(os.path.join(work, "..", f"carreel_sheet_{name}.jpg"), quality=85)
    shutil.rmtree(work, ignore_errors=True)
    print("ok", mp4, f"{n / FPS:.1f}秒", len(imgs), "枚")
    return title, cap


def add_caption(name, title, cap):
    md = open(MD, encoding="utf-8").read()
    fn = f"reel_car_{name}.mp4"
    if fn in md:
        return
    nums = [int(x) for x in re.findall(r"^## (\d+)\.", md, re.M)]
    cap = limit(cap.strip())
    if "プロフィールのリンク" not in cap:
        cap = cap.replace("\n\n#", "\n\n👉 くわしくはプロフィールのリンクから「東海地方スキー・スノボ情報局」へ\n\n#", 1)
    sec = (f"\n## {max(nums) + 1}. {title}({fn})\n\n"
           f"2026-12-09 カルーセル「{title}」をリールにしたもの(sns/carousel_reel.py)。数字は投稿の前に公式でもう一度確かめる。\n\n"
           f"ここから\n{cap}\nここまで\n")
    open(MD, "a", encoding="utf-8").write(sec)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args == ["all"]:
        args = [k for k in list(T.THEMES) + sorted(OLD) if k not in POSTED]
    for name in args:
        title, cap = make(name)
        if "--caption" in sys.argv:
            add_caption(name, title, cap)
