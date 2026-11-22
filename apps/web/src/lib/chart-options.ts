import type { EChartsCoreOption } from "echarts/core";
import type { components } from "./api-types";

type ComparisonRow = components["schemas"]["ComparisonRow"];

const text = "var(--muted-foreground)";
const grid = "var(--border)";
const colors = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)"];

export function distributionOption(
  counts: Record<string, number>,
  name: string,
): EChartsCoreOption {
  return {
    aria: { enabled: true },
    color: colors,
    tooltip: { trigger: "item", valueFormatter: (value: number) => value.toLocaleString("en-NG") },
    legend: { bottom: 0, textStyle: { color: text } },
    series: [
      {
        name,
        type: "pie",
        radius: ["48%", "70%"],
        center: ["50%", "43%"],
        label: { color: text, formatter: "{b}\n{c}" },
        data: Object.entries(counts).map(([key, value]) => ({
          name: key.replaceAll("_", " "),
          value,
        })),
      },
    ],
  };
}

export function comparisonOption(rows: ComparisonRow[]): EChartsCoreOption {
  return {
    aria: { enabled: true },
    color: [colors[0], colors[2], colors[3]],
    tooltip: { trigger: "axis" },
    legend: { top: 0, textStyle: { color: text } },
    grid: { left: 44, right: 14, top: 44, bottom: 62 },
    xAxis: {
      type: "category",
      data: rows.map(({ label }) => label),
      axisLabel: { color: text, rotate: rows.length > 4 ? 28 : 0, hideOverlap: true },
      axisLine: { lineStyle: { color: grid } },
    },
    yAxis: { type: "value", axisLabel: { color: text }, splitLine: { lineStyle: { color: grid } } },
    series: [
      { name: "Active", type: "bar", stack: "status", data: rows.map(({ active }) => active) },
      {
        name: "Inactive",
        type: "bar",
        stack: "status",
        data: rows.map(({ inactive }) => inactive),
      },
      {
        name: "Unknown",
        type: "bar",
        stack: "status",
        data: rows.map(({ unknown_status }) => unknown_status),
      },
    ],
  };
}

export function feederOption(rows: ComparisonRow[]): EChartsCoreOption {
  return {
    aria: { enabled: true },
    color: [colors[0], colors[2]],
    tooltip: { trigger: "axis" },
    legend: { top: 0, textStyle: { color: text } },
    grid: { left: 130, right: 20, top: 44, bottom: 22 },
    xAxis: { type: "value", axisLabel: { color: text }, splitLine: { lineStyle: { color: grid } } },
    yAxis: {
      type: "category",
      inverse: true,
      data: rows.map(({ label }) => label),
      axisLabel: { color: text, width: 110, overflow: "truncate" },
      axisLine: { lineStyle: { color: grid } },
    },
    series: [
      { name: "DSS records", type: "bar", data: rows.map(({ total }) => total) },
      { name: "Unmetered", type: "bar", data: rows.map(({ unmetered }) => unmetered) },
    ],
  };
}

export function meteringComparisonOption(rows: ComparisonRow[]): EChartsCoreOption {
  return {
    aria: { enabled: true },
    color: [colors[1], colors[2], colors[3]],
    tooltip: { trigger: "axis" },
    legend: { top: 0, textStyle: { color: text } },
    grid: { left: 44, right: 14, top: 44, bottom: 62 },
    xAxis: {
      type: "category",
      data: rows.map(({ label }) => label),
      axisLabel: { color: text, rotate: rows.length > 4 ? 28 : 0, hideOverlap: true },
      axisLine: { lineStyle: { color: grid } },
    },
    yAxis: { type: "value", axisLabel: { color: text }, splitLine: { lineStyle: { color: grid } } },
    series: [
      { name: "Metered", type: "bar", stack: "metering", data: rows.map(({ metered }) => metered) },
      {
        name: "Unmetered",
        type: "bar",
        stack: "metering",
        data: rows.map(({ unmetered }) => unmetered),
      },
      {
        name: "Unknown",
        type: "bar",
        stack: "metering",
        data: rows.map(({ unknown_metering }) => unknown_metering),
      },
    ],
  };
}

export function ratingOption(
  rows: components["schemas"]["RatingDistributionRow"][],
): EChartsCoreOption {
  return {
    aria: { enabled: true },
    color: [colors[1]],
    tooltip: { trigger: "axis" },
    grid: { left: 44, right: 14, top: 20, bottom: 55 },
    xAxis: {
      type: "category",
      name: "Exact recorded rating",
      data: rows.map(({ rating }) => String(rating)),
      axisLabel: { color: text },
      nameTextStyle: { color: text },
      axisLine: { lineStyle: { color: grid } },
    },
    yAxis: {
      type: "value",
      name: "Records",
      axisLabel: { color: text },
      nameTextStyle: { color: text },
      splitLine: { lineStyle: { color: grid } },
    },
    series: [{ type: "bar", data: rows.map(({ count }) => count) }],
  };
}
