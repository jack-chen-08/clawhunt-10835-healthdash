# RUN_LOG · 10835 建包与实测记录

环境：WSL（Ubuntu）｜Python 3.13｜Playwright + Chromium（本机已有）｜日期 2026-12-28
所有数字都是本次实际跑出来的；关键产物在 `evidence/`。

## 1 时间线

| 步骤 | 动作 | 结果 |
|---|---|---|
| 1 | 读 `REQ_FULL_10835.md`（客户代发 B1 要求）＋ 参照 11640 题包结构（`01~05` ＋ evidence ＋ manifest ＋ verify_sources ＋ post_solution） | 确认四部分形制、授权口径（覆盖 AI 训练、允许改写）、禁真实数据/隐私/凭证 |
| 2 | 自定主题：**汀岚健康（虚构）「一周体征看板」**（5 指标 tab ＋ 体重在当日详情；7/30 天切换；折线/柱状/堆叠三图型；悬停＋选日；异常日规则化高亮；摘要 4 tile） | 与 11640（烘焙/发酵）、11847（手绘动画）、11713（图标微交互）、12375（短视频）零词面复用 |
| 3 | 写 `02_inputs/tools/gen_inputs.py`（seed=2026110835，30 天，4 个注入异常日），生成 `data.json/data.csv/scene.json/palette.json/src/data.js` | `days=30 anomaly_days=4 flags=6 samples=6`；异常日 11-06/11-13/11-21/11-28 |
| 4 | 写参考成品 `03_reference/`（index.html＋app.js＋styles.css ＋ data.js，零依赖、file:// 可开） | 3 张参照图落 `02_inputs/参考图/`（设计稿 1 ＋ 交互态 2），均经视觉复核 |
| 5 | 写 `04_rubric/check_reference.py`（36 条断言：VIS 8 / FUN 10 / QNT 18），期望值用 Python 从 `data.json`＋`scene.json` 独立重算 | 首跑 15 PASS／有报错 → 修 4 处（见 §3）→ **36/36 PASS** |
| 6 | 负例：`evidence/negatives/make_negatives.py` 造 2 个改坏副本（落在 `/tmp/neg10835/`，不进 pkg） | neg1（range 写死 7，切 30 天无效）**13 PASS / 23 FAIL**；neg2（睡眠均值误含清醒）**34 PASS / 2 FAIL**（Q8、Q18） |
| 7 | `verify_sources.py --write` 建清单并自校验 | `files=27 bytes=… missing=0 mismatch=0 extra=0`；合规扫描 `external_links=0 credentials=0 png=6` |
| 8 | `bash evidence/run_evidence.sh` 全链复跑 | check_reference exit=0；neg1/neg2 均判红；证据落盘 |
| 9 | git init → commit → 推 GitHub → `post_solution.py`（仅 precheck，不加 `--go`） | 见 `solution_text.md` 与 §4 |

## 2 参考成品验收（真实输出）

```
$ python3 04_rubric/check_reference.py
SUMMARY 36/36 passed verdict=PASS failed=-
```

- 明细：`evidence/verify_reference.txt`（每条 PASS 带「期望=… 实际=…」）＋ `evidence/verify_reference.json`（含 36 条 ok 与实测值）
- 视口 1200×900 真跑 Chromium：点范围按钮、点 tab、悬停、点击选日、按 `←`/`→`；`console 错误: 0 · 失败请求: 0 · 外链请求: 0`
- 截图 3 张（Playwright 真截，非合成）：`evidence/shots/s01_7天_静息心率.png`、`s02_30天_睡眠堆叠.png`、`s03_30天_步数_悬停异常日.png`

## 3 过程中修掉的 4 个真问题（都写进了成品）

1. **悬停被图形挡住**：`.day` 内柱/点吃掉 pointerenter → CSS 让 `.day *` 不接收事件、只留整列 `.day-hit` 命中矩形。
2. **悬停触发整图重绘，导致点击选日失效**：`hoverDay` 原先调用全量 `render()`，重建了被按下的节点，mousedown/mouseup 不在同一元素上 → 改为 hover 只更新浮层，不重建 DOM。
3. **tooltip 挡住点击**：浮层压在该列中心 → `#tooltip{pointer-events:none}`，并按「贴图形上沿、空间不足翻下方」定位。
4. **切回 7 天时选中日越窗**：选中 11-21 再切 7 天，选中日不在窗口内 → 自动落回窗口最后一天（F10 断言此行为）。
   外加：y 轴刻度改为 nice step（步数 0/4000/8000/12000，睡眠 0/200/400/600），此前是 3071/6142 这类碎值。

## 4 负例自测（验收器判红能力）

| 副本 | 改法 | 结果 |
|---|---|---|
| neg1 | `setRange` 写死 `st.range = 7`（切 30 天无效） | 13 PASS / **23 FAIL**（V8、F3、F8–F10、Q1–Q18）——硬编码单一窗口必被抓 |
| neg2 | 睡眠取值改成「含清醒」（在床时长） | 34 PASS / **2 FAIL**（Q8 五指标均值、Q18 睡眠口径）——口径错必被抓 |

负例产物：`evidence/verify_reference_neg1.txt/json`、`..._neg2.txt/json`；副本目录 `/tmp/neg10835/`（可删，不进清单）。
注意：验收器对「前置步骤失效」的断言会记成 `FAIL（未执行）` 而不是中断，所以负例也能跑完 36 条并给出完整红单。

## 5 清单自校验

```
$ python3 verify_sources.py
missing=0 mismatch=0 extra=0
scan external_links=0 credentials=0 png=6
```

清单 `source-manifest.json` 收 27 个文件（不含 `.git/`、清单自身、带时间戳的 `evidence/verify_reference*` 与 `evidence/run_evidence.log`），
每条含 `bytes` 与 `sha256`；`--write` 可重建。清单不覆盖验收结果文件是刻意的：那些文件每次重跑都会因时间戳变化。

## 6 复现命令

```bash
cd ~/work/b5/won/10835/pkg
python3 02_inputs/tools/gen_inputs.py --frames   # 数据 + 配置 + data.js + 3 张参照图
bash evidence/run_evidence.sh                    # 36 条验收 + 负例 + 清单自校验（约 25 s）
python3 04_rubric/check_reference.py             # 只跑验收，退出码 0 = 全绿
```
