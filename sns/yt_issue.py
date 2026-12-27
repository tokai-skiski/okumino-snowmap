"""Shortsの確認用Issueを作る(このパソコンで動かす)。python sns/yt_issue.py <crowd3dの○○_shorts.md> <公開する日時 2026-12-28T12:00> [check]
動画を docs/reel/ig/ に置く→コミットしてpush→このプログラムの順。check は作らずに中身だけ見る"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import yt
md, at = open(sys.argv[1], encoding="utf-8").read(), sys.argv[2] + ":00+09:00"
box = lambda n: re.search(r"^" + n + r"\n```\n([\s\S]*?)\n```", md.replace("\r\n", "\n"), re.M)[1]
v = "docs/reel/ig/" + os.path.basename(re.search(r"動画:`([^`]+)`", md)[1]); t = yt.datetime.fromisoformat(at)
when = f"{t.month}/{t.day}({'月火水木金土日'[t.weekday()]}) {t:%H:%M}"; url = "https://tokai-skiski.github.io/okumino-snowmap/" + v[5:]
b = f"YouTube Shortsの投稿案です。「OK」で **{when}に公開**(過ぎていればすぐ公開)、「今すぐ」ですぐ公開、「NG」で見送り。\n\n動画:{url}\n\n### 題\n```text\n{box('題')}\n```\n\n### 説明\n```text\n{box('説明')}\n```\n\n### 固定コメント(公開のあと、手で入れて固定)\n```text\n{box('固定コメント')}\n```\n\nAI使用の申告:はい(自動で付きます)\n\n<!--YT {json.dumps({'video': v, 'at': at})} -->\n<!--SNS {json.dumps({'kind': 'youtube', 'video': url, 'when': when}, ensure_ascii=False)} -->\n"
d = yt.parse(b); title = f"【確認】{when} Shorts「{d['title'].split(' #')[0]}」"; print(title, len(d["title"]), "字、説明", len(d["desc"].encode()), "バイト")
if "check" not in sys.argv:
    subprocess.run(["gh", "label", "create", "yt-review", "--color", "C4302B", "--description", "YouTube Shortsの確認待ち"], capture_output=True)
    print(subprocess.run(["gh", "issue", "create", "--title", title, "--label", "yt-review", "--body-file", "-"], input=b, text=True, encoding="utf-8", capture_output=True, check=True).stdout)
