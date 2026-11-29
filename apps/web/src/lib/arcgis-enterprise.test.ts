import { describe, expect, it } from "vitest";
import { getEnterpriseGatewayUrl } from "./arcgis-enterprise";

describe("Enterprise gateway configuration", () => {
  it("accepts an HTTPS portal address", () => {
    expect(getEnterpriseGatewayUrl(" https://portal.test/portal/home/ ")).toBe(
      "https://portal.test/portal/home/",
    );
  });

  it.each([
    undefined,
    "",
    "/portal",
    "http://portal.test",
    "javascript:alert(1)",
    "https://user:password@portal.test/",
    "https://portal.test/?token=example",
    "https://portal.test/#access_token=example",
  ])("rejects %s", (value) => {
    expect(getEnterpriseGatewayUrl(value)).toBeUndefined();
  });
});
