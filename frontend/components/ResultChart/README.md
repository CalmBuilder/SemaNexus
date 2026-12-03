<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : README.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# ResultChart 图表组件

组件把智能体生成的 JSON 图表描述转换为带主题和无障碍支持的内联 SVG，并提供“显示数据”表格及 CSV 导出。它只解析和校验数据，不执行生成的代码，也不依赖图表库。

`MarkdownRenderer` 将 `chart` 代码块交给单张图表或 KPI 卡片，将 `chart-carousel` 代码块交给可翻页的折线图组。`fenceBareSpecs(markdown)` 也会包装未写代码围栏的独立图表 JSON；格式错误时会回退为普通代码块。调用示例见下方英文说明。

图表描述的字段及可选值如下：

| 字段                | 说明                                                                                     |
| ------------------- | ---------------------------------------------------------------------------------------- |
| `type`              | `bar`、`hbar`、`line`、`area`、`grouped-bar` 或 `delta`                                  |
| `title`、`subtitle` | 标题必填，副标题可选                                                                     |
| `x`                 | `{ key, label? }`，`key` 必须能在数据行中找到                                            |
| `y`                 | 可选的 `{ label?, format? }`；格式为 `number`、`compact`、`percent` 或 `currency`        |
| `series`            | 1 至 6 项 `{ key, label?, color? }`；颜色为 `green`、`blue`、`amber`、`red` 或 `neutral` |
| `data`              | 1 至 60 行，包含 `x.key` 和各 `series.key` 对应的字段                                    |
| `kpis`              | 可选的摘要指标卡片                                                                       |

`delta` 以零为中心，用绿色和红色区分正负值，仅支持一个数据系列；`grouped-bar` 显示图例。单一数值或不需要比较的单个实体可使用仅含 KPI 的描述，最多 4 项，`tone` 可选 `default`、`accent`、`warn`、`alarm`。轮播支持 2 至 12 张折线图。完整 JSON 示例见下方英文说明。

主要文件：`ChartBlock.tsx` 负责入口与回退；`types.ts`、`parse.ts` 和 `normalize.ts` 负责结构、校验及默认值；`scale.ts`、`geometry.ts` 和 `renderers/` 负责坐标和图形；`ResultChart.tsx`、`ResultChartCarousel.tsx`、`ChartKpi.tsx` 负责显示；`ChartToolbar.tsx` 和 `ChartDataTable.tsx` 负责数据表和导出。

数值条从零开始；超过行数上限时会提示“前 N 条／共 M 条”；缺失值显示为空隙；文本由 React 转义且颜色使用固定枚举；CSV 导出会处理表格公式注入，同时保留真正的负数。组件移植时需处理图标和全局样式两个集成点；组件测试和覆盖率说明见下方。

---

# ResultChart (English)

Renders agent-authored chart specs as themed, accessible inline SVG charts, with
a "Show data" table and CSV export. The agent writes a small JSON spec in a
fenced code block in its answer; this module parses, validates, normalizes, and
draws it. There is no code execution and no charting-library dependency.

## How it is wired

`MarkdownRenderer` routes two fenced languages to this module:

- ` ```chart ` -> a single chart (or a KPI card)
- ` ```chart-carousel ` -> a pageable set of related line charts

```tsx
import { ChartBlock, fenceBareSpecs } from '@/components/ResultChart';

// In MarkdownRenderer, chart/chart-carousel code fences become:
<ChartBlock raw={codeContent} fallback={fallback} />;
```

`fenceBareSpecs(markdown)` also wraps any standalone chart-spec JSON line the
agent forgot to fence, so it still renders instead of showing raw JSON. A
malformed spec falls back to a normal code block, so nothing breaks.

## The chart-spec contract

The agent emits JSON inside the fence. `ChartBlock` picks the renderer by shape:
a full spec draws a chart (or a KPI card when it conveys no comparison), a
KPI-only block draws headline tiles, and a carousel draws pageable line charts.

### Chart spec

```json
{
	"type": "bar",
	"title": "GPUs by Model",
	"subtitle": "Active fleet inventory",
	"x": { "key": "model" },
	"y": { "label": "GPUs", "format": "compact" },
	"series": [{ "key": "gpus", "color": "green" }],
	"data": [
		{ "model": "H100", "gpus": 4200 },
		{ "model": "A100", "gpus": 3100 },
		{ "model": "L40S", "gpus": 1800 }
	]
}
```

| Field    | Notes                                                                                         |
| -------- | --------------------------------------------------------------------------------------------- |
| `type`   | `bar`, `hbar`, `line`, `area`, `grouped-bar`, `delta`                                         |
| `title`  | required; `subtitle` optional                                                                 |
| `x`      | `{ key, label? }`; `key` must resolve on the data rows                                        |
| `y`      | optional `{ label?, format? }`; `format` is `number`, `compact`, `percent`, or `currency`     |
| `series` | 1 to 6 of `{ key, label?, color? }`; `color` is `green`, `blue`, `amber`, `red`, or `neutral` |
| `data`   | 1 to 60 row objects keyed by `x.key` and each `series.key`                                    |
| `kpis`   | optional headline tiles (see below)                                                           |

`delta` accepts one series, diverges around zero and colors gains green / losses red by sign;
`grouped-bar` draws a legend for its multiple series.

### KPI-only spec

For a single value or a one-entity result where a chart would compare nothing:

```json
{
	"title": "Fleet Health",
	"kpis": [
		{ "label": "Total GPUs", "value": "10,000", "sub": "across 4 models", "tone": "accent" },
		{ "label": "At-Risk Nodes", "value": "23", "tone": "warn" }
	]
}
```

`tone` is `default`, `accent`, `warn`, or `alarm`.

### Chart carousel

```json
{
	"title": "Revenue Forecast: Baseline vs Prediction",
	"charts": [
		{
			"type": "line",
			"title": "Baseline vs Prediction",
			"x": { "key": "month" },
			"y": { "format": "currency" },
			"series": [
				{ "key": "baseline", "color": "neutral" },
				{ "key": "prediction", "color": "green" }
			],
			"data": [{ "month": "Jan", "baseline": 5200000, "prediction": 5300000 }]
		},
		{
			"type": "line",
			"title": "Units Shipped",
			"x": { "key": "month" },
			"y": { "format": "compact" },
			"series": [{ "key": "units", "color": "blue" }],
			"data": [{ "month": "Jan", "units": 1800 }]
		}
	]
}
```

A carousel holds 2 to 12 line charts and pages between them.

## Module layout

| File                                     | Responsibility                                                      |
| ---------------------------------------- | ------------------------------------------------------------------- |
| `ChartBlock.tsx`                         | entry: parse a raw fence, pick chart / KPI / carousel, or fall back |
| `types.ts`                               | spec types and allowed values                                       |
| `parse.ts`                               | parse + validate specs; `fenceBareSpecs`, `toNumber`                |
| `normalize.ts`                           | safe axis defaults, top-N truncation, KPI degeneration              |
| `scale.ts`, `geometry.ts`                | domains, formatting, plot geometry                                  |
| `renderers/`                             | per-type primitive marks (axis, bar, hbar, line)                    |
| `ResultChart.tsx`                        | the SVG shell: maps marks, tooltips, gradient fills, toolbar        |
| `ResultChartCarousel.tsx`                | the pageable carousel                                               |
| `ChartKpi.tsx`                           | KPI cards and tiles                                                 |
| `ChartToolbar.tsx`, `ChartDataTable.tsx` | Show-data toggle and CSV export                                     |

## Safety and accessibility

- Magnitude bars start at zero; large numbers are compacted on the axis.
- Rankings past the row cap show a disclosed "top N of M" note, never a silent drop.
- Missing points render as gaps, never an implied zero.
- Colors are a fixed enum and all text is escaped React content, so an
  agent-authored spec has no injection surface.
- The CSV export neutralizes spreadsheet formula injection while preserving real
  negative values.

## Portability

The module is self-contained apart from two integration points: the
toolbar/carousel icons from `@/adapters/ui/icons`, and the `.result-chart*` CSS
rules in `app/globals.css`. To reuse it elsewhere, inline those two and the
module renders standalone.

## Tests

`export-csv.test.ts` exercises CSV export safety and formatting. Run frontend
tests with `pnpm exec vitest run` from `frontend/`.
