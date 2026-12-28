# 10835 · B1 Visual Coding「健康指标 · 数据看板 · 专家」

> 题包名：**[客户代发] B1 Visual Coding 数据看板·健康指标·专家·#02069**
> 场景（虚构）：汀岚健康「一周体征看板」—— 一屏看完 7 天 / 30 天的可穿戴体征，能切指标、看异常、点某天。
> 一句话题型：**给一份 30 天合成体征数据 ＋ 一份看板规格，做出能跑、能点、数字对得上的单页可视化**（视觉 25 ＋ 功能 35 ＋ 定量 40 ＝ 100）。

## 一、四部分在哪

| 部分 | 目录 | 内容 |
|---|---|---|
| ① 原始需求 | `01_requirement/原始需求.md` | 客户三次来函（一屏看完一周 → 切 30 天＋异常标注 → 睡眠分期堆叠条＋点日看列），含契约（`window.Dashboard` 五个方法）、异常规则、口径陷阱、交付要求、授权与数据红线 |
| ② 输入素材 | `02_inputs/` | `data.json`（30 天 × 12 字段，含 flags）、`data.csv`、`scene.json`（指标/目标/异常规则/趋势参数/样本对照表）、`palette.json`、`设计稿_看板规格.md`、`参考图/`（3 张 PNG：构图设计稿 1 ＋ 交互态 2）、`tools/gen_inputs.py`、`REPRO.md` |
| ③ 参考成品 | `03_reference/` | `index.html` ＋ `src/app.js` ＋ `src/styles.css` ＋ `src/data.js`；零依赖、零外链，`file://` 双击即开；`BUILD.md` 写了 30 秒手动验收表和机器验收命令 |
| ④ 验收 rubric | `04_rubric/` | `rubric.md`（三类 36 条，每条是/否，带容差与反作弊）＋ `check_reference.py`（真跑 Chromium 的 36 条断言，退出码 0 = 全绿） |

配套：`05_license/`（MIT ＋ 来源说明）、`evidence/`（验收 txt/json、3 张截图、负例结果、`run_evidence.sh`）、`source-manifest.json` ＋ `verify_sources.py`、`RUN_LOG.md`。

## 二、怎么跑、怎么验

```bash
cd pkg
python3 02_inputs/tools/gen_inputs.py --frames   # 重生成数据/配置/data.js/3 张参考图（确定性）
# 看成品：直接打开 03_reference/index.html，或 cd 03_reference && python3 -m http.server 8135
python3 04_rubric/check_reference.py             # 36 条断言，退出码 0
bash evidence/run_evidence.sh                     # 一键：重生成 → 验收 → 负例 → 清单自校验
python3 verify_sources.py                         # missing=0 mismatch=0 extra=0
```

## 三、实测结果（本次真跑）

- 参考成品：**36/36 passed，verdict=PASS**（VIS 8 / FUN 10 / QNT 18），`console 错误 0 · 失败请求 0 · 外链请求 0`；明细见 `evidence/verify_reference.txt`
- 负例：`neg1`（7/30 切换写死）**13 PASS / 23 FAIL**；`neg2`（睡眠均值误含清醒）**34 PASS / 2 FAIL**（Q8、Q18）
- 清单自校验：`missing=0 mismatch=0 extra=0`，合规扫描 `external_links=0 credentials=0 png=6`
- 截图：`evidence/shots/` 3 张 1200×900（Playwright 真截），另有 3 张参照图在 `02_inputs/参考图/`

## 四、39 个可判定点里，最容易被糊弄过去的三个

1. **7 天与 30 天两个窗口都要对**：均值、达标天数、趋势、异常日、图元个数逐一点名；硬编码单一窗口的数字必红（见负例 neg1）。
2. **睡眠口径**：均值与达标用「深睡+浅睡+快速眼动」，堆叠条四段之和是「在床时长」——两个数差 27 min 左右，混用必红（neg2）。
3. **图形与数值同源**：柱高/堆叠段高/折线 y 坐标要与 `data-value` 成比例（验收器按比例常量容差 0.5% 校验），所以「画个假图 + 写个真数字」过不了。

## 五、来源与授权

- 全部原创自制：无第三方库、无 CDN、无外部图片/字体、无真实个人数据（合成数据，seed=2026110835）
- 许可 MIT；**授权覆盖 AI 训练/评测，允许改写与二次分发**；「汀岚健康」为虚构主体 —— 详见 `05_license/来源说明.md`
- 不含真实生产数据、个人隐私、有效凭证；`verify_sources.py` 每次自校验都会扫外链与凭证字样

## 六、已知限制

- 无主题切换、无导出 CSV 按钮（客户未要，写在 §已知限制，未计分）
- 参考成品未做响应式（客户要 1200×900 一屏），窄窗口会横向滚动；验收器按 1200×900 判定
- 中文字形随系统字体栈变化，可能影响截图像素但不影响 36 条断言
- 验收器依赖本机 Playwright + Chromium；没有浏览器环境时只能读 `evidence/` 里已落盘的 txt/json/截图
