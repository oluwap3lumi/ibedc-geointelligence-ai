import { describe, expect, it } from "vitest";
import { copilotResultCsv } from "./copilot-csv";

describe("Copilot CSV", () => {
  it("quotes fields and neutralizes formula-like text", () => {
    const result = copilotResultCsv({
      tool: "asset_query",
      summary: "Synthetic",
      warnings: [],
      data: { rows: [{ name: 'Site "A"', value: " \t=1+1" }] },
      evidence: {
        query_spec: "State = Oyo",
        row_count: 1,
        coverage: { used: 1, total: 1, note: "Complete" },
      },
    });
    expect(result).toContain('"Site ""A""","\' \t=1+1"');
    expect(result).toContain('"State = Oyo","Complete"');
  });
});
