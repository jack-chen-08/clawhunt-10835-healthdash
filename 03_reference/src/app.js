/* 10835 · 汀岚健康「一周体征看板」
 * 真源：window.__PACK（= 02_inputs/data.json + scene.json + palette.json，由 gen_inputs.py 生成）
 * 对外契约：window.Dashboard —— setRange/setMetric/selectDay/hoverDay/getState
 * 数据全部为合成数据，非真实个人。
 */
(function () {
  "use strict";
  var PACK = window.__PACK;
  if (!PACK) { throw new Error("缺 src/data.js（请先跑 02_inputs/tools/gen_inputs.py）"); }
  var SC = PACK.scene, DATA = PACK.data, PAL = PACK.palette;
  var DAYS = DATA.days.slice();
  var METRICS = SC.metrics, STAGES = SC.sleepStages, TREND = SC.trend, RULES = SC.anomaly.rules;
  var NS = "http://www.w3.org/2000/svg";

  Object.keys(PAL).forEach(function (k) {
    document.documentElement.style.setProperty("--c-" + k, PAL[k]);
  });

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function clear(node) { while (node.firstChild) { node.removeChild(node.firstChild); } }
  function svg(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) { parent.appendChild(n); }
    return n;
  }
  function round2(x) { return Math.round(x * 100) / 100; }
  function fmt(v, dec) { return Number(v).toFixed(dec); }
  function niceStep(raw) {
    if (!(raw > 0)) { return 1; }
    var exp = Math.floor(Math.log10(raw)), f = raw / Math.pow(10, exp), nf;
    nf = f <= 1 ? 1 : (f <= 2 ? 2 : (f <= 2.5 ? 2.5 : (f <= 5 ? 5 : 10)));
    return nf * Math.pow(10, exp);
  }
  function niceDomain(lo0, hi0, ticks) {
    var step = niceStep((hi0 - lo0) / (ticks - 1));
    var lo = Math.floor(lo0 / step) * step;
    if (lo + (ticks - 1) * step < hi0) {
      step = niceStep((hi0 - lo) / (ticks - 1));
      lo = Math.floor(lo0 / step) * step;
    }
    return { lo: lo, hi: lo + (ticks - 1) * step, step: step };
  }
  function mean(a) { var s = 0; for (var i = 0; i < a.length; i++) { s += a[i]; } return a.length ? s / a.length : 0; }
  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  function shortDate(iso) { return iso.slice(5); }

  // ---------------- 几何常量（viewBox 816×440）
  var VB = { w: 816, h: 560, x0: 46, x1: 800, y0: 20, y1: 500 };

  var st = { range: SC.defaults.range, metric: SC.defaults.metric, activeDate: null, hoverDate: null };

  // ---------------- 指标 / 统计
  function metricDef(key) {
    for (var i = 0; i < METRICS.length; i++) { if (METRICS[i].key === key) { return METRICS[i]; } }
    return METRICS[0];
  }
  function valueOf(d, key) { return key === "sleep" ? d.sleep : d[key]; }
  function windowDays() { return DAYS.slice(-st.range); }
  function within(iso) { return windowDays().some(function (d) { return d.date === iso; }); }
  function ruleLabel(key) {
    for (var i = 0; i < RULES.length; i++) { if (RULES[i].key === key) { return RULES[i].label; } }
    return key;
  }
  function trendOf(vals) {
    var n = vals.length, k = Math.max(TREND.thirdMin, Math.floor(n / 3));
    var a = mean(vals.slice(0, k)), b = mean(vals.slice(n - k)), base = mean(vals);
    var delta = b - a;
    var dir = Math.abs(delta) <= TREND.flatRatio * Math.max(Math.abs(base), 1e-9) ? "flat" : (delta > 0 ? "up" : "down");
    return { dir: dir, delta: delta, k: k, a: a, b: b };
  }
  function stats() {
    var days = windowDays(), m = metricDef(st.metric);
    var vals = days.map(function (d) { return Number(valueOf(d, m.key)); });
    var goalDays = vals.filter(function (v) { return m.goalDir === "max" ? v <= m.goal : v >= m.goal; }).length;
    var tr = trendOf(vals);
    var anoms = days.filter(function (d) { return d.flags && d.flags.length > 0; });
    return { days: days, m: m, vals: vals, avg: mean(vals), goalDays: goalDays, trend: tr, anoms: anoms };
  }

  // ---------------- 摘要区
  var el = {
    app: $("#app"), chart: $("#chart"), gGrid: $("#g-grid"), gBand: $("#g-band"), gY: $("#g-y"),
    gSeries: $("#g-series"), gGoal: $("#g-goal"), gX: $("#g-x"), gHit: $("#g-hit"),
    title: $("#chart-title"), note: $("#chart-note"), legend: $("#legend"),
    tip: $("#tooltip"), tipDate: $("#tooltip-date"), tipVal: $("#tooltip-value"), tipExtra: $("#tooltip-extra"),
    avgTile: $('[data-testid="sum-avg"]'), goalTile: $('[data-testid="sum-goal"]'),
    trendTile: $('[data-testid="sum-trend"]'), anomTile: $('[data-testid="sum-anomaly"]'),
    live: $("#aria-live"), rows: $("#day-rows"), stageStrip: $("#stage-strip"),
    dayDate: $("#day-date"), dayBadge: $("#day-badge"), anomList: $("#anomaly-list"), anomCount: $("#anom-count"),
    tabs: $$(".metric-tab"), rangeBtns: $$(".range-btn")
  };

  function goalText(m) { return (m.goalDir === "max" ? "目标 ≤" : "目标 ≥") + fmt(m.goal, m.decimals) + " " + m.unit; }

  function renderSummary(S) {
    var m = S.m;
    el.avgTile.setAttribute("data-value", fmt(S.avg, 2));
    el.avgTile.setAttribute("data-metric", m.key);
    $("#sum-avg-num").textContent = fmt(S.avg, 1);
    $("#sum-avg-unit").textContent = m.unit;
    $("#sum-avg-sub").textContent = "近 " + st.range + " 天 · " + goalText(m);

    el.goalTile.setAttribute("data-value", String(S.goalDays));
    el.goalTile.setAttribute("data-total", String(S.days.length));
    $("#sum-goal-num").textContent = String(S.goalDays);
    $("#sum-goal-total").textContent = " / " + S.days.length + " 天";
    $("#sum-goal-sub").textContent = "达标率 " + Math.round(S.goalDays / S.days.length * 100) + "%";

    el.trendTile.setAttribute("data-value", S.trend.dir);
    el.trendTile.classList.remove("trend-up", "trend-down", "trend-flat");
    el.trendTile.classList.add("trend-" + S.trend.dir);
    $("#sum-trend-arrow").textContent = S.trend.dir === "up" ? "↑" : (S.trend.dir === "down" ? "↓" : "→");
    $("#sum-trend-text").textContent = S.trend.dir === "up" ? "上升" : (S.trend.dir === "down" ? "下降" : "持平");
    $("#sum-trend-sub").textContent = S.trend.dir === "flat"
      ? "前 " + S.trend.k + " 天 / 后 " + S.trend.k + " 天差 " + fmt(Math.abs(S.trend.delta), 1) + "% 以内 · 视为持平"
      : "后 " + S.trend.k + " 天较前 " + S.trend.k + " 天 " + (S.trend.delta > 0 ? "+" : "−") + fmt(Math.abs(S.trend.delta), 1) + " " + m.unit;

    el.anomTile.setAttribute("data-value", String(S.anoms.length));
    $("#sum-anom-num").textContent = String(S.anoms.length);
    $("#sum-anom-sub").textContent = S.anoms.length ? S.anoms.map(function (d) { return shortDate(d.date); }).join("、") : "窗口内无异常";
  }

  // ---------------- 切换控件状态
  function renderControls(S) {
    el.tabs.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-metric") === st.metric ? "true" : "false"); });
    el.rangeBtns.forEach(function (b) { b.setAttribute("aria-pressed", Number(b.getAttribute("data-range")) === st.range ? "true" : "false"); });
    el.app.setAttribute("data-range", String(st.range));
    el.app.setAttribute("data-metric", st.metric);
    el.chart.setAttribute("data-chart-type", S.m.chart);
    el.chart.setAttribute("data-range", String(st.range));
    el.chart.setAttribute("data-metric", S.m.key);
    el.title.textContent = S.m.name + " · 近 " + st.range + " 天";
    var typeWord = S.m.chart === "line" ? "折线图" : (S.m.chart === "bar" ? "柱状图" : "睡眠分期堆叠条");
    el.chart.setAttribute("aria-label", S.m.name + " · 近 " + st.range + " 天" + typeWord);
    el.note.textContent = S.m.chart === "stacked"
      ? "睡眠时长 = 深睡 + 浅睡 + 快速眼动（不含清醒）· 堆叠条四段之和 = 在床时长 · " + goalText(S.m)
      : "每日 1 次测量值 · " + goalText(S.m) + " · 异常日用红色标记";
  }

  function renderLegend(S) {
    clear(el.legend);
    function item(label, color, extraClass, stage, glyph) {
      var d = document.createElement("span");
      d.className = "legend-item";
      var sw = document.createElement("i");
      if (glyph) {
        sw.style.display = "inline-block"; sw.style.color = color; sw.style.fontSize = "9px"; sw.style.lineHeight = "10px";
        sw.textContent = glyph;
      } else {
        sw.className = "legend-swatch" + (extraClass ? " " + extraClass : "");
        if (color) { sw.style.background = color; }
      }
      if (stage) { d.setAttribute("data-stage", stage); }
      d.appendChild(sw);
      d.appendChild(document.createTextNode(label));
      el.legend.appendChild(d);
    }
    if (S.m.chart === "stacked") {
      STAGES.forEach(function (sg) { item(sg.name, sg.color, "", sg.key); });
    } else if (S.m.chart === "bar") {
      item("每日步数", "var(--c-teal)");
    } else {
      item("每日值", "var(--c-teal)");
    }
    item("目标线 " + fmt(S.m.goal, S.m.decimals), null, "dashed");
    if (S.anoms.length) { item("异常日", "var(--c-coral)", "", "", "▲"); }
  }

  // ---------------- 图表
  function renderChart(S) {
    var m = S.m, days = S.days, n = days.length, ch = m.chart;
    var plotW = VB.x1 - VB.x0, plotH = VB.y1 - VB.y0;
    var colW = plotW / n;
    var bw = Math.min(colW * (n > 10 ? 0.66 : 0.52), 44);
    function cx(i) { return VB.x0 + colW * (i + 0.5); }

    var lo, hi;
    if (ch === "stacked") {
      lo = 0; hi = Math.max.apply(null, days.map(function (d) { return d.inBed; }).concat([m.goal])) * 1.10;
    } else if (ch === "bar") {
      lo = 0; hi = Math.max.apply(null, S.vals.concat([m.goal])) * 1.10;
    } else {
      var mn = Math.min.apply(null, S.vals.concat([m.goal])), mx = Math.max.apply(null, S.vals.concat([m.goal]));
      var pad = Math.max((mx - mn) * 0.22, 0.5);
      lo = mn - pad; hi = mx + pad;
    }
    var dom = niceDomain(lo, hi, 4);
    lo = dom.lo; hi = dom.hi;
    function sy(v) { return VB.y1 - (v - lo) / (hi - lo) * plotH; }
    function hOf(v) { return (v - lo) / (hi - lo) * plotH; }

    clear(el.gGrid); clear(el.gY); clear(el.gSeries); clear(el.gGoal); clear(el.gX); clear(el.gHit); clear(el.gBand);

    // 网格 + Y 刻度
    for (var t = 0; t <= 3; t++) {
      var yv = lo + (hi - lo) * t / 3, y = sy(yv);
      svg("line", { class: "grid-line", x1: VB.x0, x2: VB.x1, y1: y.toFixed(2), y2: y.toFixed(2), "data-testid": "grid-line" }, el.gGrid);
      var lb = svg("text", { class: "y-label", x: VB.x0 - 8, y: (y + 4).toFixed(2), "text-anchor": "end" }, el.gY);
      lb.textContent = fmt(yv, m.decimals);
    }
    svg("line", { class: "axis-line", x1: VB.x0, x2: VB.x1, y1: VB.y1, y2: VB.y1 }, el.gGrid);
    svg("line", { class: "axis-line", x1: VB.x0, x2: VB.x0, y1: VB.y0, y2: VB.y1 }, el.gGrid);

    // 选中列的高亮带
    if (st.activeDate) {
      var ai = days.findIndex(function (d) { return d.date === st.activeDate; });
      if (ai >= 0) {
        svg("rect", { class: "sel-band", x: (VB.x0 + colW * ai).toFixed(2), y: VB.y0, width: colW.toFixed(2),
          height: plotH, "data-testid": "selected-band" }, el.gBand);
      }
    }

    // 目标线
    var gy = sy(m.goal);
    svg("line", { class: "goal-line", x1: VB.x0, x2: VB.x1, y1: gy.toFixed(2), y2: gy.toFixed(2),
      "data-testid": "goal-line", "data-goal": fmt(m.goal, m.decimals) }, el.gGoal);
    var gt = svg("text", { class: "goal-text", x: VB.x1, y: (gy - 6).toFixed(2), "text-anchor": "end" }, el.gGoal);
    gt.textContent = "目标 " + fmt(m.goal, m.decimals);

    // 折线
    if (ch === "line") {
      var pts = S.vals.map(function (v, i) { return cx(i).toFixed(2) + "," + sy(v).toFixed(2); }).join(" ");
      svg("polyline", { class: "line-path", points: pts, "data-testid": "line-path" }, el.gSeries);
    }

    // 逐日元素
    var dayEls = [];
    days.forEach(function (d, i) {
      var g = svg("g", {
        class: "day", "data-testid": "day", "data-date": d.date, "data-index": String(i),
        "data-value": String(valueOf(d, m.key)), "data-anomaly": d.flags.length ? "1" : "0",
        "data-selected": st.activeDate === d.date ? "1" : "0"
      });
      g.appendChild(svg("rect", {
        class: "day-hit", x: (VB.x0 + colW * i).toFixed(2), y: VB.y0, width: colW.toFixed(2),
        height: plotH, "data-testid": "day-hit", "data-date": d.date
      }));
      var v = Number(valueOf(d, m.key)), isAnom = d.flags.length > 0;

      if (ch === "line") {
        var cy = sy(v);
        g.setAttribute("data-cy", cy.toFixed(2));
        g.setAttribute("data-h", Math.abs(VB.y1 - cy).toFixed(2));
        svg("circle", { class: "pt" + (isAnom ? " is-anom" : ""), cx: cx(i).toFixed(2), cy: cy.toFixed(2),
          r: isAnom ? "5.6" : "4.4", "data-testid": "pt" }, g);
        if (isAnom) {
          svg("path", { class: "anom-mark", d: "M " + (cx(i) - 5).toFixed(2) + " " + (cy - 11).toFixed(2) +
            " L " + (cx(i) + 5).toFixed(2) + " " + (cy - 11).toFixed(2) + " L " + cx(i).toFixed(2) + " " + (cy - 19).toFixed(2) + " Z",
            "data-testid": "anom-mark", "data-date": d.date }, g);
        }
      } else if (ch === "bar") {
        var h = hOf(v), y = VB.y1 - h;
        g.setAttribute("data-h", h.toFixed(2));
        g.setAttribute("data-y", y.toFixed(2));
        svg("rect", { class: "bar" + (isAnom ? " is-anom" : ""), x: (cx(i) - bw / 2).toFixed(2), y: y.toFixed(2),
          width: bw.toFixed(2), height: h.toFixed(2), rx: n > 10 ? "2" : "4",
          "data-testid": "bar", "data-value": String(v), "data-h": h.toFixed(2) }, g);
        if (isAnom) {
          svg("path", { class: "anom-mark", d: "M " + (cx(i) - 5).toFixed(2) + " " + (y - 4).toFixed(2) +
            " L " + (cx(i) + 5).toFixed(2) + " " + (y - 4).toFixed(2) + " L " + cx(i).toFixed(2) + " " + (y - 12).toFixed(2) + " Z",
            "data-testid": "anom-mark", "data-date": d.date }, g);
        }
      } else {
        var acc = 0, total = d.inBed;
        STAGES.forEach(function (sg) {
          var sh = hOf(d[sg.key]), y2 = VB.y1 - acc - sh;
          svg("rect", { class: "stack-seg", x: (cx(i) - bw / 2).toFixed(2), y: y2.toFixed(2),
            width: bw.toFixed(2), height: sh.toFixed(2), fill: sg.color, "data-stage": sg.key,
            "data-min": String(d[sg.key]), "data-h": sh.toFixed(2), "data-testid": "stack-seg" }, g);
          acc += sh;
        });
        g.setAttribute("data-h", acc.toFixed(2));
        g.setAttribute("data-min", String(total));
        if (isAnom) {
          var topY = VB.y1 - acc;
          svg("path", { class: "anom-mark", d: "M " + (cx(i) - 5).toFixed(2) + " " + (topY - 4).toFixed(2) +
            " L " + (cx(i) + 5).toFixed(2) + " " + (topY - 4).toFixed(2) + " L " + cx(i).toFixed(2) + " " + (topY - 12).toFixed(2) + " Z",
            "data-testid": "anom-mark", "data-date": d.date }, g);
        }
      }

      el.gHit.appendChild(g);
      dayEls.push(g);

      var hit = g.querySelector(".day-hit");
      hit.addEventListener("pointerenter", function () { hoverDay(d.date); });
      hit.addEventListener("click", function () { selectDay(d.date); });
    });

    // X 轴标签
    var step = n > 10 ? 5 : 1;
    days.forEach(function (d, i) {
      if (i % step !== 0 && i !== n - 1) { return; }
      var tx = svg("text", { class: "x-label" + (d.flags.length ? " is-anom" : ""), x: cx(i).toFixed(2),
        y: VB.y1 + 18, "text-anchor": "middle" }, el.gX);
      tx.textContent = shortDate(d.date);
    });
  }

  // ---------------- 右侧：当日详情
  function renderDetail() {
    var d = DAYS.find(function (x) { return x.date === st.activeDate; }) || DAYS[DAYS.length - 1];
    st.activeDate = d.date;
    el.dayDate.textContent = d.date + " " + d.weekday;
    el.dayBadge.textContent = d.flags.length ? "异常 · " + d.flags.length + " 项" : "正常";
    el.dayBadge.className = "pill" + (d.flags.length ? " is-anom" : "");
    el.dayBadge.setAttribute("data-anomaly", d.flags.length ? "1" : "0");

    clear(el.rows);
    SC.detailFields.forEach(function (f) {
      var def = f === "weight" ? SC.detailExtra.weight : metricDef(f);
      var v = d[f];
      var li = document.createElement("li");
      li.setAttribute("data-field", f);
      li.setAttribute("data-value", String(v));
      var k = document.createElement("span"); k.className = "f-k"; k.textContent = def.name;
      var val = document.createElement("span"); val.className = "f-v";
      val.textContent = fmt(v, def.decimals);
      var u = document.createElement("em"); u.textContent = def.unit;
      val.appendChild(u);
      li.appendChild(k); li.appendChild(val);
      el.rows.appendChild(li);
    });

    // 睡眠分期条（在床时长 = 四段之和）
    clear(el.stageStrip);
    STAGES.forEach(function (sg) {
      var i = document.createElement("i");
      i.style.width = (d[sg.key] / d.inBed * 100).toFixed(2) + "%";
      i.style.background = sg.color;
      i.setAttribute("data-stage", sg.key);
      i.setAttribute("data-min", String(d[sg.key]));
      el.stageStrip.appendChild(i);
    });
    var legend = document.getElementById("stage-legend");
    if (!legend) {
      legend = document.createElement("div");
      legend.className = "stage-legend"; legend.id = "stage-legend";
      el.stageStrip.parentNode.insertBefore(legend, el.stageStrip.nextSibling);
    }
    clear(legend);
    STAGES.forEach(function (sg) {
      var s = document.createElement("span");
      var b = document.createElement("b"); b.style.background = sg.color;
      s.appendChild(b);
      s.appendChild(document.createTextNode(sg.name + " " + d[sg.key] + " min"));
      s.setAttribute("data-stage", sg.key);
      legend.appendChild(s);
    });
  }

  // ---------------- 右侧：异常日清单
  function renderAnoms(S) {
    clear(el.anomList);
    el.anomCount.textContent = String(S.anoms.length);
    $("#rule-note").textContent = "规则：" + RULES.map(function (r) { return r.label; }).join(" · ");
    if (!S.anoms.length) {
      var li0 = document.createElement("li");
      li0.className = "empty"; li0.textContent = "窗口内无异常日";
      el.anomList.appendChild(li0);
      return;
    }
    S.anoms.forEach(function (d) {
      var li = document.createElement("li");
      li.setAttribute("data-date", d.date);
      li.setAttribute("data-rules", d.flags.join("|"));
      li.setAttribute("data-testid", "anom-item");
      if (d.date === st.activeDate) { li.className = "is-active"; }
      var dd = document.createElement("span"); dd.className = "a-d";
      dd.textContent = shortDate(d.date) + " " + d.weekday;
      var tt = document.createElement("span"); tt.className = "a-t";
      tt.textContent = d.flags.map(ruleLabel).join("、");
      li.appendChild(dd); li.appendChild(tt);
      li.addEventListener("click", function () { selectDay(d.date); });
      el.anomList.appendChild(li);
    });
  }

  // ---------------- tooltip
  function renderTooltip(S) {
    if (!st.hoverDate) { el.tip.hidden = true; return; }
    var d = DAYS.find(function (x) { return x.date === st.hoverDate; });
    if (!d) { el.tip.hidden = true; return; }
    var m = S.m;
    el.tipDate.textContent = d.date + " " + d.weekday;
    el.tipVal.textContent = fmt(valueOf(d, m.key), m.decimals) + " " + m.unit;
    if (d.flags.length) {
      el.tipExtra.textContent = "异常：" + d.flags.map(ruleLabel).join("、");
    } else {
      var ok = m.goalDir === "max" ? valueOf(d, m.key) <= m.goal : valueOf(d, m.key) >= m.goal;
      el.tipExtra.textContent = ok ? "达标" : "未达标";
    }
    el.tip.setAttribute("data-date", d.date);
    el.tip.setAttribute("data-value", String(valueOf(d, m.key)));
    el.tip.hidden = false;
    // 定位：贴近该日图形的上沿，空间不够则翻到下方，避免遮挡柱顶
    var g = $('.day[data-date="' + d.date + '"]');
    var wrap = $(".chart-wrap");
    if (g && wrap) {
      var shapes = $$(".pt, .bar, .stack-seg", g);
      var best = null, bestY = Infinity;
      shapes.forEach(function (s) {
        var yv = parseFloat(s.getAttribute("y") !== null && s.getAttribute("y") !== "" ? s.getAttribute("y") : s.getAttribute("cy"));
        if (!isNaN(yv) && yv < bestY) { bestY = yv; best = s; }
      });
      var anchor = best || g.querySelector(".day-hit");
      var r = anchor.getBoundingClientRect(), w = wrap.getBoundingClientRect();
      var x = r.left + r.width / 2 - w.left;
      var th = el.tip.offsetHeight, tw = el.tip.offsetWidth;
      x = Math.max(tw / 2 + 6, Math.min(w.width - tw / 2 - 6, x));
      var cy = (r.top - w.top) + Math.min(r.height / 2, 16);
      var top = cy - th - 12;
      if (top < 2) { el.tip.style.transform = "translate(-50%, 0)"; top = cy + 16; }
      else { el.tip.style.transform = "translate(-50%, -100%)"; }
      el.tip.style.left = x.toFixed(1) + "px";
      el.tip.style.top = top.toFixed(1) + "px";
    }
  }

  // ---------------- 主渲染
  function render() {
    var S = stats();
    var days = S.days;
    if (!st.activeDate || !within(st.activeDate)) { st.activeDate = days[days.length - 1].date; }
    if (st.hoverDate && !within(st.hoverDate)) { st.hoverDate = null; }
    renderSummary(S);
    renderControls(S);
    renderLegend(S);
    renderChart(S);
    renderDetail();
    renderAnoms(S);
    renderTooltip(S);
    return S;
  }

  // ---------------- 交互入口
  function setRange(n) {
    n = Number(n);
    if (n !== 7 && n !== 30) { return false; }
    st.range = n;
    render();
    return true;
  }
  function setMetric(key) {
    if (!METRICS.some(function (m) { return m.key === key; })) { return false; }
    st.metric = key;
    render();
    return true;
  }
  function selectDay(date) {
    if (!date) { return false; }
    if (!within(date)) { return false; }
    st.activeDate = date;
    render();
    var d = DAYS.find(function (x) { return x.date === date; });
    var m = metricDef(st.metric);
    el.live.textContent = "已选择 " + date + " " + d.weekday + "，" + m.name + " " +
      fmt(valueOf(d, m.key), m.decimals) + " " + m.unit + (d.flags.length ? "，异常" : "");
    return true;
  }
  // 悬停只更新 tooltip：不重建图形节点（否则正在被点击的 <rect> 会被换掉，click 丢失）
  function hoverDay(date) {
    st.hoverDate = date || null;
    if (st.hoverDate && !within(st.hoverDate)) { st.hoverDate = null; }
    renderTooltip(stats());
    return true;
  }
  function getState() {
    var S = stats(), m = S.m;
    var ad = DAYS.find(function (x) { return x.date === st.activeDate; }) || DAYS[DAYS.length - 1];
    return {
      range: st.range, metric: m.key, metricName: m.name, unit: m.unit,
      avg: round2(S.avg), goalDays: S.goalDays, totalDays: S.days.length, trend: S.trend.dir,
      anomalies: S.anoms.map(function (d) { return d.date; }), anomalyDays: S.anoms.length,
      activeDay: ad.date, activeValue: Number(valueOf(ad, m.key)),
      chartType: m.chart, goal: m.goal, goalDir: m.goalDir, hoverDay: st.hoverDate,
      trendDelta: round2(S.trend.delta)
    };
  }

  // ---------------- 事件绑定
  el.rangeBtns.forEach(function (b) { b.addEventListener("click", function () { setRange(b.getAttribute("data-range")); }); });
  el.tabs.forEach(function (b) { b.addEventListener("click", function () { setMetric(b.getAttribute("data-metric")); }); });
  el.chart.addEventListener("pointerleave", function () { hoverDay(null); });
  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight") { return; }
    var days = windowDays();
    var i = days.findIndex(function (d) { return d.date === st.activeDate; });
    if (i < 0) { i = days.length - 1; }
    var ni = Math.max(0, Math.min(days.length - 1, i + (ev.key === "ArrowRight" ? 1 : -1)));
    ev.preventDefault();
    selectDay(days[ni].date);
  });

  window.Dashboard = {
    ready: true, setRange: setRange, setMetric: setMetric, selectDay: selectDay,
    hoverDay: hoverDay, getState: getState, render: render
  };
  render();
  window.Dashboard.ready = true;
})();
