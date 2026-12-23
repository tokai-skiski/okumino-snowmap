"""sns/queue.json の投稿案ごとに、確認用のIssueを作る。古いストーリーズの確認待ちは閉じる。
GitHub Actions の中で動かす(gh コマンドと GH_TOKEN を使う)。
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/tokai-skiski/okumino-snowmap/main/"
LABEL = "sns-review"
REVIEW = "https://tokai-skiski.github.io/okumino-snowmap/sns/review.html"


def gh(*args, inp=None):
    return subprocess.run(["gh", *args], input=inp, text=True, encoding="utf-8", capture_output=True, check=False).stdout


def main():
    gh("label", "create", LABEL, "--color", "E5531A", "--description", "Instagram投稿の確認待ち")
    qpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sns", "queue.json")
    queue = json.load(open(qpath, encoding="utf-8"))

    # 前日以前のストーリーズは、もう投稿しても意味がないので閉じる
    if any(q["kind"] == "story" for q in queue):
        for it in json.loads(gh("issue", "list", "--label", LABEL, "--state", "open", "--json", "number,title") or "[]"):
            if "ストーリーズ" in it["title"]:
                gh("issue", "close", str(it["number"]), "--comment", "新しい日のストーリーズができたので、投稿せずに閉じました。")

    for q in queue:
        files = q.get("files") or ([q["file"]] if q.get("file") else [])
        meta = {"kind": q["kind"]}
        if files:
            meta.update(image=q.get("image") or q["images"][0], raw=RAW + files[0])
        if q.get("images"):
            meta["images"] = q["images"]
            meta["raws"] = [RAW + f for f in files]
        if q["kind"] == "reel":       # 動画(雪のリール。2026-12-23〜)
            meta.update(reel=q["key"], video=q["video"], cover=q["image"])
        elif q.get("key"):
            meta["reel"] = q["key"]
        if q.get("threads_only"):
            meta["threads_only"] = True
        lines = [f"![投稿する画像{i + 1}]({RAW + f})" for i, f in enumerate(files)] + ([f"動画:{q['video']}"] if q.get("video") else []) + [
            "",
            f"📱 **スマホなら確認ページでタップするだけで投稿できます:{REVIEW}**",
            "",
            "**投稿してよければ、このページに `OK` とコメントしてください。** 1〜2分でInstagramに投稿されます。",
            "あとで投稿したいときは `予約` とコメントすると、毎日20時半ごろに1本ずつ投稿されます(やめるときは `取消`)。投稿しない場合は `NG` とコメントしてください。",
            "",
        ]
        if q.get("notes"):
            lines += ["⚠ **投稿の前に確かめること**"] + ["- " + n for n in q["notes"]] + [""]
        if q["kind"] == "text":
            lines += ["(**Threadsだけ**に、画像なしの文章で投稿します。Instagramには出ません。公式サイトで日付を確かめてから `OK` してください)"]
        elif q["kind"] == "story":
            lines += ["(Instagramのストーリーズは24時間で消えます。本文はありません。今日のうちに確認してください)"]
        else:
            lines += ["本文を直したいときは、このページの「…」→「Edit」で下の枠の中を書き換えてから `OK` してください。", "",
                      "### 本文", "```text", q["caption"], "```"]
        if q.get("threads"):
            lines += ["", "### Threadsの本文",
                      "(`OK` するとThreadsにも投稿されます。Threadsは500文字まで・リンクが押せます)",
                      "```text", q["threads"], "```"]
        lines += ["", f"<!--SNS {json.dumps(meta, ensure_ascii=False)} -->"]
        # 本文はUTF-8のファイルで渡す(Windowsの標準入力だと文字化けするため)
        bf = os.path.join(ROOT, "sns", "_issue_body.md")
        with open(bf, "w", encoding="utf-8", newline=chr(10)) as f:
            f.write(chr(10).join(lines))
        url = gh("issue", "create", "--title", "【確認】" + q["title"], "--label", LABEL, "--body-file", bf)
        os.remove(bf)
        print(url.strip())


if __name__ == "__main__":
    main()
