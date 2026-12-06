"""sns/queue.json の投稿案ごとに、確認用のIssueを作る。古いストーリーズの確認待ちは閉じる。
GitHub Actions の中で動かす(gh コマンドと GH_TOKEN を使う)。
"""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/tokai-skiski/okumino-snowmap/main/"
LABEL = "sns-review"


def gh(*args, inp=None):
    return subprocess.run(["gh", *args], input=inp, text=True, encoding="utf-8", capture_output=True, check=False).stdout


def main():
    gh("label", "create", LABEL, "--color", "E5531A", "--description", "Instagram投稿の確認待ち")
    queue = json.load(open(os.path.join(ROOT, "sns", "queue.json"), encoding="utf-8"))

    # 前日以前のストーリーズは、もう投稿しても意味がないので閉じる
    if any(q["kind"] == "story" for q in queue):
        for it in json.loads(gh("issue", "list", "--label", LABEL, "--state", "open", "--json", "number,title") or "[]"):
            if "ストーリーズ" in it["title"]:
                gh("issue", "close", str(it["number"]), "--comment", "新しい日のストーリーズができたので、投稿せずに閉じました。")

    for q in queue:
        meta = {"kind": q["kind"], "image": q["image"], "raw": RAW + q["file"]}
        if q.get("threads_only"):
            meta["threads_only"] = True
        lines = [
            f"![投稿する画像]({RAW + q['file']})",
            "",
            "**投稿してよければ、このページに `OK` とコメントしてください。** 1〜2分でInstagramに投稿されます。",
            "投稿しない場合は `NG` とコメントしてください。",
            "",
        ]
        if q["kind"] == "story":
            lines += ["(Instagramのストーリーズは24時間で消えます。本文はありません。今日のうちに確認してください)"]
        else:
            lines += ["本文を直したいときは、このページの「…」→「Edit」で下の枠の中を書き換えてから `OK` してください。", "",
                      "### 本文", "```text", q["caption"], "```"]
        if q.get("threads"):
            lines += ["", "### Threadsの本文",
                      "(`OK` するとThreadsにも同じ画像で投稿されます。Threadsは500文字まで・リンクが押せます)",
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
