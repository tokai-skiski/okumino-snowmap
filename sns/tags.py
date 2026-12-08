"""Instagramのハッシュタグは1投稿5個まで(2025年12月〜)。多いときに5個へ絞る。

残し方:そのテーマ・スキー場に固有のタグを先頭から3個 + 共通タグ(#奥美濃 #岐阜スキー場 …)の優先順で残りを埋める。
  python sns/tags.py <ファイル>  … ファイル内の本文(タグ行)を絞って上書き(確認用)
"""
import re

MAX = 5
COMMON = ["#奥美濃", "#岐阜スキー場", "#名古屋スキー", "#名古屋からスキー", "#東海スキー", "#郡上", "#郡上市",
          "#スキー", "#スノボ", "#スノーボード", "#名古屋から日帰り", "#日帰りスキー"]
TAG = re.compile(r"(?<![\w&])#[^\s#]+")


def pick(tags, n=MAX):
    own = [t for t in tags if t not in COMMON]
    keep = own[:3]
    keep += [t for t in COMMON if t in tags][: n - len(keep)]
    keep += [t for t in own[3:]][: n - len(keep)]
    return [t for t in tags if t in keep]   # 元の順番のまま


def limit(caption, n=MAX):
    tags = list(dict.fromkeys(TAG.findall(caption or "")))
    if len(TAG.findall(caption or "")) <= n:
        return caption
    keep, used = set(pick(tags, n)), set()

    def rep(m):
        t = m.group(0)
        if t in keep and t not in used:
            used.add(t)
            return t
        return ""
    out = []
    for ln in TAG.sub(rep, caption).split("\n"):
        out.append(re.sub(r"[ \u3000]{2,}", " ", ln).rstrip() if ln.strip() else ln)
    s = "\n".join(out)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    return s


if __name__ == "__main__":
    import sys
    t = open(sys.argv[1], encoding="utf-8").read()
    print(limit(t))
