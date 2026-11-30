import { describe, expect, it } from "vitest";
import { readCopilotChart, readCopilotMapAction } from "./copilot-actions";

describe("Copilot action contracts", () => {
  it("preserves missing chart points and rejects a partial donut", () => {
    const base = {
      series_label: "Synthetic rating",
      unit: "Unconfirmed",
      partial: true,
      coverage_note: "Partial coverage",
      points: [{ label: "OYO", value: null }],
    };
    expect(readCopilotChart({ ...base, type: "bar" })?.points[0]?.value).toBeNull();
    expect(readCopilotChart({ ...base, type: "donut" })).toBeNull();
  });

  it("limits map actions to scoped numeric bounds and record IDs", () => {
    const action = {
      type: "highlight_dss",
      row_ids: [7, 7],
      bounds: [4, 7, 4, 7],
      truncated: false,
    };
    expect(readCopilotMapAction(action)?.rowIds).toEqual([7]);
    expect(readCopilotMapAction({ ...action, bounds: [0, 0, 4, 7] })).toBeNull();
    expect(readCopilotMapAction({ ...action, row_ids: [0] })).toBeNull();
  });
});
