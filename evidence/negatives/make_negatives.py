#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""10835 验收器负例自测：造 2 个「改坏」的参考成品副本，确认 check_reference.py 会判红。

副本落在 /tmp/neg10835/（不进 pkg 正式目录、不进 source-manifest），每次运行重建。
用法：python3 evidence/negatives/make_negatives.py   → 产出 evidence/verify_reference_neg{1,2}.{json,txt}
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(PKG, "03_reference")
WORK = "/tmp/neg10835"
CHECKER = os.path.join(PKG, "04_rubric", "check_reference.py")

MUTATIONS = {
    # neg1：7/30 天切换写死（setRange 忽略入参，永远 7 天）+ 高亮按钮照旧切 → 切换失效
    "neg1": [
        ("st.range = n;", "st.range = 7; /* BUG: 7/30 切换写死 */"),
    ],
    # neg2：睡眠均值口径错——把「在床时长（含清醒）」当睡眠时长
    "neg2": [
        ('function valueOf(d, key) { return key === "sleep" ? d.sleep : d[key]; }', 'function valueOf(d, key) { return key === "sleep" ? d.inBed : d[key]; } /* BUG: 睡眠均值把清醒算进去 */'),
    ],
}


def build(tag):
    dst = os.path.join(WORK, tag)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(SRC, dst)
    p = os.path.join(dst, "src", "app.js")
    js = open(p, encoding="utf-8").read()
    for old, new in MUTATIONS[tag]:
        if old not in js:
            raise SystemExit("负例 %s 的注入点没找到：%s" % (tag, old[:60]))
        js = js.replace(old, new, 1)
    open(p, "w", encoding="utf-8").write(js)
    return dst


def main():
    out = {}
    for tag in ("neg1", "neg2"):
        dst = build(tag)
        r = subprocess.run([sys.executable, CHECKER, "--target", dst, "--tag", tag],
                           capture_output=True, text=True)
        jp = os.path.join(PKG, "evidence", "verify_reference_%s.json" % tag)
        j = json.load(open(jp, encoding="utf-8"))
        out[tag] = {"exit": r.returncode, "passed": j["passed"], "total": j["total"],
                    "verdict": j["verdict"], "failed": j["failed"]}
        print("%s → exit=%d %d/%d verdict=%s failed=%s" % (tag, r.returncode, j["passed"], j["total"],
                                                           j["verdict"], ",".join(j["failed"])))
    ok = all(v["exit"] == 1 and v["verdict"] == "FAIL" for v in out.values())
    json.dump(out, open(os.path.join(PKG, "evidence", "negatives", "negative_results.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("NEGATIVES %s" % ("OK（两个负例都被判红）" if ok else "UNEXPECTED（有负例没被判红）"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
