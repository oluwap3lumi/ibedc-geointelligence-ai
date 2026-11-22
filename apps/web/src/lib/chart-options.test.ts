import { describe, expect, it } from "vitest";
import { comparisonOption, distributionOption } from "./chart-options";

describe("dashboard chart mappers", () => {
  it("keeps the unknown condition bucket", () => {
    const option = distributionOption({ good: 8, bad: 1, unknown: 3 }, "Condition");
    expect(JSON.stringify(option)).toContain('"name":"unknown","value":3');
  });
  it("maps status components without recalculating counts", () => {
    const option = comparisonOption([
      {
        key: "OYO",
        label: "OYO",
        total: 10,
        active: 7,
        inactive: 2,
        unknown_status: 1,
        metered: 5,
        unmetered: 4,
        unknown_metering: 1,
      },
    ]);
    expect(JSON.stringify(option)).toContain('"data":[7]');
    expect(JSON.stringify(option)).toContain('"data":[1]');
  });
});
