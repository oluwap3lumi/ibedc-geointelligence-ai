import { describe, expect, it } from "vitest";

import { formatCoverage, formatNumber, formatPercent, formatRecordedRating } from "./formatters";

describe("shared formatters", () => {
  it("formats Nigerian-locale counts and coverage", () => {
    expect(formatNumber(18724)).toBe("18,724");
    expect(formatCoverage(14308, 18724)).toBe("14,308 of 18,724 records");
  });

  it("keeps percentages and provisional rating labels explicit", () => {
    expect(formatPercent(0.7642)).toBe("76.4%");
    expect(formatRecordedRating(5873.276)).toBe("5,873.28 probable MVA");
  });
});
