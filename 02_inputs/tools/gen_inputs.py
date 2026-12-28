#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""10835 输入素材生成器（唯一真源 → data.json / data.csv / scene.json / palette.json / src/data.js / 参考图）。

用法：
    python3 02_inputs/tools/gen_inputs.py            # 写数据与配置 + 派生 data.js / data.csv
    python3 02_inputs/tools/gen_inputs.py --frames   # 另用 Playwright 截 3 张参照图（设计稿 + 交互态）
全部指标、目标值、异常规则与日数据都在本文写死（固定 seed），不联网、无第三方素材。
"""
import argparse
import csv
import datetime
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.dirname(HERE)
PKG = os.path.dirname(INPUTS)
REF = os.path.join(PKG, "03_reference")

SEED = 2026110835
N_DAYS = 30
LAST_DATE = datetime.date(2026, 12, 1)
WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

PALETTE = {
    "paper": "#fbfaf6", "card": "#ffffff", "ink": "#1f2b33", "inkSoft": "#5a6b76",
    "grid": "#e4e8eb", "axis": "#c3cdd4", "teal": "#1d8a86", "coral": "#e05a43",
    "amber": "#e2a12e", "indigo": "#4c5fb3", "mint": "#d8efe9", "sand": "#f6efe1",
    "rose": "#fbe6e0", "muted": "#8b98a1", "white": "#ffffff",
}

METRICS = [
    {"key": "rhr",   "name": "静息心率",   "unit": "bpm", "goal": 65,   "goalDir": "max", "decimals": 0, "chart": "line"},
    {"key": "hrv",   "name": "心率变异性", "unit": "ms",  "goal": 45,   "goalDir": "min", "decimals": 0, "chart": "line"},
    {"key": "sleep", "name": "睡眠时长",   "unit": "min", "goal": 420,  "goalDir": "min", "decimals": 0, "chart": "stacked"},
    {"key": "steps", "name": "步数",       "unit": "步",  "goal": 8000, "goalDir": "min", "decimals": 0, "chart": "bar"},
    {"key": "spo2",  "name": "血氧饱和度", "unit": "%",   "goal": 95,   "goalDir": "min", "decimals": 1, "chart": "line"},
]

# 汇总统计只对 5 个「有目标值」的指标算；体重只在当日详情展示（无目标，不计达标）
DETAIL_FIELDS = ["rhr", "hrv", "sleep", "steps", "spo2", "weight"]
DETAIL_EXTRA = {"weight": {"name": "体重", "unit": "kg", "decimals": 1}}

# 睡眠分期：stack 四段之和 = inBed = sleep(min) + awake；睡眠时长本身 = deep + light + rem（不含清醒）
SLEEP_STAGES = [
    {"key": "deep",  "name": "深睡",     "color": "#2f5f8f"},
    {"key": "light", "name": "浅睡",     "color": "#7fb2d9"},
    {"key": "rem",   "name": "快速眼动", "color": "#e79ab6"},
    {"key": "awake", "name": "清醒",     "color": "#e9c46a"},
]

ANOMALY_RULES = [
    {"key": "rhr_high",  "metric": "rhr",   "op": ">=", "threshold": 70,  "label": "静息心率 ≥70 bpm"},
    {"key": "hrv_low",   "metric": "hrv",   "op": "<=", "threshold": 34,  "label": "HRV ≤34 ms"},
    {"key": "sleep_low", "metric": "sleep", "op": "<",  "threshold": 360, "label": "睡眠 <360 min"},
    {"key": "spo2_low",  "metric": "spo2",  "op": "<",  "threshold": 95,  "label": "血氧 <95%"},
]

TREND = {"thirdMin": 1, "flatRatio": 0.01}

# 注入的异常日（0-based 索引 → 覆盖值）；其余日子生成范围严格落在全部规则阈值之内
INJECT = {
    4:  {"rhr": 76, "hrv": 31},
    11: {"sleep": 342},
    19: {"spo2": 94.2},
    26: {"rhr": 71, "sleep": 350},
}

SAMPLES_KEYS = [(7, "rhr"), (7, "sleep"), (30, "rhr"), (30, "sleep"), (30, "steps"), (30, "hrv")]


def op_hit(v, op, t):
    if op == ">=":
        return v >= t
    if op == "<=":
        return v <= t
    if op == "<":
        return v < t
    if op == ">":
        return v > t
    raise ValueError(op)


def build_days():
    rnd = random.Random(SEED)
    days = []
    for i in range(N_DAYS):
        d = LAST_DATE - datetime.timedelta(days=N_DAYS - 1 - i)
        rec = {
            "date": d.isoformat(),
            "weekday": WEEKDAYS[d.weekday()],
            "index": i,
            "rhr": 59 + rnd.randint(0, 5),          # 59..64
            "hrv": 44 + rnd.randint(0, 12),         # 44..56
            "sleep": 420 + rnd.randint(0, 50),      # 420..470
            "steps": 6200 + rnd.randint(0, 5200),
            "spo2": round(96 + rnd.choice([0.0, 0.3, 0.5, 1.0, 1.5]), 1),
            "weight": round(67.6 + i * 0.02 + rnd.uniform(-0.35, 0.35), 1),
        }
        for k, v in INJECT.get(i, {}).items():
            rec[k] = v
        # 睡眠分期：deep/rem/awake 按确定性比例取整，light 兜底配平
        deep = round(rec["sleep"] * (0.20 + 0.03 * ((i * 7) % 3) / 2.0))
        rem = round(rec["sleep"] * (0.19 + 0.04 * ((i * 5) % 3) / 2.0))
        awake = round(rec["sleep"] * (0.05 + 0.02 * ((i % 4) / 3.0)))
        light = rec["sleep"] - deep - rem
        rec.update({"deep": deep, "light": light, "rem": rem, "awake": awake,
                    "inBed": rec["sleep"] + awake})
        rec["flags"] = [r["key"] for r in ANOMALY_RULES if op_hit(rec[r["metric"]], r["op"], r["threshold"])]
        days.append(rec)
    return days


def trend_of(values):
    n = len(values)
    k = max(TREND["thirdMin"], n // 3)
    a = sum(values[:k]) / k
    b = sum(values[-k:]) / k
    base = sum(values) / n
    delta = b - a
    if abs(delta) <= TREND["flatRatio"] * max(abs(base), 1e-9):
        return "flat"
    return "up" if delta > 0 else "down"


def summary(days, metric_key):
    m = next(x for x in METRICS if x["key"] == metric_key)
    vals = [float(d[metric_key]) for d in days]
    avg = sum(vals) / len(vals)
    goal = sum(1 for v in vals if (v <= m["goal"] if m["goalDir"] == "max" else v >= m["goal"]))
    anoms = [d["date"] for d in days if d["flags"]]
    return {"avg": round(avg, 2), "goalDays": goal, "totalDays": len(days),
            "trend": trend_of(vals), "anomalyDays": len(anoms), "anomalyDates": anoms}


def scene():
    return {
        "schema": "clawhunt.b1.dashboard/1",
        "task_id": 10835,
        "title": "汀岚健康 · 一周体征看板（B1 数据看板·健康指标·专家）",
        "brand": "汀岚健康（虚构品牌）",
        "canvas": {"w": 1200, "h": 900},
        "ranges": [7, 30],
        "defaults": {"range": 7, "metric": "rhr"},
        "metrics": METRICS,
        "detailFields": DETAIL_FIELDS,
        "detailExtra": DETAIL_EXTRA,
        "sleepStages": SLEEP_STAGES,
        "anomaly": {"rules": ANOMALY_RULES,
                    "note": "窗口内某天命中任一规则即记该天为异常日；flags 为命中的规则 key 列表"},
        "trend": dict(TREND, note="窗口前 1/3 均值 vs 后 1/3 均值（k=max(thirdMin, n//3)），差值 ≤ flatRatio×窗口均值 记 flat"),
        "summaryFormulas": {
            "avg": "窗口内该指标值的算术平均，保留 2 位（data-value）",
            "goalDays": "窗口内满足目标值的天数（goalDir=max 取 ≤goal，min 取 ≥goal）",
            "sleep": "睡眠时长 = deep + light + rem（不含 awake）；堆叠条四段之和 = inBed",
            "trend": "up / down / flat，见 trend 规则",
        },
        "samples": [
            dict({"range": r, "metric": m}, **summary(build_days()[-r:], m)) for r, m in SAMPLES_KEYS
        ],
    }


def write_all():
    days = build_days()
    sc = scene()
    with open(os.path.join(INPUTS, "data.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "schema": "clawhunt.b1.health/1",
            "task_id": 10835,
            "title": sc["title"],
            "note": "合成数据，非真实个人；由 02_inputs/tools/gen_inputs.py 以固定 seed 确定性生成，勿手改",
            "seed": SEED,
            "generated_by": "02_inputs/tools/gen_inputs.py",
            "rangeStart": days[0]["date"],
            "rangeEnd": days[-1]["date"],
            "days": days,
        }, fh, ensure_ascii=False, indent=1)
    cols = ["date", "weekday", "rhr", "hrv", "sleep", "deep", "light", "rem", "awake", "inBed",
            "steps", "spo2", "weight", "flags"]
    with open(os.path.join(INPUTS, "data.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for d in days:
            w.writerow([d["date"], d["weekday"], d["rhr"], d["hrv"], d["sleep"], d["deep"], d["light"],
                        d["rem"], d["awake"], d["inBed"], d["steps"], d["spo2"], d["weight"],
                        "|".join(d["flags"])])
    with open(os.path.join(INPUTS, "scene.json"), "w", encoding="utf-8") as fh:
        json.dump(sc, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(INPUTS, "palette.json"), "w", encoding="utf-8") as fh:
        json.dump({"task_id": 10835, "palette": PALETTE, "keys": list(PALETTE.keys()),
                   "sleepStages": SLEEP_STAGES}, fh, ensure_ascii=False, indent=2)
    bundle = {"scene": sc, "data": json.load(open(os.path.join(INPUTS, "data.json"), encoding="utf-8")),
              "palette": PALETTE}
    js = ("// 由 02_inputs/tools/gen_inputs.py 生成，勿手改（真源 = 02_inputs/data.json + scene.json）\n"
          "window.__PACK = " + json.dumps(bundle, ensure_ascii=False, indent=1) + ";\n")
    os.makedirs(os.path.join(REF, "src"), exist_ok=True)
    with open(os.path.join(REF, "src", "data.js"), "w", encoding="utf-8") as fh:
        fh.write(js)
    anom = [d["date"] for d in days if d["flags"]]
    print("days=%d metrics=%d seed=%d anomaly_days=%d flags=%d samples=%d"
          % (len(days), len(METRICS), SEED, len(anom), sum(len(d["flags"]) for d in days), len(sc["samples"])))
    print("anomaly_dates=" + ",".join(anom))
    for s in sc["samples"]:
        print("sample range=%d metric=%-5s avg=%-7s goal=%d/%d trend=%-4s anom=%d"
              % (s["range"], s["metric"], s["avg"], s["goalDays"], s["totalDays"], s["trend"], s["anomalyDays"]))


def frames():
    """截 3 张参照图：设计稿构图（7 天 rhr）+ 30 天睡眠堆叠（选中异常日）+ 30 天步数（异常日高亮 + tooltip）。"""
    from playwright.sync_api import sync_playwright
    out_dir = os.path.join(INPUTS, "参考图")
    os.makedirs(out_dir, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--force-device-scale-factor=1"])
        pg = br.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=1)
        pg.goto("file://" + os.path.join(REF, "index.html"))
        pg.wait_for_function("() => window.Dashboard && window.Dashboard.ready === true")
        shots = [
            ("d01_设计稿_7天_静息心率", None, None, None),
            ("d02_交互态_30天_睡眠分期_选中异常日", 30, "sleep", "2026-11-28"),
            ("d03_交互态_30天_步数_异常日高亮", 30, "steps", "2026-11-06"),
        ]
        for tag, rng, metric, day in shots:
            pg.evaluate("() => { window.Dashboard.setRange(7); window.Dashboard.setMetric('rhr'); window.Dashboard.hoverDay(null); }")
            if rng:
                pg.evaluate("(r) => window.Dashboard.setRange(r)", rng)
            if metric:
                pg.evaluate("(m) => window.Dashboard.setMetric(m)", metric)
            if day:
                pg.evaluate("(d) => { window.Dashboard.selectDay(d); window.Dashboard.hoverDay(d); }", day)
            pg.wait_for_timeout(160)
            pg.screenshot(path=os.path.join(out_dir, tag + ".png"))
            print("frame", tag)
        br.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", action="store_true")
    a = ap.parse_args()
    write_all()
    if a.frames:
        frames()
