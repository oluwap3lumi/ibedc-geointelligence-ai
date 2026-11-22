import { describe, expect, it } from "vitest";
import { readFilters, updateFilter, writeFilters } from "./filters";

describe("URL-backed filters", () => {
  it("reads only allowlisted non-empty parameters", () => {
    expect(
      readFilters(new URLSearchParams("state=OYO&region=NEW+OYO&unsafe=drop&status=")),
    ).toEqual({ state: "OYO", region: "NEW OYO" });
  });
  it("clears operational descendants when a parent changes", () => {
    const current = {
      state: "OYO",
      region: "R1",
      business_hub_id: "H1",
      feeder_id: "F1",
      condition: "good",
    };
    expect(updateFilter(current, "region", "R2")).toEqual({
      state: "OYO",
      region: "R2",
      condition: "good",
    });
    expect(updateFilter(current, "business_hub_id", "H2")).toEqual({
      state: "OYO",
      region: "R1",
      business_hub_id: "H2",
      condition: "good",
    });
  });
  it("preserves unrelated URL state while replacing filters", () => {
    expect(
      writeFilters(new URLSearchParams("page=2&state=OYO"), {
        state: "KWARA",
        status: "active",
      }).toString(),
    ).toBe("page=2&state=KWARA&status=active");
  });
});
