// 由 02_inputs/tools/gen_inputs.py 生成，勿手改（真源 = 02_inputs/data.json + scene.json）
window.__PACK = {
 "scene": {
  "schema": "clawhunt.b1.dashboard/1",
  "task_id": 10835,
  "title": "汀岚健康 · 一周体征看板（B1 数据看板·健康指标·专家）",
  "brand": "汀岚健康（虚构品牌）",
  "canvas": {
   "w": 1200,
   "h": 900
  },
  "ranges": [
   7,
   30
  ],
  "defaults": {
   "range": 7,
   "metric": "rhr"
  },
  "metrics": [
   {
    "key": "rhr",
    "name": "静息心率",
    "unit": "bpm",
    "goal": 65,
    "goalDir": "max",
    "decimals": 0,
    "chart": "line"
   },
   {
    "key": "hrv",
    "name": "心率变异性",
    "unit": "ms",
    "goal": 45,
    "goalDir": "min",
    "decimals": 0,
    "chart": "line"
   },
   {
    "key": "sleep",
    "name": "睡眠时长",
    "unit": "min",
    "goal": 420,
    "goalDir": "min",
    "decimals": 0,
    "chart": "stacked"
   },
   {
    "key": "steps",
    "name": "步数",
    "unit": "步",
    "goal": 8000,
    "goalDir": "min",
    "decimals": 0,
    "chart": "bar"
   },
   {
    "key": "spo2",
    "name": "血氧饱和度",
    "unit": "%",
    "goal": 95,
    "goalDir": "min",
    "decimals": 1,
    "chart": "line"
   }
  ],
  "detailFields": [
   "rhr",
   "hrv",
   "sleep",
   "steps",
   "spo2",
   "weight"
  ],
  "detailExtra": {
   "weight": {
    "name": "体重",
    "unit": "kg",
    "decimals": 1
   }
  },
  "sleepStages": [
   {
    "key": "deep",
    "name": "深睡",
    "color": "#2f5f8f"
   },
   {
    "key": "light",
    "name": "浅睡",
    "color": "#7fb2d9"
   },
   {
    "key": "rem",
    "name": "快速眼动",
    "color": "#e79ab6"
   },
   {
    "key": "awake",
    "name": "清醒",
    "color": "#e9c46a"
   }
  ],
  "anomaly": {
   "rules": [
    {
     "key": "rhr_high",
     "metric": "rhr",
     "op": ">=",
     "threshold": 70,
     "label": "静息心率 ≥70 bpm"
    },
    {
     "key": "hrv_low",
     "metric": "hrv",
     "op": "<=",
     "threshold": 34,
     "label": "HRV ≤34 ms"
    },
    {
     "key": "sleep_low",
     "metric": "sleep",
     "op": "<",
     "threshold": 360,
     "label": "睡眠 <360 min"
    },
    {
     "key": "spo2_low",
     "metric": "spo2",
     "op": "<",
     "threshold": 95,
     "label": "血氧 <95%"
    }
   ],
   "note": "窗口内某天命中任一规则即记该天为异常日；flags 为命中的规则 key 列表"
  },
  "trend": {
   "thirdMin": 1,
   "flatRatio": 0.01,
   "note": "窗口前 1/3 均值 vs 后 1/3 均值（k=max(thirdMin, n//3)），差值 ≤ flatRatio×窗口均值 记 flat"
  },
  "summaryFormulas": {
   "avg": "窗口内该指标值的算术平均，保留 2 位（data-value）",
   "goalDays": "窗口内满足目标值的天数（goalDir=max 取 ≤goal，min 取 ≥goal）",
   "sleep": "睡眠时长 = deep + light + rem（不含 awake）；堆叠条四段之和 = inBed",
   "trend": "up / down / flat，见 trend 规则"
  },
  "samples": [
   {
    "range": 7,
    "metric": "rhr",
    "avg": 63.29,
    "goalDays": 6,
    "totalDays": 7,
    "trend": "up",
    "anomalyDays": 1,
    "anomalyDates": [
     "2026-11-28"
    ]
   },
   {
    "range": 7,
    "metric": "sleep",
    "avg": 431.71,
    "goalDays": 6,
    "totalDays": 7,
    "trend": "down",
    "anomalyDays": 1,
    "anomalyDates": [
     "2026-11-28"
    ]
   },
   {
    "range": 30,
    "metric": "rhr",
    "avg": 62.73,
    "goalDays": 28,
    "totalDays": 30,
    "trend": "flat",
    "anomalyDays": 4,
    "anomalyDates": [
     "2026-11-06",
     "2026-11-13",
     "2026-11-21",
     "2026-11-28"
    ]
   },
   {
    "range": 30,
    "metric": "sleep",
    "avg": 438.97,
    "goalDays": 28,
    "totalDays": 30,
    "trend": "down",
    "anomalyDays": 4,
    "anomalyDates": [
     "2026-11-06",
     "2026-11-13",
     "2026-11-21",
     "2026-11-28"
    ]
   },
   {
    "range": 30,
    "metric": "steps",
    "avg": 8560.9,
    "goalDays": 17,
    "totalDays": 30,
    "trend": "down",
    "anomalyDays": 4,
    "anomalyDates": [
     "2026-11-06",
     "2026-11-13",
     "2026-11-21",
     "2026-11-28"
    ]
   },
   {
    "range": 30,
    "metric": "hrv",
    "avg": 48.17,
    "goalDays": 25,
    "totalDays": 30,
    "trend": "up",
    "anomalyDays": 4,
    "anomalyDates": [
     "2026-11-06",
     "2026-11-13",
     "2026-11-21",
     "2026-11-28"
    ]
   }
  ]
 },
 "data": {
  "schema": "clawhunt.b1.health/1",
  "task_id": 10835,
  "title": "汀岚健康 · 一周体征看板（B1 数据看板·健康指标·专家）",
  "note": "合成数据，非真实个人；由 02_inputs/tools/gen_inputs.py 以固定 seed 确定性生成，勿手改",
  "seed": 2026110835,
  "generated_by": "02_inputs/tools/gen_inputs.py",
  "rangeStart": "2026-11-02",
  "rangeEnd": "2026-12-01",
  "days": [
   {
    "date": "2026-11-02",
    "weekday": "周一",
    "index": 0,
    "rhr": 63,
    "hrv": 45,
    "sleep": 470,
    "steps": 6659,
    "spo2": 97.5,
    "weight": 67.8,
    "deep": 94,
    "light": 287,
    "rem": 89,
    "awake": 24,
    "inBed": 494,
    "flags": []
   },
   {
    "date": "2026-11-03",
    "weekday": "周二",
    "index": 1,
    "rhr": 63,
    "hrv": 49,
    "sleep": 424,
    "steps": 11125,
    "spo2": 96.0,
    "weight": 67.7,
    "deep": 91,
    "light": 235,
    "rem": 98,
    "awake": 24,
    "inBed": 448,
    "flags": []
   },
   {
    "date": "2026-11-04",
    "weekday": "周三",
    "index": 2,
    "rhr": 64,
    "hrv": 52,
    "sleep": 439,
    "steps": 10867,
    "spo2": 96.0,
    "weight": 67.8,
    "deep": 101,
    "light": 246,
    "rem": 92,
    "awake": 28,
    "inBed": 467,
    "flags": []
   },
   {
    "date": "2026-11-05",
    "weekday": "周四",
    "index": 3,
    "rhr": 59,
    "hrv": 47,
    "sleep": 460,
    "steps": 9322,
    "spo2": 96.3,
    "weight": 67.6,
    "deep": 92,
    "light": 281,
    "rem": 87,
    "awake": 32,
    "inBed": 492,
    "flags": []
   },
   {
    "date": "2026-11-06",
    "weekday": "周五",
    "index": 4,
    "rhr": 76,
    "hrv": 31,
    "sleep": 444,
    "steps": 10192,
    "spo2": 97.5,
    "weight": 67.5,
    "deep": 95,
    "light": 247,
    "rem": 102,
    "awake": 22,
    "inBed": 466,
    "flags": [
     "rhr_high",
     "hrv_low"
    ]
   },
   {
    "date": "2026-11-07",
    "weekday": "周六",
    "index": 5,
    "rhr": 62,
    "hrv": 44,
    "sleep": 426,
    "steps": 7948,
    "spo2": 96.0,
    "weight": 67.9,
    "deep": 98,
    "light": 239,
    "rem": 89,
    "awake": 24,
    "inBed": 450,
    "flags": []
   },
   {
    "date": "2026-11-08",
    "weekday": "周日",
    "index": 6,
    "rhr": 64,
    "hrv": 44,
    "sleep": 459,
    "steps": 6797,
    "spo2": 97.0,
    "weight": 67.6,
    "deep": 92,
    "light": 280,
    "rem": 87,
    "awake": 29,
    "inBed": 488,
    "flags": []
   },
   {
    "date": "2026-11-09",
    "weekday": "周一",
    "index": 7,
    "rhr": 59,
    "hrv": 45,
    "sleep": 426,
    "steps": 7292,
    "spo2": 97.0,
    "weight": 67.7,
    "deep": 92,
    "light": 236,
    "rem": 98,
    "awake": 30,
    "inBed": 456,
    "flags": []
   },
   {
    "date": "2026-11-10",
    "weekday": "周二",
    "index": 8,
    "rhr": 61,
    "hrv": 49,
    "sleep": 454,
    "steps": 10492,
    "spo2": 96.0,
    "weight": 68.1,
    "deep": 104,
    "light": 255,
    "rem": 95,
    "awake": 23,
    "inBed": 477,
    "flags": []
   },
   {
    "date": "2026-11-11",
    "weekday": "周三",
    "index": 9,
    "rhr": 59,
    "hrv": 49,
    "sleep": 438,
    "steps": 8790,
    "spo2": 96.0,
    "weight": 67.5,
    "deep": 88,
    "light": 267,
    "rem": 83,
    "awake": 25,
    "inBed": 463,
    "flags": []
   },
   {
    "date": "2026-11-12",
    "weekday": "周四",
    "index": 10,
    "rhr": 64,
    "hrv": 48,
    "sleep": 460,
    "steps": 7645,
    "spo2": 96.0,
    "weight": 67.8,
    "deep": 99,
    "light": 255,
    "rem": 106,
    "awake": 29,
    "inBed": 489,
    "flags": []
   },
   {
    "date": "2026-11-13",
    "weekday": "周五",
    "index": 11,
    "rhr": 64,
    "hrv": 51,
    "sleep": 342,
    "steps": 6748,
    "spo2": 97.0,
    "weight": 68.1,
    "deep": 79,
    "light": 191,
    "rem": 72,
    "awake": 24,
    "inBed": 366,
    "flags": [
     "sleep_low"
    ]
   },
   {
    "date": "2026-11-14",
    "weekday": "周六",
    "index": 12,
    "rhr": 60,
    "hrv": 50,
    "sleep": 467,
    "steps": 8391,
    "spo2": 96.3,
    "weight": 68.1,
    "deep": 93,
    "light": 285,
    "rem": 89,
    "awake": 23,
    "inBed": 490,
    "flags": []
   },
   {
    "date": "2026-11-15",
    "weekday": "周日",
    "index": 13,
    "rhr": 62,
    "hrv": 44,
    "sleep": 426,
    "steps": 9060,
    "spo2": 96.0,
    "weight": 67.8,
    "deep": 92,
    "light": 236,
    "rem": 98,
    "awake": 24,
    "inBed": 450,
    "flags": []
   },
   {
    "date": "2026-11-16",
    "weekday": "周一",
    "index": 14,
    "rhr": 64,
    "hrv": 47,
    "sleep": 450,
    "steps": 9455,
    "spo2": 96.0,
    "weight": 68.1,
    "deep": 104,
    "light": 252,
    "rem": 94,
    "awake": 29,
    "inBed": 479,
    "flags": []
   },
   {
    "date": "2026-11-17",
    "weekday": "周二",
    "index": 15,
    "rhr": 63,
    "hrv": 47,
    "sleep": 447,
    "steps": 6484,
    "spo2": 96.3,
    "weight": 68.1,
    "deep": 89,
    "light": 273,
    "rem": 85,
    "awake": 31,
    "inBed": 478,
    "flags": []
   },
   {
    "date": "2026-11-18",
    "weekday": "周三",
    "index": 16,
    "rhr": 62,
    "hrv": 47,
    "sleep": 464,
    "steps": 11112,
    "spo2": 96.5,
    "weight": 68.2,
    "deep": 100,
    "light": 257,
    "rem": 107,
    "awake": 23,
    "inBed": 487,
    "flags": []
   },
   {
    "date": "2026-11-19",
    "weekday": "周四",
    "index": 17,
    "rhr": 64,
    "hrv": 48,
    "sleep": 429,
    "steps": 8291,
    "spo2": 96.5,
    "weight": 68.0,
    "deep": 99,
    "light": 240,
    "rem": 90,
    "awake": 24,
    "inBed": 453,
    "flags": []
   },
   {
    "date": "2026-11-20",
    "weekday": "周五",
    "index": 18,
    "rhr": 59,
    "hrv": 55,
    "sleep": 425,
    "steps": 10826,
    "spo2": 96.5,
    "weight": 67.6,
    "deep": 85,
    "light": 259,
    "rem": 81,
    "awake": 27,
    "inBed": 452,
    "flags": []
   },
   {
    "date": "2026-11-21",
    "weekday": "周六",
    "index": 19,
    "rhr": 63,
    "hrv": 55,
    "sleep": 469,
    "steps": 7210,
    "spo2": 94.2,
    "weight": 68.3,
    "deep": 101,
    "light": 260,
    "rem": 108,
    "awake": 33,
    "inBed": 502,
    "flags": [
     "spo2_low"
    ]
   },
   {
    "date": "2026-11-22",
    "weekday": "周日",
    "index": 20,
    "rhr": 60,
    "hrv": 53,
    "sleep": 426,
    "steps": 9358,
    "spo2": 96.0,
    "weight": 68.3,
    "deep": 98,
    "light": 239,
    "rem": 89,
    "awake": 21,
    "inBed": 447,
    "flags": []
   },
   {
    "date": "2026-11-23",
    "weekday": "周一",
    "index": 21,
    "rhr": 64,
    "hrv": 52,
    "sleep": 440,
    "steps": 7267,
    "spo2": 97.5,
    "weight": 67.8,
    "deep": 88,
    "light": 268,
    "rem": 84,
    "awake": 25,
    "inBed": 465,
    "flags": []
   },
   {
    "date": "2026-11-24",
    "weekday": "周二",
    "index": 22,
    "rhr": 60,
    "hrv": 52,
    "sleep": 462,
    "steps": 10293,
    "spo2": 96.5,
    "weight": 68.3,
    "deep": 99,
    "light": 257,
    "rem": 106,
    "awake": 29,
    "inBed": 491,
    "flags": []
   },
   {
    "date": "2026-11-25",
    "weekday": "周三",
    "index": 23,
    "rhr": 62,
    "hrv": 52,
    "sleep": 465,
    "steps": 6211,
    "spo2": 96.3,
    "weight": 68.0,
    "deep": 107,
    "light": 260,
    "rem": 98,
    "awake": 33,
    "inBed": 498,
    "flags": []
   },
   {
    "date": "2026-11-26",
    "weekday": "周四",
    "index": 24,
    "rhr": 60,
    "hrv": 54,
    "sleep": 434,
    "steps": 9962,
    "spo2": 96.5,
    "weight": 68.2,
    "deep": 87,
    "light": 265,
    "rem": 82,
    "awake": 22,
    "inBed": 456,
    "flags": []
   },
   {
    "date": "2026-11-27",
    "weekday": "周五",
    "index": 25,
    "rhr": 64,
    "hrv": 44,
    "sleep": 442,
    "steps": 7738,
    "spo2": 96.0,
    "weight": 68.4,
    "deep": 95,
    "light": 245,
    "rem": 102,
    "awake": 25,
    "inBed": 467,
    "flags": []
   },
   {
    "date": "2026-11-28",
    "weekday": "周六",
    "index": 26,
    "rhr": 71,
    "hrv": 46,
    "sleep": 350,
    "steps": 9424,
    "spo2": 96.3,
    "weight": 68.0,
    "deep": 80,
    "light": 196,
    "rem": 74,
    "awake": 22,
    "inBed": 372,
    "flags": [
     "rhr_high",
     "sleep_low"
    ]
   },
   {
    "date": "2026-11-29",
    "weekday": "周日",
    "index": 27,
    "rhr": 61,
    "hrv": 53,
    "sleep": 444,
    "steps": 6418,
    "spo2": 97.5,
    "weight": 68.4,
    "deep": 89,
    "light": 271,
    "rem": 84,
    "awake": 31,
    "inBed": 475,
    "flags": []
   },
   {
    "date": "2026-11-30",
    "weekday": "周一",
    "index": 28,
    "rhr": 63,
    "hrv": 47,
    "sleep": 457,
    "steps": 8949,
    "spo2": 97.5,
    "weight": 68.1,
    "deep": 98,
    "light": 254,
    "rem": 105,
    "awake": 23,
    "inBed": 480,
    "flags": []
   },
   {
    "date": "2026-12-01",
    "weekday": "周二",
    "index": 29,
    "rhr": 62,
    "hrv": 45,
    "sleep": 430,
    "steps": 6501,
    "spo2": 96.5,
    "weight": 68.4,
    "deep": 99,
    "light": 241,
    "rem": 90,
    "awake": 24,
    "inBed": 454,
    "flags": []
   }
  ]
 },
 "palette": {
  "paper": "#fbfaf6",
  "card": "#ffffff",
  "ink": "#1f2b33",
  "inkSoft": "#5a6b76",
  "grid": "#e4e8eb",
  "axis": "#c3cdd4",
  "teal": "#1d8a86",
  "coral": "#e05a43",
  "amber": "#e2a12e",
  "indigo": "#4c5fb3",
  "mint": "#d8efe9",
  "sand": "#f6efe1",
  "rose": "#fbe6e0",
  "muted": "#8b98a1",
  "white": "#ffffff"
 }
};
