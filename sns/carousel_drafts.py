"""carousel_themes.py の全テーマを画像にして、確認ページ docs/sns/carousel/drafts.html を作る。

python sns/carousel_drafts.py            … 画像と確認ページを作る
python sns/carousel_drafts.py --queue a,b … 指定テーマの確認用Issueの材料(sns/carousel_queue.json)も作る
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carousel_gen as G
import carousel_themes as T

ROOT = G.mp.ROOT
PAGES = G.mp.PAGES
KEY = "2026-12-08"
# 確認用Issueの番号(12/8作成)
ISSUE = {'walkhotel': 13, 'nocar': 14, 'bustour': 15, 'near': 16, 'morning': 17, 'nursery': 18, 'onsen': 19, 'yukimaji': 20, 'carcamp': 21, 'parking': 22, 'cost': 23, 'traffic': 24, 'beginner': 25, 'rental': 26, 'snowdata': 27, 'visitors': 28, 'shiga': 29, 'hida': 30, 'kiso': 31}
# 12/7に作ったテーマ(make_carousel.py)。確認用Issueは作成済み
OLD = [("liftticket", "リフト券の値段くらべ"), ("hayawari", "早割リフト券"), ("night", "ナイター"),
       ("kids", "子ども連れ"), ("newyear", "年末年始の営業"), ("furusato", "ふるさと納税のリフト券")]


def check(name, spec):
    """文字数などの機械的なチェック"""
    out = []
    cap, th = spec["caption"], spec["threads"]
    tags = re.findall(r"#\S+", cap)
    if len(cap) > 2200:
        out.append(f"本文が{len(cap)}文字(Instagramは2,200字まで)")
    if len(tags) > 30:
        out.append(f"ハッシュタグが{len(tags)}個(30個まで)")
    if len(set(tags)) != len(tags):
        out.append("ハッシュタグが重複: " + " ".join(sorted({t for t in tags if tags.count(t) > 1})))
    if len(th) > 500:
        out.append(f"Threadsの本文が{len(th)}文字(500字まで)")
    if "#" in th:
        out.append("Threadsの本文にハッシュタグ")
    if "&" in cap:
        out.append("本文に「&」")
    if not 5 <= len(spec["slides"]) <= 10:
        out.append(f"画像が{len(spec['slides'])}枚")
    if spec["slides"][1]["type"] != "verdict":
        out.append("2枚目が結論になっていない")
    return out, len(cap), len(th), len(tags)


def main():
    queue_names = []
    if len(sys.argv) > 2 and sys.argv[1] == "--queue":
        queue_names = sys.argv[2].split(",")
    cards, queue, report = [], [], []
    for name, spec in T.THEMES.items():
        key = f"{KEY}_{name}"
        rel = f"docs/sns/carousel/{key}"
        warn = G.build(spec, os.path.join(ROOT, rel))
        files = sorted(f for f in os.listdir(os.path.join(ROOT, rel)) if f[:2].isdigit() and f.endswith(".jpg"))
        auto, nc, nt, ntag = check(name, spec)
        report.append((name, len(files), nc, nt, ntag, warn + auto))
        if name in queue_names:
            queue.append({"kind": "feed", "title": spec["title"], "images": [f"{PAGES}carousel/{key}/{f}" for f in files],
                          "files": [f"{rel}/{f}" for f in files], "caption": spec["caption"], "threads": spec["threads"],
                          "notes": spec.get("issues", [])})
        imgs = "".join(f'<img loading="lazy" src="{key}/{f}" alt="{name} {i + 1}枚目">' for i, f in enumerate(files))
        iss = spec.get("issues", [])
        probs = warn + auto
        cards.append(f'''<section id="{name}"><h2>{html.escape(spec["title"].replace("カルーセル:", ""))}</h2>
<p class="meta"><span class="when">投稿に向く時期:{html.escape(spec.get("when", ""))}</span> <span>{len(files)}枚</span>
<a href="{html.escape(spec["blog"])}">送り先の記事</a>
{f'<a href="https://github.com/tokai-skiski/okumino-snowmap/issues/{ISSUE[name]}">Issue #{ISSUE[name]}</a>' if name in ISSUE else '<span>Issueはまだ(時期が近づいたら作る)</span>'}</p>
{('<div class="iss"><b>確かめること</b><ul>' + "".join(f"<li>{html.escape(x)}</li>" for x in iss) + "</ul></div>") if iss else '<div class="okk">確認待ちの課題なし</div>'}
{('<div class="later"><b>あとでやること</b>:' + "/".join(html.escape(x) for x in spec["later"]) + "</div>") if spec.get("later") else ""}
{('<div class="iss"><b>自動チェック</b><ul>' + "".join(f"<li>{html.escape(x)}</li>" for x in probs) + "</ul></div>") if probs else ""}
<div class="row">{imgs}</div>
<details><summary>Instagramの本文({nc}字・タグ{ntag}個)</summary><pre>{html.escape(spec["caption"])}</pre></details>
<details><summary>Threadsの本文({nt}字)</summary><pre>{html.escape(spec["threads"])}</pre></details>
<details><summary>確認したこと(出典)</summary><ul>{"".join(f"<li>{html.escape(x)}</li>" for x in spec.get("checks", []))}</ul></details>
</section>''')
    toc = "".join(f'<li><a href="#{n}">{html.escape(s["title"].replace("カルーセル:", ""))}</a> <small>{html.escape(s.get("when", ""))}{" ⚠" if s.get("issues") else ""}</small></li>'
                  for n, s in T.THEMES.items())
    old = "".join(f'<li><a href="2026-12-07_{n}/01.jpg">{t}</a></li>' for n, t in OLD)
    page = f'''<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>カルーセルの確認({len(T.THEMES)}テーマ)</title><style>
body{{margin:0;background:#eef1f6;font-family:-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;color:#1b2230}}
.w{{max-width:980px;margin:0 auto;padding:12px}}h1{{font-size:21px;margin:10px 4px}}
.box{{background:#fff;border-radius:12px;padding:10px 16px;font-size:14px;line-height:1.7;margin-bottom:12px}}
section{{background:#fff;border-radius:14px;padding:12px 14px;margin:16px 0;box-shadow:0 1px 4px #0001}}
h2{{font-size:18px;margin:4px 0 6px}}.meta{{font-size:13px;color:#4a5568;margin:0 0 8px}}.meta span{{margin-right:10px}}
.when{{background:#1e4096;color:#fff;border-radius:6px;padding:2px 7px}}
.row{{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:6px}}
.row img{{height:min(62vh,520px);border-radius:8px;scroll-snap-align:start;box-shadow:0 1px 3px #0003}}
.iss{{background:#fff6e5;border-left:4px solid #e2a400;border-radius:6px;padding:4px 10px;font-size:13.5px;margin:6px 0}}
.iss ul{{margin:4px 0;padding-left:20px}}.later{{font-size:13px;color:#4a5568;margin:4px 0}}.okk{{font-size:13px;color:#2e7d4f;margin:4px 0}}
pre{{white-space:pre-wrap;font:inherit;font-size:13px;background:#f6f7f9;padding:8px;border-radius:8px}}
summary{{font-size:14px;color:#1e4096;margin-top:8px;cursor:pointer}}ol li,ul li{{margin:2px 0}}
</style></head><body><div class="w"><h1>カルーセルの確認({len(T.THEMES)}テーマ)</h1>
<div class="box"><b>見かた</b>:各テーマの画像は横にスクロールできます。2枚目が「結論(迷ったらここ)」です。<br>
よければ <a href="../review.html">確認ページ(review.html)</a> で「OK」か「予約する」を押してください(Issueを作ったテーマだけ並びます)。<br>
直したいところは、テーマ名と何枚目かを書いて伝えてください。<br><small>12月8日作成。数字はブログ記事の確認メモと公式サイトから。⚠ は投稿の前に確かめることがあるテーマです。</small></div>
<div class="box"><b>テーマ一覧</b><ol>{toc}</ol>
<b>12/7に作ったもの(確認用Issueは作成済み)</b><ul>{old}</ul></div>
{"".join(cards)}
</div></body></html>'''
    open(os.path.join(ROOT, "docs", "sns", "carousel", "drafts.html"), "w", encoding="utf-8").write(page)
    if queue:
        json.dump(queue, open(os.path.join(ROOT, "sns", "carousel_queue.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in report:
        print(*r)


if __name__ == "__main__":
    main()
