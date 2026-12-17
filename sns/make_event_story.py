"""名古屋のショップ・展示会イベントのストーリーズ画像(1080x1920)。手で投稿する用(2026-12-18 オーナー了承)。
公式で確かめた事実だけを書く。使い方: python sns/make_event_story.py(中身はEVENTを書き換える)"""
import os
from make_post import Canvas, jp, num, INK, SUB, ROOT

EVENT = dict(
    chip="今週末・名古屋",
    title=["スノーボード", "天国"],
    days="12/18金 〜 12/20日",
    place="吹上ホール 2階",
    rows=[("内容", "スノーボード用品の\nアウトレット"),
          ("", "スキー場の\n早割リフト券の販売"),
          ("出展", "グランスノー奥伊吹も"),
          ],
    note="時間・入場条件・リフト券は公式で確認を",
    src="出典:スノーボード天国公式",
    out="docs/sns/event_snotengoku_2026.jpg",
)


def main(e=EVENT):
    c = Canvas(1080, 1920, "story")
    c.chip(64, 110, e["chip"])
    y = 330
    for s in e["title"]:
        c.text((64, y), s, jp(120, "Black"), (255, 255, 255), "ls")
        y += 150
    c.text((66, y + 10), e["days"], jp(64, "Black"), (255, 255, 255), "ls")
    c.text((66, y + 100), e["place"], jp(50, "Bold"), (225, 236, 250), "ls")
    top = y + 170
    c.card((40, top, 1040, top + 820))
    yy = top + 40
    for i, (a, b) in enumerate(e["rows"]):
        if i and a:
            c.d.line(c.p(80, yy - 20, 1000, yy - 20), fill=(222, 230, 242), width=2 * S)
        if a:
            c.text((90, yy + 10), a, jp(34, "Bold"), SUB, "la")
        for k, line in enumerate(b.split("\n")):
            c.text((300, yy + k * 70), line, jp(54, "Black"), INK, "la")
        yy += 70 * len(b.split("\n")) + 60
    c.text((540, top + 760), e["note"], jp(32, "Bold"), c.t[4], "mm")
    c.footer(e["src"])
    path = os.path.join(ROOT, e["out"])
    c.save(path)
    print(path)


from make_post import S  # noqa: E402

if __name__ == "__main__":
    main()
