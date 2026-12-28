#!/usr/bin/env bash
# 10835 一键复现证据链：重生成输入 → 跑参考成品验收（36 条）→ 跑负例 → 清单自校验
# 用法：bash evidence/run_evidence.sh        （产物写到 evidence/，日志落 evidence/run_evidence.log）
set -uo pipefail
cd "$(dirname "$0")/.."

LOG="evidence/run_evidence.log"
{
  echo "===== run_evidence $(date -Is) ====="
  echo "== [1/4] 重生成输入素材（确定性，seed=2026110835）"
  python3 02_inputs/tools/gen_inputs.py | tail -8

  echo "== [2/4] 参考成品验收（36 条断言，真跑 Chromium）"
  python3 04_rubric/check_reference.py | tail -4
  echo "check_reference exit=$?"

  echo "== [3/4] 负例自测（2 个改坏副本，应判红）"
  python3 evidence/negatives/make_negatives.py | tail -6

  echo "== [4/4] 来源清单自校验（字节 + sha256）"
  python3 verify_sources.py
  echo "verify_sources exit=$?"

  echo "===== 关键产物 ====="
  echo "-- evidence/verify_reference.txt 头部"
  head -3 evidence/verify_reference.txt
  echo "-- evidence/verify_reference.txt 尾部"
  tail -2 evidence/verify_reference.txt
  echo "-- 截图"
  ls -l evidence/shots/*.png | awk '{print $5, $9}'
  echo "-- 负例结果"
  ls evidence/verify_reference_neg*.txt 2>/dev/null | while read -r f; do echo "$f -> $(tail -1 "$f")"; done
  echo "===== end $(date -Is) ====="
} 2>&1 | tee "$LOG"
