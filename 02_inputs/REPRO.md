# REPRO · 输入素材如何一键重生成

## 一键

```bash
cd pkg
python3 02_inputs/tools/gen_inputs.py --frames      # 数据 + 配置 + data.js + 3 张参考图
python3 02_inputs/tools/gen_inputs.py              # 只重生成数据与配置（不截图）
```

无参数依赖、不联网、不装包（`--frames` 需要本机已有 Playwright + Chromium，用于打开参考成品截参照图）。

## 产出的东西

| 文件 | 内容 | 谁在用 |
|---|---|---|
| `02_inputs/data.json` | 30 天 × 11 字段的日记录（`rhr/hrv/sleep/deep/light/rem/awake/inBed/steps/spo2/weight`）＋ `flags` | 参考成品数据真源、验收器模型 |
| `02_inputs/data.csv` | 同上的扁平表（人工/Excel 查看用） | 人读 |
| `02_inputs/scene.json` | 指标定义（单位/目标/方向/小数位/图型）、范围、异常规则、趋势口径、睡眠分期、画布尺寸、`samples` 对照值 | 参考成品渲染、验收器 |
| `02_inputs/palette.json` | 15 个语义色 ＋ 睡眠四期色 | 参考成品 CSS 变量 |
| `03_reference/src/data.js` | 上面三者的打包（`window.__PACK = {...}`），供 `file://` 直接加载 | 参考成品 |
| `02_inputs/参考图/*.png` | 3 张参照图：设计稿构图 1 张 ＋ 交互态 2 张 | 交付参照、rubric 视觉对照 |

## 确定性保证

- 唯一随机源 `random.Random(2026110835)`，调用顺序就是日序 0→29，**改代码里任何一次 `rnd` 调用都会改变整批数据**。
- 真值断言在脚本里自检：非注入日的 rhr∈[59,64]、hrv∈[44,56]、sleep∈[420,470]、spo2≥96，
  因此异常只可能来自 4 个注入日（见下）；脚本末尾打印异常日与计数，重跑应完全一致。
- 复跑幂等校验：`python3 02_inputs/tools/gen_inputs.py && git diff --stat 02_inputs src` 应无差异（除 `--frames` 生成的 PNG）。

## 注入的 4 个异常日（不是随机撞出来的）

| 日期 | 注入 | 命中规则 |
|---|---|---|
| 2026-11-06 | rhr 76、hrv 31 | `rhr_high` ＋ `hrv_low` |
| 2026-11-13 | sleep 342 | `sleep_low` |
| 2026-11-21 | spo2 94.2 | `spo2_low` |
| 2026-11-28 | rhr 71、sleep 350 | `rhr_high` ＋ `sleep_low` |

7 天窗口（11-25 ~ 12-01）内只剩 11-28 一天异常 —— 这条「按窗口裁剪」的行为是验收项 Q7。

## 改数据的正确姿势

想换一批数（换 seed / 换注入日 / 加减指标），只改 `gen_inputs.py` 里 `SEED`、`INJECT` 与 `METRICS` 三处，然后：

```bash
python3 02_inputs/tools/gen_inputs.py --frames
python3 04_rubric/check_reference.py          # 验收器用同一份 data.json 重算期望，天然跟着走
```

验收器（`04_rubric/check_reference.py`）与参考成品都不写死任何日值，只写死"口径"（规则、目标、趋势公式），
所以换数据后应当仍然 36/36 —— 如果哪条红了，说明实现里有硬编码，正好当反作弊探针用。
