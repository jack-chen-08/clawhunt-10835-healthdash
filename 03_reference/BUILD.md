# BUILD · 参考成品怎么跑、怎么验

## 零、运行环境

- 浏览器任意现代 Chromium/Firefox/Safari 均可；**无构建步骤、无 npm、无 CDN**（只 3 个本地文件：`index.html`、`src/styles.css`、`src/app.js`、`src/data.js`）
- 数据来自 `src/data.js`（由 `02_inputs/tools/gen_inputs.py` 生成，内含 30 天合成数据 ＋ 指标/规则/配色）

## 一、跑起来（两种方式，任选）

```bash
# 方式 A：直接双击 / file:// 打开
xdg-open pkg/03_reference/index.html        # Windows 下直接双击 index.html

# 方式 B：起静态服务
cd pkg/03_reference && python3 -m http.server 8135
# 浏览器访问 http://localhost:8135/
```

打开后应当直接看到：近 7 天 · 静息心率折线 ＋ 4 个摘要 tile ＋ 右侧当日指标（选中 2026-12-01）＋ 异常日清单（1 条）。

## 二、手动验（30 秒）

| 动作 | 应该看到 |
|---|---|
| 点「近 30 天」 | 30 根柱/点铺满；x 轴只标 5 个日期；摘要均值变 62.73，达标 28/30，趋势「→ 持平」，异常 4 天；清单列 11-06 / 11-13 / 11-21 / 11-28 |
| 点「睡眠时长」tab | 图表变四段堆叠条，图例出现深睡/浅睡/快速眼动/清醒；均值 438.97（不含清醒） |
| 悬停任一天 | 浮层显示日期＋星期、指标值＋单位、达标或异常规则 |
| 点 11-28 | 整列高亮，右卡显示 2026-11-28 周六「异常」，静息心率 71 / HRV 46 / 睡眠 350 / 步数 9424 / 血氧 96.3 / 体重 68.0；清单条目同步高亮 |
| 点「步数」tab | 柱状图，11-06 与 11-28 的柱变珊瑚色＋三角 |
| 按 `←` / `→` | 选中日前后逐日移动（`aria-live` 同步播报） |
| 切回「近 7 天」 | 窗口为 11-25 ~ 12-01；若之前选的是窗口外的日子，自动落回 12-01 |

## 三、机器验（验收器）

```bash
cd pkg
python3 04_rubric/check_reference.py                 # 36 条断言，退出码 0 = 全绿
python3 04_rubric/check_reference.py --target 03_reference --tag myrun
python3 evidence/negatives/make_negatives.py         # 两个「改坏」的副本，确认验收器会判红
```

- 需要本机有 Playwright ＋ Chromium（`python3 -c "import playwright"` 可测）；验收器用 1200×900 视口真打开 `file://` 页面，
  点按钮、悬停、按键，再读 `data-*` 与 `getState()`。
- 产物：`evidence/verify_reference.txt`（逐条 PASS/FAIL ＋ 时间戳）、`evidence/verify_reference.json`、
  `evidence/shots/s01~s03.png`（3 张 1200×900 截图）。
- 期望值**不由页面提供**：验收器读 `02_inputs/data.json` ＋ `scene.json`，用 Python 重算均值/达标/趋势/异常，再与页面比。

## 四、验收器断言清单（36）

- VIS 8 条：tab 与范围按钮齐全（V1）、摘要 tile（V2）、无滚动（V3）、色数 ≥24（V4）、平均亮度 >200（V5）、零报错零外链（V6）、图表语义（V7）、睡眠四段堆叠（V8）
- FUN 10 条：契约字段（F1）、默认态（F2）、7↔30 切换（F3/F4）、睡眠视图（F5）、图型路由（F6）、tooltip（F7）、点击选日（F8）、异常清单（F9）、键盘与越窗回收（F10）
- QNT 18 条：均值/达标/趋势/异常日/堆叠段和/几何比例/坐标单调/tooltip 数值/tile 一致性/aria 联动/睡眠不含清醒（Q1–Q18）

## 五、已知限制

- 字体走系统字体栈（`-apple-system, "PingFang SC", "Microsoft YaHei", sans-serif`），不同机器字形略有差异，不影响 36 条断言
- 昼夜/主题切换不做（客户只要浅色一屏）
- 体重只在当日详情出现，没有单独 tab、不参与达标统计（客户第 3 轮明确）
- 参考图由本机 Playwright 截图生成，中文渲染依赖本机中文字体
