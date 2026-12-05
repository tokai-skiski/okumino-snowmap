"""道路カメラの静止画から車・人の数を数えて data/camera_counts.csv に追記する。

- 岐阜県「道の情報」のカメラ(郡上土木事務所の管内)を10分ごとに取得
- 画像は保存しない(数えた数字と画像の明るさ等の状態だけを残す)
- 画像認識は YOLOX-s(Apache-2.0、COCO学習済み)を onnxruntime で動かす
"""
import csv
import io
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import numpy as np
from PIL import Image, ImageStat

JST = timezone(timedelta(hours=9))
# GitHub(海外)からは https が遮断されるため、Actions では http を使う(環境変数 DOURO_BASE)
BASE = os.environ.get("DOURO_BASE", "https://douro.pref.gifu.lg.jp/")
UA = {"User-Agent": "Mozilla/5.0 (okumino-snowmap; research)"}
OUT = os.path.join("data", "camera_counts.csv")
STATE = os.path.join("data", "camera_state.json")
MODEL = os.environ.get("YOLOX_MODEL", "yolox_s.onnx")

# 対象カメラ(id: 用途メモ)。郡上土木事務所の管内のスキー場への道
TARGET = {
    5010: "高鷲IC前(県道45号)",
    5006: "国道158号 高鷲町西洞",
    5005: "国道158号 高鷲町大鷲",
    5001: "国道158号 高鷲町ひるがの",
    5003: "国道158号 白鳥町歩岐島",
    5008: "国道472号 明宝奥住",
    5004: "国道472号 明宝二間手",
    5011: "県道314号 白鳥町石徹白",
}

COCO = {2: "car", 5: "bus", 7: "truck", 0: "person", 3: "motorcycle"}
CONF = 0.30
NMS_IOU = 0.45
HEADER = ["取得時刻", "撮影時刻", "カメラID", "地点", "方向", "画像",
          "car", "truck", "bus", "person", "明るさ", "コントラスト", "状態"]


def get(url, timeout=45, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last = e
            print(f"再試行 {i+1}/{tries} {url} {e}", file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise last


def preprocess(img, size=640):
    a = np.array(img.convert("RGB"))[:, :, ::-1]  # BGR
    h, w = a.shape[:2]
    r = min(size / h, size / w)
    nh, nw = int(h * r), int(w * r)
    resized = np.array(Image.fromarray(a[:, :, ::-1]).resize((nw, nh), Image.BILINEAR))[:, :, ::-1]
    pad = np.full((size, size, 3), 114, dtype=np.uint8)
    pad[:nh, :nw] = resized
    x = pad.transpose(2, 0, 1)[None].astype(np.float32)
    return x, r


def decode(out, size=640):
    grids, strides = [], []
    for s in (8, 16, 32):
        n = size // s
        yv, xv = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
        grids.append(np.stack((xv, yv), 2).reshape(-1, 2))
        strides.append(np.full((n * n, 1), s))
    grids = np.concatenate(grids)
    strides = np.concatenate(strides)
    out[..., :2] = (out[..., :2] + grids) * strides
    out[..., 2:4] = np.exp(out[..., 2:4]) * strides
    return out


def nms(boxes, scores, iou):
    x1, y1, x2, y2 = boxes.T
    areas = (x2 - x1) * (y2 - y1)
    order = scores.argsort()[::-1]
    keep = []
    while order.size:
        i = order[0]
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]]); yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]]); yy2 = np.minimum(y2[i], y2[order[1:]])
        inter = np.maximum(0, xx2 - xx1) * np.maximum(0, yy2 - yy1)
        o = inter / (areas[i] + areas[order[1:]] - inter + 1e-9)
        order = order[1:][o <= iou]
    return keep


def detect(sess, img):
    x, r = preprocess(img)
    out = sess.run(None, {sess.get_inputs()[0].name: x})[0][0]
    out = decode(out)
    obj = out[:, 4:5] * out[:, 5:]
    cls = obj.argmax(1)
    score = obj.max(1)
    m = (score >= CONF) & np.isin(cls, list(COCO))
    if not m.any():
        return []
    b = out[m, :4]
    boxes = np.stack([b[:, 0] - b[:, 2] / 2, b[:, 1] - b[:, 3] / 2,
                      b[:, 0] + b[:, 2] / 2, b[:, 1] + b[:, 3] / 2], 1) / r
    sc, cl = score[m], cls[m]
    res = []
    for c in set(cl.tolist()):
        idx = np.where(cl == c)[0]
        for k in nms(boxes[idx], sc[idx], NMS_IOU):
            res.append((COCO[c], float(sc[idx][k]), boxes[idx][k].tolist()))
    return res


def condition(img):
    g = img.convert("L")
    st = ImageStat.Stat(g)
    bright, contrast = st.mean[0], st.stddev[0]
    a = np.asarray(img.convert("RGB").resize((160, 120)), dtype=np.int16)
    gray_mode = float(np.abs(a[..., 0] - a[..., 1]).mean() + np.abs(a[..., 1] - a[..., 2]).mean()) < 4
    if gray_mode:
        cond = "夜(白黒)" if bright >= 40 else "夜・暗い"
    elif bright < 40:
        cond = "夜・暗い"
    elif contrast < 25:
        cond = "霧・雪・白飛び"
    else:
        cond = "良"
    return round(bright, 1), round(contrast, 1), cond


def main():
    import onnxruntime as ort
    now = datetime.now(JST).strftime("%Y-%m-%d %H:%M")
    master = {c["id"]: c for c in json.loads(get(BASE + "api/getCameraMaster"))["vals"]}
    cams = json.loads(get(BASE + "api/getCamera"))["vals"]
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    sess = ort.InferenceSession(MODEL, providers=["CPUExecutionProvider"])
    rows = []
    for c in cams:
        if c["id"] not in TARGET:
            continue
        mm = master.get(c["id"], {})
        for ci in c.get("cameraImg", []):
            key = ci["img"]
            if state.get(key) == ci["ts"]:
                continue  # 前回と同じ画像
            try:
                img = Image.open(io.BytesIO(get(BASE + ci["img"])))
                img.load()
            except Exception as e:
                print("取得失敗", key, e, file=sys.stderr)
                continue
            b, ct, cond = condition(img)
            cnt = {"car": 0, "truck": 0, "bus": 0, "person": 0}
            for name, s, box in detect(sess, img):
                if name in cnt:
                    cnt[name] += 1
            ts = ci["ts"]
            shot = f"{ts[0:4]}-{ts[4:6]}-{ts[6:8]} {ts[8:10]}:{ts[10:12]}"
            rows.append([now, shot, c["id"], mm.get("pointName", TARGET[c["id"]]), ci.get("caption", ""),
                         key.split("/")[-1], cnt["car"], cnt["truck"], cnt["bus"], cnt["person"], b, ct, cond])
            state[key] = ts
            time.sleep(0.5)
    new = not os.path.exists(OUT)
    with open(OUT, "a", newline="", encoding="utf-8-sig" if new else "utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADER)
        w.writerows(rows)
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{now} {len(rows)}枚を集計")


if __name__ == "__main__":
    main()
