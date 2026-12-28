#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""10835「汀岚健康 · 一周体征看板」参考成品验收器（36 条机器断言）。

用法：
    python3 04_rubric/check_reference.py                 # 跑参考成品，写 evidence/verify_reference.{json,txt}
    python3 04_rubric/check_reference.py --target DIR    # 验别的目录（负例自测用）
    python3 04_rubric/check_reference.py --tag neg1      # 输出文件名后缀

断言三类：VIS 视觉/结构 8 条、FUN 功能/交互 10 条、QNT 定量/数值 18 条。
期望值不取自被测页面：全部由 02_inputs/data.json + scene.json 在本地 Python 独立重算（模型层）。
退出码 0 = 36/36 全绿；1 = 有红。数据为合成数据，非真实个人。
"""
import argparse
import io
import json
import os
import re
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, "02_inputs", "data.json"), encoding="utf-8"))
SCENE = json.load(open(os.path.join(ROOT, "02_inputs", "scene.json"), encoding="utf-8"))
METRICS = {m["key"]: m for m in SCENE["metrics"]}
RULES = SCENE["anomaly"]["rules"]
TREND = SCENE["trend"]
STAGES = [s["key"] for s in SCENE["sleepStages"]]
DAYS = DATA["days"]

CHECKS = []
CONSOLE = []
FAILED_REQ = []
REQUESTS = []


SPEC = ([(c, "VIS") for c in ("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8")]
        + [(c, "FUN") for c in ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10")]
        + [("Q%d" % i, "QNT") for i in range(1, 19)])
# 先占位：链路中断时未跑到的断言按 FAIL 记账（不会假装通过）
CHECKS = [{"id": i, "group": g, "title": "（未执行：前置步骤失效）", "ok": False,
           "expected": "-", "got": "未执行", "note": "harness 未跑到"} for i, g in SPEC]


def ck(cid, group, title, ok, expected="", got="", note=""):
    ok = bool(ok)
    rec = {"id": cid, "group": group, "title": title, "ok": ok,
           "expected": str(expected), "got": str(got), "note": note}
    for i, c in enumerate(CHECKS):
        if c["id"] == cid:
            CHECKS[i] = rec
            break
    else:
        CHECKS.append(rec)
    print("%s %s [%s] %s | 期望=%s 实际=%s%s" % (
        "PASS" if ok else "FAIL", cid, group, title, expected, got, (" | " + note) if note else ""))
    return ok


# ---------------- 独立模型层（不读被测页面）
def value_of(d, key):
    return d["sleep"] if key == "sleep" else d[key]


def mean(xs):
    return sum(xs) / len(xs)


def trend_of(vals):
    n = len(vals)
    k = max(TREND["thirdMin"], n // 3)
    a, b = mean(vals[:k]), mean(vals[n - k:])
    base = mean(vals)
    delta = b - a
    if abs(delta) <= TREND["flatRatio"] * max(abs(base), 1e-9):
        return "flat"
    return "up" if delta > 0 else "down"


def flags_by_rules(d):
    out = []
    for r in RULES:
        v = value_of(d, r["metric"])
        ok = {">=": v >= r["threshold"], ">": v > r["threshold"],
              "<=": v <= r["threshold"], "<": v < r["threshold"]}[r["op"]]
        if ok:
            out.append(r["key"])
    return out


def goal_ok(m, v):
    return v <= m["goal"] if m["goalDir"] == "max" else v >= m["goal"]


def model(rng, key):
    days = DAYS[-rng:]
    m = METRICS[key]
    vals = [float(value_of(d, key)) for d in days]
    return {
        "days": days, "vals": vals, "avg": mean(vals),
        "goalDays": sum(1 for v in vals if goal_ok(m, v)),
        "totalDays": len(days), "trend": trend_of(vals),
        "anomalies": [d["date"] for d in days if d["flags"]], "m": m,
    }


def near(a, b, tol=0.01):
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return False


# ---------------- 页面读取辅助
STATE_JS = "() => window.Dashboard ? window.Dashboard.getState() : null"
TILES_JS = """() => {
  const g = (k) => document.querySelector('[data-testid="' + k + '"]');
  const out = {};
  ['sum-avg','sum-goal','sum-trend','sum-anomaly'].forEach(k => {
    const e = g(k);
    out[k] = e ? {v: e.getAttribute('data-value'), t: e.getAttribute('data-total'),
                  txt: (e.textContent||'').replace(/\\s+/g,' ').trim()} : null;
  });
  return out;
}"""
DAYS_JS = """() => [...document.querySelectorAll('[data-testid="day"]')].map(g => ({
  date: g.getAttribute('data-date'), value: Number(g.getAttribute('data-value')),
  anomaly: g.getAttribute('data-anomaly') === '1', selected: g.getAttribute('data-selected') === '1',
  cy: g.getAttribute('data-cy') ? Number(g.getAttribute('data-cy')) : null,
  h: g.getAttribute('data-h') ? Number(g.getAttribute('data-h')) : null,
  segs: [...g.querySelectorAll('[data-testid="stack-seg"]')].map(s => ({
      stage: s.getAttribute('data-stage'), min: Number(s.getAttribute('data-min')),
      h: Number(s.getAttribute('data-h'))})),
  barH: g.querySelector('[data-testid="bar"]') ? Number(g.querySelector('[data-testid="bar"]').getAttribute('data-h')) : null
}))"""


def shot_colors(png_bytes):
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    cols = im.getcolors(maxcolors=10 ** 7) or []
    big = [c for (n, c) in cols if n >= 20]
    px = list(im.resize((240, 180)).getdata())
    lum = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for (r, g, b) in px) / len(px)
    return len(big), lum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=os.path.join(ROOT, "03_reference"))
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    target = os.path.abspath(args.target)
    ev_dir = os.path.join(ROOT, "evidence")
    shots_dir = os.path.join(ev_dir, "shots") if not args.tag else os.path.join(ev_dir, "negatives", "shots")
    os.makedirs(shots_dir, exist_ok=True)

    ERR = []
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--force-device-scale-factor=1"])
        ctx = br.new_context(viewport={"width": 1200, "height": 900}, device_scale_factor=1)
        page = ctx.new_page()
        page.on("console", lambda m: CONSOLE.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: CONSOLE.append("pageerror: " + str(e)))
        page.on("requestfailed", lambda r: FAILED_REQ.append(r.url))
        page.on("request", lambda r: REQUESTS.append(r.url))
        page.set_default_timeout(3500)
        page.goto("file://" + os.path.join(target, "index.html"))
        page.wait_for_function("() => window.Dashboard && window.Dashboard.ready === true", timeout=15000)

        try:
            def js(expr):
                return page.evaluate(expr)

            def state():
                return js(STATE_JS)

            # ---------- 截图 1：默认设计稿态
            png1 = page.screenshot()
            if not args.tag:
                open(os.path.join(shots_dir, "s01_7天_静息心率.png"), "wb").write(png1)

            # ================= VIS 视觉 / 结构 =================
            tabs = js("() => [...document.querySelectorAll('.metric-tab')].map(b => b.getAttribute('data-metric'))")
            rngs = js("() => [...document.querySelectorAll('.range-btn')].map(b => b.getAttribute('data-range'))")
            pressed_r = js("() => [...document.querySelectorAll('.range-btn')].filter(b => b.getAttribute('aria-pressed')==='true').length")
            pressed_t = js("() => [...document.querySelectorAll('.metric-tab')].filter(b => b.getAttribute('aria-pressed')==='true').length")
            ck("V1", "VIS", "5 个指标 tab + 2 个范围按钮，顺序与互斥高亮正确",
               tabs == ["rhr", "hrv", "sleep", "steps", "spo2"] and rngs == ["7", "30"] and pressed_r == 1 and pressed_t == 1,
               "tab=rhr,hrv,sleep,steps,spo2 range=7,30 各 1 个 pressed", "tab=%s range=%s pressed=%s/%s" % (tabs, rngs, pressed_t, pressed_r))

            tiles = js(TILES_JS)
            ck("V2", "VIS", "数值摘要区 4 个 tile 齐全且都带 data-value",
               all(tiles.get(k) and tiles[k]["v"] not in (None, "") for k in ("sum-avg", "sum-goal", "sum-trend", "sum-anomaly")),
               "4 个 tile 均有 data-value", {k: (v or {}).get("v") for k, v in tiles.items()})

            geo = js("() => ({sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,"
                     " ah: document.getElementById('app').scrollHeight, aw: document.getElementById('app').scrollWidth,"
                     " iw: window.innerWidth, ih: window.innerHeight})")
            ck("V3", "VIS", "画幅 1200×900 无横向/纵向溢出",
               geo["sw"] <= 1200 and geo["sh"] <= 900 and geo["ah"] <= 900 and geo["aw"] <= 1200,
               "scrollW<=1200 scrollH<=900 appH<=900", geo)

            ncol, lum = shot_colors(png1)
            ck("V4", "VIS", "主色数 ≥ 24（信息编码不靠单一色阶）", ncol >= 24, ">=24", ncol)
            ck("V5", "VIS", "平均亮度 > 200（明亮浅色主题，非暗调）", lum > 200, ">200", round(lum, 1))

            ext = [u for u in REQUESTS if not u.startswith("file://") and not u.startswith("data:")]
            ck("V6", "VIS", "零 console 错误 / 零失败请求 / 零外链依赖",
               not CONSOLE and not FAILED_REQ and not ext, "0 error / 0 failed / 0 external",
               {"console": CONSOLE[:3], "failed": FAILED_REQ[:3], "external": ext[:3]})

            aria = js("() => { const s = document.getElementById('chart'); return {role: s.getAttribute('role'), a: s.getAttribute('aria-label'),"
                      " grid: document.querySelectorAll('[data-testid=\"grid-line\"]').length,"
                      " goal: (document.querySelector('[data-testid=\"goal-line\"]')||{getAttribute:()=>null}).getAttribute('data-goal'),"
                      " legend: document.querySelectorAll('#legend .legend-item').length}; }")
            st0 = state()
            ck("V7", "VIS", "图表语义完整：role=img / aria-label 含指标与范围 / ≥3 网格线 / 目标线对齐目标值 / 图例 ≥2 项",
               aria["role"] == "img" and st0["metricName"] in aria["a"] and "7" in aria["a"] and aria["grid"] >= 3
               and near(aria["goal"], METRICS["rhr"]["goal"]) and aria["legend"] >= 2,
               "role=img aria含'静息心率'+'7' grid>=3 goal=65 legend>=2", aria)

            # 切到 30 天 + 睡眠，检查堆叠结构
            page.click('[data-testid="range-30"]') if js("() => !!document.querySelector('[data-testid=\"range-30\"]')") else page.click('.range-btn[data-range="30"]')
            page.click('.metric-tab[data-metric="sleep"]')
            page.wait_for_timeout(120)
            sl = js("""() => { const ds=[...document.querySelectorAll('[data-testid="day"]')];
                return {n: ds.length, segs: ds.map(g=>g.querySelectorAll('[data-testid="stack-seg"]').length),
                        stages: [...document.querySelectorAll('[data-testid="day"]:first-of-type [data-testid="stack-seg"]')].map(s=>s.getAttribute('data-stage')),
                        legendStages: [...document.querySelectorAll('#legend [data-stage]')].map(e=>e.getAttribute('data-stage')),
                        type: document.getElementById('chart').getAttribute('data-chart-type')}; }""")
            ck("V8", "VIS", "睡眠视图 = 30 根柱 × 4 段堆叠（deep/light/rem/awake）+ 4 个分期图例",
               sl["n"] == 30 and set(sl["segs"]) == {4} and sl["stages"] == STAGES and sl["legendStages"] == STAGES
               and sl["type"] == "stacked",
               "30 柱 × 4 段；stages=%s" % STAGES, {k: sl[k] for k in ("n", "type", "stages", "legendStages")})

            png2 = page.screenshot()
            if not args.tag:
                open(os.path.join(shots_dir, "s02_30天_睡眠堆叠.png"), "wb").write(png2)

            # ================= FUN 功能 / 交互 =================
            keys = ["range", "metric", "metricName", "unit", "avg", "goalDays", "totalDays", "trend", "anomalies", "activeDay"]
            ck("F1", "FUN", "window.Dashboard.getState() 契约 10 字段齐备且类型正确",
               isinstance(st0, dict) and all(k in st0 for k in keys)
               and isinstance(st0["anomalies"], list) and isinstance(st0["goalDays"], int) and isinstance(st0["avg"], (int, float)),
               "含 " + ",".join(keys), sorted(st0.keys()) if isinstance(st0, dict) else st0)

            # 回到默认态检查默认值
            page.reload()
            page.wait_for_function("() => window.Dashboard && window.Dashboard.ready === true")
            st = state()
            nd = js("() => document.querySelectorAll('[data-testid=\"day\"]').length")
            ck("F2", "FUN", "初始态 = 近 7 天 / 静息心率 / 折线图 / 7 个日元素 / 默认选中窗口最后一天",
               st["range"] == 7 and st["metric"] == "rhr" and st["chartType"] == "line" and nd == 7
               and st["activeDay"] == DAYS[-1]["date"],
               "7/rhr/line/7 天/%s" % DAYS[-1]["date"], {k: st[k] for k in ("range", "metric", "chartType", "activeDay")})

            page.click('.range-btn[data-range="30"]')
            page.wait_for_timeout(100)
            st30 = state()
            nd30 = js("() => document.querySelectorAll('[data-testid=\"day\"]').length")
            pr = js("() => [...document.querySelectorAll('.range-btn')].map(b=>b.getAttribute('aria-pressed'))")
            ck("F3", "FUN", "点「近 30 天」→ range=30 / 30 个日元素 / 高亮互斥切到 30",
               st30["range"] == 30 and nd30 == 30 and pr == ["false", "true"], "range=30 days=30 pressed=[false,true]",
               {"range": st30["range"], "days": nd30, "pressed": pr})

            page.click('.range-btn[data-range="7"]')
            page.wait_for_timeout(100)
            st7 = state()
            ck("F4", "FUN", "点「近 7 天」切回 7 天且日元素回到 7 个",
               st7["range"] == 7 and js("() => document.querySelectorAll('[data-testid=\"day\"]').length") == 7, "7 / 7", st7["range"])

            page.click('.metric-tab[data-metric="sleep"]')
            page.wait_for_timeout(100)
            ss = state()
            ct = js("() => document.getElementById('chart').getAttribute('data-chart-type')")
            ck("F5", "FUN", "点「睡眠时长」→ metric=sleep / chartType=stacked / 4 段图例出现",
               ss["metric"] == "sleep" and ss["chartType"] == "stacked" and ct == "stacked"
               and js("() => document.querySelectorAll('#legend [data-stage]').length") == 4,
               "sleep/stacked/4", {"metric": ss["metric"], "chartType": ct})

            ok_types = True
            got_types = {}
            for key, want in (("steps", "bar"), ("hrv", "line"), ("spo2", "line"), ("rhr", "line")):
                page.click('.metric-tab[data-metric="%s"]' % key)
                page.wait_for_timeout(80)
                got_types[key] = js("() => document.getElementById('chart').getAttribute('data-chart-type')")
                ok_types = ok_types and got_types[key] == want
            ck("F6", "FUN", "图表类型映射正确：steps=bar / rhr.hrv.spo2=line",
               ok_types, "{steps:bar,hrv:line,spo2:line,rhr:line}", got_types)

            page.click('.range-btn[data-range="30"]')
            page.click('.metric-tab[data-metric="steps"]')
            page.wait_for_timeout(120)
            page.hover('[data-testid="day"][data-date="2026-11-26"] [data-testid="day-hit"]')
            page.wait_for_timeout(150)
            tip = js("() => { const t=document.getElementById('tooltip'); return {hidden: t.hidden, date: t.getAttribute('data-date'),"
                     " val: t.getAttribute('data-value'), txt: (t.textContent||'').replace(/\\s+/g,' ').trim(),"
                     " r: t.getBoundingClientRect().toJSON()}; }")
            d26 = [d for d in DAYS if d["date"] == "2026-11-26"][0]
            page.mouse.move(6, 6)
            page.wait_for_timeout(120)
            hidden_after = js("() => document.getElementById('tooltip').hidden")
            ck("F7", "FUN", "hover 某日 → tooltip 出现且含日期/数值+单位；移出图表后自动隐藏",
               (not tip["hidden"]) and tip["date"] == "2026-11-26" and near(tip["val"], d26["steps"])
               and str(int(d26["steps"])) in tip["txt"] and "步" in tip["txt"] and hidden_after,
               "tooltip 显示 2026-11-26 / %d 步；移出后 hidden=true" % d26["steps"],
               {"hidden": tip["hidden"], "date": tip["date"], "txt": tip["txt"], "hidden_after_leave": hidden_after})

            page.click('[data-testid="day"][data-date="2026-11-21"] [data-testid="day-hit"]')
            page.wait_for_timeout(120)
            sel = js("""() => { const ds=[...document.querySelectorAll('[data-testid="day"]')];
                return {selDates: ds.filter(g=>g.getAttribute('data-selected')==='1').map(g=>g.getAttribute('data-date')),
                        rows: [...document.querySelectorAll('#day-rows li')].map(li=>({f: li.getAttribute('data-field'), v: Number(li.getAttribute('data-value'))})),
                        date: document.getElementById('day-date').textContent,
                        badge: document.getElementById('day-badge').textContent,
                        live: document.getElementById('aria-live').textContent}; }""")
            d21 = [d for d in DAYS if d["date"] == "2026-11-21"][0]
            rows_ok = [r["f"] for r in sel["rows"]] == SCENE["detailFields"] and all(
                near(r["v"], d21[r["f"]]) for r in sel["rows"])
            ck("F8", "FUN", "点击某日 → 唯一选中态 / 当日 6 项指标（含体重）与数据一致 / aria-live 播报",
               sel["selDates"] == ["2026-11-21"] and rows_ok and "2026-11-21" in sel["date"]
               and "2026-11-21" in sel["live"] and state()["activeDay"] == "2026-11-21",
               "selected=2026-11-21 6 行权重含 weight live 含日期",
               {"sel": sel["selDates"], "rows": len(sel["rows"]), "badge": sel["badge"], "live": sel["live"][:40]})

            page.click('.range-btn[data-range="30"]')
            page.wait_for_timeout(100)
            al = js("""() => { const l=[...document.querySelectorAll('#anomaly-list [data-testid="anom-item"]')];
                return {n: l.length, dates: l.map(i=>i.getAttribute('data-date')), rules: l.map(i=>i.getAttribute('data-rules')),
                        txt: l.map(i=>(i.textContent||'').replace(/\\s+/g,' ').trim())}; }""")
            st30 = state()
            ck("F9", "FUN", "异常日清单条目数/日期/规则与窗口内异常日一致，且含规则文字",
               al["n"] == st30["anomalyDays"] == 4 and al["dates"] == st30["anomalies"]
               and all(any(lb in t for t in al["txt"]) for lb in ["静息心率 ≥70 bpm", "睡眠 <360 min", "血氧 <95%"]),
               "4 条且日期一致、文字含规则标签", {"n": al["n"], "dates": al["dates"], "txt0": al["txt"][:1]})

            page.click('.range-btn[data-range="7"]')
            page.wait_for_timeout(120)
            before = state()["activeDay"]   # 切回 7 天后，窗口外日期自动落到窗口最后一天
            page.keyboard.press("ArrowLeft")
            page.wait_for_timeout(120)
            after = state()["activeDay"]
            ck("F10", "FUN", "键盘 ArrowLeft 把选中日往前移一天（可访问的键盘导航）",
               before == DAYS[-1]["date"] and after == DAYS[-2]["date"],
               "%s → %s" % (DAYS[-1]["date"], DAYS[-2]["date"]), "%s → %s" % (before, after))

            # 截图 3：30 天步数 + 悬停异常日
            page.click('.range-btn[data-range="30"]')
            page.click('.metric-tab[data-metric="steps"]')
            page.wait_for_timeout(120)
            page.hover('[data-testid="day"][data-date="2026-11-06"] [data-testid="day-hit"]')
            page.wait_for_timeout(160)
            png3 = page.screenshot()
            if not args.tag:
                open(os.path.join(shots_dir, "s03_30天_步数_悬停异常日.png"), "wb").write(png3)
            page.mouse.move(6, 6)

            # ================= QNT 定量 / 数值 =================
            # 助手：把页面切到指定组合并取 getState + tile 值
            def set_combo(rng, metric):
                page.click('.range-btn[data-range="%d"]' % rng)
                page.click('.metric-tab[data-metric="%s"]' % metric)
                page.wait_for_timeout(90)
                return state(), js(TILES_JS)

            s, t = set_combo(7, "rhr")
            mm = model(7, "rhr")
            ck("Q1", "QNT", "7 天静息心率均值 = 独立重算值（容差 0.01）且 totalDays=7",
               near(s["avg"], mm["avg"]) and s["totalDays"] == 7, round(mm["avg"], 2), s["avg"])

            s, t = set_combo(30, "rhr")
            mm30 = model(30, "rhr")
            ck("Q2", "QNT", "30 天静息心率均值 = 独立重算值（容差 0.01）",
               near(s["avg"], mm30["avg"]) and s["totalDays"] == 30, round(mm30["avg"], 2), s["avg"])

            g7 = model(7, "rhr")["goalDays"]
            g30 = model(30, "rhr")["goalDays"]
            s7c, _ = set_combo(7, "rhr")
            s30c, _ = set_combo(30, "rhr")
            ck("Q3", "QNT", "静息心率达标天数（≤65）= 独立重算值：7 天 %d / 30 天 %d" % (g7, g30),
               s7c["goalDays"] == g7 and s30c["goalDays"] == g30, "%d/%d" % (g7, g30), "%d/%d" % (s7c["goalDays"], s30c["goalDays"]))

            s, _ = set_combo(7, "rhr")
            ck("Q4", "QNT", "7 天静息心率趋势方向 = 独立重算（前/后 1/3 窗对比，1% 内记持平）",
               s["trend"] == model(7, "rhr")["trend"], model(7, "rhr")["trend"], s["trend"])

            s, _ = set_combo(30, "steps")
            ck("Q5", "QNT", "30 天步数趋势方向 = 独立重算",
               s["trend"] == model(30, "steps")["trend"], model(30, "steps")["trend"], s["trend"])

            s, _ = set_combo(30, "rhr")
            bad_flags = [(d["date"], d["flags"], flags_by_rules(d)) for d in DAYS if d["flags"] != flags_by_rules(d)]
            ck("Q6", "QNT", "30 天异常日集合 = 由规则独立重算；data.json 的 flags 也与规则一致",
               s["anomalies"] == model(30, "rhr")["anomalies"] and not bad_flags,
               model(30, "rhr")["anomalies"], {"anomalies": s["anomalies"], "flag_mismatch": bad_flags[:2]})

            s, _ = set_combo(7, "rhr")
            ck("Q7", "QNT", "7 天异常日 = 窗口内子集（不是 30 天的全部）",
               s["anomalies"] == model(7, "rhr")["anomalies"] == ["2026-11-28"],
               ["2026-11-28"], s["anomalies"])

            bad_avg, got_avg = [], {}
            for key in ("rhr", "hrv", "sleep", "steps", "spo2"):
                s, _ = set_combo(7, key)
                m7 = model(7, key)
                got_avg[key] = s["avg"]
                if not near(s["avg"], m7["avg"]):
                    bad_avg.append((key, round(m7["avg"], 2), s["avg"]))
            ck("Q8", "QNT", "五个指标 7 天均值逐个 = 独立重算（容差 0.01）", not bad_avg, "5/5 命中", got_avg, str(bad_avg[:2]))

            bad_g, got_g = [], {}
            for key in ("rhr", "hrv", "sleep", "steps", "spo2"):
                s, _ = set_combo(30, key)
                m30 = model(30, key)
                got_g[key] = "%d/%d" % (s["goalDays"], s["totalDays"])
                if s["goalDays"] != m30["goalDays"] or s["totalDays"] != 30:
                    bad_g.append((key, m30["goalDays"], s["goalDays"]))
            ck("Q9", "QNT", "五个指标 30 天达标天数逐个 = 独立重算（目标方向 max/min 分别处理）", not bad_g, "5/5 命中", got_g, str(bad_g[:2]))

            # 睡眠堆叠：段和 = 在床时长；睡眠值 = deep+light+rem
            s, _ = set_combo(30, "sleep")
            dj = js(DAYS_JS)
            seg_bad, sleep_bad = [], []
            for rec in dj:
                d = [x for x in DAYS if x["date"] == rec["date"]][0]
                if sum(sg["min"] for sg in rec["segs"]) != d["inBed"]:
                    seg_bad.append((rec["date"], sum(sg["min"] for sg in rec["segs"]), d["inBed"]))
                if d["deep"] + d["light"] + d["rem"] != d["sleep"] or d["sleep"] + d["awake"] != d["inBed"]:
                    sleep_bad.append(rec["date"])
            ck("Q10", "QNT", "30 天睡眠堆叠：四段分钟数之和 = inBed，且 sleep=deep+light+rem、inBed=sleep+awake",
               not seg_bad and not sleep_bad, "30/30 段和一致", {"seg_bad": seg_bad[:2], "sleep_bad": sleep_bad[:2]})

            ratios, h_sum_bad = [], []
            for rec in dj:
                for sg in rec["segs"]:
                    ratios.append(sg["h"] / max(sg["min"], 1))
                if abs(sum(sg["h"] for sg in rec["segs"]) - rec["h"]) > 0.6:
                    h_sum_bad.append(rec["date"])
            rmin, rmax = min(ratios), max(ratios)
            ck("Q11", "QNT", "堆叠段像素高度 ∝ 分钟数（各段 h/min 比值离散 < 1%）且日柱高 = 四段之和",
               (rmax - rmin) / max(rmin, 1e-9) < 0.01 and not h_sum_bad,
               "比值离散 <1%", {"ratio_min": round(rmin, 4), "ratio_max": round(rmax, 4), "h_sum_bad": h_sum_bad[:2]})

            # 折线：点 y 与数值单调
            s, _ = set_combo(30, "rhr")
            dj = js(DAYS_JS)
            pts = js("() => (document.querySelector('[data-testid=\"line-path\"]').getAttribute('points')||'').trim().split(/\\s+/).length")
            vmax = max(dj, key=lambda r: r["value"])
            vmin = min(dj, key=lambda r: r["value"])
            ck("Q12", "QNT", "折线：polyline 点数 = 天数，且数值最大者 y 最小 / 最小者 y 最大（y 轴方向正确）",
               pts == 30 and vmax["cy"] <= min(r["cy"] for r in dj) + 0.01 and vmin["cy"] >= max(r["cy"] for r in dj) - 0.01,
               "30 点；max值→最小y", {"pts": pts, "vmax": (vmax["date"], vmax["cy"]), "cy_min": min(r["cy"] for r in dj)})

            # 柱状：高度比例
            s, _ = set_combo(30, "steps")
            dj = js(DAYS_JS)
            brat = [r["barH"] / max(r["value"], 1) for r in dj if r["barH"]]
            top = max(dj, key=lambda r: r["value"])
            ck("Q13", "QNT", "柱状：高度 ∝ 数值（h/value 离散 < 1%），最高值对应最高柱",
               len(brat) == 30 and (max(brat) - min(brat)) / max(min(brat), 1e-9) < 0.01 and top["barH"] >= max(r["barH"] for r in dj) - 0.01,
               "30 根；离散 <1%", {"n": len(brat), "spread": round((max(brat) - min(brat)) / min(brat), 5)})

            # 异常日高亮（30 天）
            dj = js(DAYS_JS)
            hi = [r["date"] for r in dj if r["anomaly"]]
            marks = js("() => document.querySelectorAll('[data-testid=\"anom-mark\"]').length")
            ck("Q14", "QNT", "异常日高亮：data-anomaly=1 的日元素 = 规则命中日（4 天），且各有 ▲ 标记",
               hi == model(30, "steps")["anomalies"] and marks == 4, model(30, "steps")["anomalies"], {"hi": hi, "marks": marks})

            # tooltip 数值
            page.hover('[data-testid="day"][data-date="2026-11-13"] [data-testid="day-hit"]')
            page.wait_for_timeout(150)
            tip2 = js("() => { const t=document.getElementById('tooltip'); return {h: t.hidden, v: t.getAttribute('data-value'),"
                      " txt: (t.textContent||'').replace(/\\s+/g,' ').trim(), date: t.getAttribute('data-date')}; }")
            d13 = [x for x in DAYS if x["date"] == "2026-11-13"][0]
            ck("Q15", "QNT", "tooltip 数值 = 该日该指标真值（含单位与异常说明）",
               (not tip2["h"]) and tip2["date"] == "2026-11-13" and near(tip2["v"], d13["steps"])
               and ("%d" % d13["steps"]) in tip2["txt"] and "异常" in tip2["txt"],
               "%d 步 + 异常说明" % d13["steps"], {"v": tip2["v"], "txt": tip2["txt"]})
            page.mouse.move(6, 6)

            # tile data-value ↔ state
            s, t = set_combo(30, "sleep")
            ck("Q16", "QNT", "摘要 tile 的 data-value 与 state 一致（avg 两位 / goalDays / trend / anomalyDays）",
               near(t["sum-avg"]["v"], s["avg"], 0.005) and int(t["sum-goal"]["v"]) == s["goalDays"]
               and t["sum-goal"]["t"] == str(s["totalDays"]) and t["sum-trend"]["v"] == s["trend"]
               and int(t["sum-anomaly"]["v"]) == s["anomalyDays"],
               {"avg": round(s["avg"], 2), "goal": s["goalDays"], "trend": s["trend"], "anom": s["anomalyDays"]},
               {"avg": t["sum-avg"]["v"], "goal": t["sum-goal"]["v"], "trend": t["sum-trend"]["v"], "anom": t["sum-anomaly"]["v"]})

            # aria 随交互更新
            ar2 = js("() => { const s=document.getElementById('chart'); const l=document.getElementById('aria-live');"
                     " return {a: s.getAttribute('aria-label'), role: s.getAttribute('role'), live: l ? (l.getAttribute('aria-live')||'') : null,"
                     " rows: document.querySelectorAll('#day-rows li').length}; }")
            rd = js("() => document.querySelectorAll('#chart [data-testid=\"reduced-note\"], .sel-band').length")
            ck("Q17", "QNT", "无障碍：aria-label 随指标+范围更新（睡眠/30/堆叠），aria-live 区域存在，选中带存在",
               "睡眠时长" in ar2["a"] and "30" in ar2["a"] and "堆叠" in ar2["a"] and ar2["role"] == "img"
               and ar2["live"] in ("polite", "assertive") and rd >= 1,
               "aria-label 含 睡眠时长/30/堆叠；aria-live=polite；selected-band≥1", ar2)

            # 睡眠均值口径：不含 awake
            s, _ = set_combo(30, "sleep")
            m30s = model(30, "sleep")
            inbed_avg = mean([d["inBed"] for d in DAYS])
            ck("Q18", "QNT", "睡眠口径：均值 = mean(deep+light+rem) 而非 mean(在床时长)（两者差 > 10 min）",
               near(s["avg"], m30s["avg"]) and abs(s["avg"] - inbed_avg) > 10,
               round(m30s["avg"], 2), {"avg": s["avg"], "inbed_avg": round(inbed_avg, 2)})

        except Exception as exc:
            ERR.append(type(exc).__name__+": "+str(exc).replace("\n"," ")[:240])
        br.close()

    # ---------------- 汇总
    groups = {"VIS": 0, "FUN": 0, "QNT": 0}
    passed = 0
    for c in CHECKS:
        groups[c["group"]] += 1
        passed += 1 if c["ok"] else 0
    total = len(CHECKS)
    failed = [c["id"] for c in CHECKS if not c["ok"]]
    verdict = "PASS" if passed == total else "FAIL"
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    payload = {"task_id": 10835, "target": target, "ran_at": ts, "passed": passed, "total": total,
               "verdict": verdict, "failed": failed, "groups": groups, "checks": CHECKS,
               "harness_errors": ERR, "console": CONSOLE, "failed_requests": FAILED_REQ, "external_requests": [u for u in REQUESTS if not u.startswith("file://")]}
    suffix = ("_" + args.tag) if args.tag else ""
    jp = os.path.join(ev_dir, "verify_reference%s.json" % suffix)
    tp = os.path.join(ev_dir, "verify_reference%s.txt" % suffix)
    json.dump(payload, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lines = ["# 10835 参考成品验收原始输出（check_reference.py 真跑 Playwright）",
             "date -Is: " + ts,
             "target: " + target,
             "断言总数: %d（VIS %d / FUN %d / QNT %d）" % (total, groups["VIS"], groups["FUN"], groups["QNT"]),
             "结果: %d/%d passed · verdict=%s" % (passed, total, verdict),
             "失败项: " + (", ".join(failed) if failed else "无"),
             "链路异常: " + ("无" if not ERR else " / ".join(ERR)),
             "console 错误: %d · 失败请求: %d · 外链请求: %d" % (len(CONSOLE), len(FAILED_REQ), len(payload["external_requests"])),
             "截图: evidence/shots/（默认 7 天 / 30 天睡眠堆叠 / 30 天步数悬停异常日）",
             "",
             "===== 逐条断言 ====="]
    for c in CHECKS:
        lines.append("%s %s [%s] %s | 期望=%s 实际=%s" % ("PASS" if c["ok"] else "FAIL", c["id"], c["group"],
                                                        c["title"], c["expected"], c["got"]))
    lines.append("")
    lines.append("SUMMARY %d/%d passed verdict=%s failed=%s" % (passed, total, verdict, ",".join(failed) or "-"))
    open(tp, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    print("")
    print("SUMMARY %d/%d passed verdict=%s failed=%s" % (passed, total, verdict, ",".join(failed) or "-"))
    print("WROTE " + os.path.relpath(tp, ROOT) + " ; " + os.path.relpath(jp, ROOT))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
