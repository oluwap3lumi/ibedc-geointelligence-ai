import { describe, expect, it } from "vitest";
import { getPageLabel } from "./navigation";

describe("getPageLabel", () => {
  it("maps root and nested paths", () => {
    expect(getPageLabel("/")).toBe("Command Centre");
    expect(getPageLabel("/assets/DSS-001")).toBe("Asset Register");
  });
  it("uses a safe fallback", () => expect(getPageLabel("/unknown")).toBe("Workspace"));
});
