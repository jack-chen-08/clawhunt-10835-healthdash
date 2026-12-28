#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""10835 交付包来源清单：生成 / 自校验（字节 + sha256）。

    python3 verify_sources.py --write     # 由磁盘现状重建 source-manifest.json
    python3 verify_sources.py             # 逐文件核对：missing / mismatch / extra

退出码 0 表示 missing=0 mismatch=0 extra=0。清单不覆盖自身与带时间戳的验收产物（见 EXCLUDE）。
"""
import hashlib
import json
import os
import sys
import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(ROOT, "source-manifest.json")
# 不进清单：清单自身、git 元数据、pycache、带时间戳/会被重跑的验收产物
EXCLUDE_PREFIX = (
    "source-manifest.json",
    ".git/",
    "__pycache__/",
    "evidence/verify_reference",
    "evidence/run_evidence.log",
)
EXCLUDE_DIR_PARTS = ("__pycache__", ".git", ".pytest_cache")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def walk():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIR_PARTS)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            if any(rel == p or rel.startswith(p) for p in EXCLUDE_PREFIX):
                continue
            out.append(rel)
    return sorted(out)


CODE_PREFIX = ("03_reference/src/", "03_reference/index.html", "02_inputs/scene.json", "02_inputs/data.json", "02_inputs/palette.json", "02_inputs/tools/", "02_inputs/REPRO.md")
BAD_TOKENS = ("api_key", "apikey", "bearer ", "password", "secret", "postgres://", "mysql://", "mongodb://", "authorization:")
EXT_TOKENS = ("http://", "https://", "//cdn", "src=\"http")


def scan():
    """合规扫描：代码/数据里不应出现外链与凭证字样；PNG 只应来自参考图与验收截图。"""
    ext, cred = [], []
    for rel in walk():
        if rel.endswith((".png", ".csv", ".txt", ".md")):
            continue
        if not (rel.startswith(CODE_PREFIX)):
            continue
        with open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        # 合法例外：SVG 命名空间常量、文档里的本机 localhost 地址
        txt = txt.replace("http://www.w3.org/", "").replace("http://localhost", "")
        low = txt.lower()
        for t in EXT_TOKENS:
            if t in txt:
                ext.append((rel, t))
        for t in BAD_TOKENS:
            if t in low:
                cred.append((rel, t))
    pngs = [r for r in walk() if r.endswith(".png")]
    print("scan external_links=%d credentials=%d png=%d" % (len(ext), len(cred), len(pngs)))
    for r, t in ext[:8]:
        print("  ext-link: %s -> %s" % (r, t))
    for r, t in cred[:8]:
        print("  credential-word: %s -> %s" % (r, t))
    return 0 if not (ext or cred) else 1


def build():
    files = []
    for rel in walk():
        full = os.path.join(ROOT, rel)
        files.append({"path": rel, "bytes": os.path.getsize(full), "sha256": sha256(full)})
    data = {
        "task_id": 10835,
        "title": "B1 Visual Coding 数据看板·健康指标·专家 · 汀岚健康一周体征看板",
        "root": "pkg",
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "hash_alg": "sha256",
        "excluded": list(EXCLUDE_PREFIX),
        "total_files": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "files": files,
    }
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("WROTE %s  files=%d bytes=%d" % (os.path.basename(MANIFEST), data["total_files"], data["total_bytes"]))
    return data


def verify():
    with open(MANIFEST, encoding="utf-8") as f:
        man = json.load(f)
    listed = {x["path"]: x for x in man["files"]}
    on_disk = set(walk())
    missing = sorted(p for p in listed if p not in on_disk)
    extra = sorted(p for p in on_disk if p not in listed)
    mismatch = []
    for rel, rec in listed.items():
        if rel not in on_disk:
            continue
        full = os.path.join(ROOT, rel)
        if os.path.getsize(full) != rec["bytes"] or sha256(full) != rec["sha256"]:
            mismatch.append(rel)
    print("MANIFEST %s  task=%s files=%d bytes=%d" % (os.path.basename(MANIFEST), man.get("task_id"), man.get("total_files"), man.get("total_bytes")))
    print("missing=%d mismatch=%d extra=%d" % (len(missing), len(mismatch), len(extra)))
    for tag, arr in (("missing", missing), ("mismatch", mismatch), ("extra", extra)):
        for p in arr[:20]:
            print("  %s: %s" % (tag, p))
    bad = 0 if not (missing or mismatch or extra) else 1
    return bad | scan()


if __name__ == "__main__":
    if "--write" in sys.argv:
        build()
    sys.exit(verify())
