import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { isAbsolute, relative, resolve } from "node:path";
import { V1_MAP_EXTENT } from "../src/lib/map-config";

test.beforeEach(async ({ context }) => {
  const assets = resolve("node_modules/@arcgis/core/assets");
  const prefix = /^https:\/\/js\.arcgis\.com\/[^/]+\/@arcgis\/core\/assets\//;
  await context.route(prefix, async (route) => {
    const url = new URL(route.request().url());
    const asset = resolve(assets, url.href.replace(prefix, "").split("?")[0]);
    const localPath = relative(assets, asset);
    if (!localPath || localPath.startsWith("..") || isAbsolute(localPath)) {
      await route.abort();
      return;
    }
    await route.fulfill({ path: asset, headers: { "Access-Control-Allow-Origin": "*" } });
  });
});

test("filters the administrator audit log and pages to older events", async ({ page }) => {
  test.setTimeout(90_000);
  await page.route("**/api/v1/admin/audit?**", (route) => {
    const params = new URL(route.request().url()).searchParams;
    const id = params.has("before") ? 10 : 11;
    const login = params.get("action") === "login";
    return route.fulfill({
      json: {
        events: [
          {
            id,
            occurred_at: "2026-12-01T09:00:00Z",
            actor_role: "admin",
            action: login ? "login" : "query",
            endpoint: login ? "/api/v1/auth/login" : "/api/v1/kpis",
            status_code: 200,
            tool: null,
            row_count: null,
            filters: [],
            request_ref: `synthetic-request-${id}`,
            session_ref: "synthetic-session",
          },
        ],
        next_before: id === 11 ? 11 : null,
      },
    });
  });
  await page.goto("/admin/audit");
  await expect(page.getByRole("heading", { name: "Audit log" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "/api/v1/kpis" })).toBeVisible();
  await page.getByLabel("Event").selectOption("login");
  await expect(page.getByRole("cell", { name: "/api/v1/auth/login" })).toBeVisible();
  await page.getByRole("button", { name: "Older events" }).click();
  await expect(page.getByRole("cell", { name: "synthetic-request-10" })).toBeVisible();
});

test("signs in through the development session page", async ({ page }) => {
  test.setTimeout(90_000);
  await page.route("**/api/v1/auth/login", async (route) => {
    if (route.request().method() === "OPTIONS") {
      await route.fulfill({
        status: 204,
        headers: {
          "Access-Control-Allow-Origin": "http://127.0.0.1:3100",
          "Access-Control-Allow-Credentials": "true",
          "Access-Control-Allow-Methods": "POST",
          "Access-Control-Allow-Headers": "Content-Type",
        },
      });
      return;
    }
    expect(route.request().method()).toBe("POST");
    const { username, password } = route.request().postDataJSON();
    expect(username).toBe("analyst");
    await route.fulfill({
      status: password === "synthetic-browser-credential" ? 200 : 401,
      headers: {
        "Access-Control-Allow-Origin": "http://127.0.0.1:3100",
        "Access-Control-Allow-Credentials": "true",
      },
      json: { role: "analyst" },
    });
  });
  const signInPage = await page.goto("/sign-in");
  expect(signInPage?.headers()["x-frame-options"]).toBe("DENY");
  expect(signInPage?.headers()["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(signInPage?.headers()["x-powered-by"]).toBeUndefined();
  await page.getByLabel("Account").selectOption("analyst");
  await page.getByLabel("Password").fill("incorrect");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(
    page.getByRole("alert").filter({ hasText: "Invalid sign-in credentials." }),
  ).toBeVisible();
  await page.getByLabel("Password").fill("synthetic-browser-credential");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL("http://127.0.0.1:3100/", { timeout: 30_000 });
});

test("generates a scoped report from the standalone Reports page", async ({ page }) => {
  test.setTimeout(90_000);
  const token = `${"a".repeat(32)}.9999999999.${"b".repeat(64)}`;
  const path = `/api/v1/copilot/exports/${token}`;
  let combinedRequested = false;
  await page.route("**/api/v1/copilot/reports", (route) => {
    const body = route.request().postDataJSON();
    combinedRequested = body.template === "condition_metering";
    expect(body).toEqual(
      combinedRequested
        ? {
            format: "pdf",
            template: "condition_metering",
            aggregate: "count",
            group_by: null,
            filters: [{ field: "state", operator: "eq", values: ["OYO"] }],
          }
        : {
            format: "xlsx",
            template: "summary",
            aggregate: "count",
            group_by: "condition",
            filters: [{ field: "state", operator: "eq", values: ["OYO"] }],
          },
    );
    return route.fulfill({
      json: {
        summary: combinedRequested ? "Executive PDF ready." : "Excel report ready.",
        evidence: {
          query_spec: "State = OYO",
          coverage: { note: "7 of 7 matched records counted." },
        },
        warnings: [],
        ui: { export: { status: "ready", download: { download_url: path } } },
      },
    });
  });
  await page.route(`**${path}`, (route) =>
    route.fulfill({
      headers: { "Content-Disposition": 'attachment; filename="ibedc-dss-report.xlsx"' },
      body: "Synthetic download fixture",
    }),
  );
  await page.goto("/reports?state=OYO");
  await page.getByRole("combobox", { name: "Format", exact: true }).selectOption("xlsx");
  await page.getByRole("combobox", { name: "Group by", exact: true }).selectOption("condition");
  await page.getByRole("button", { name: "Generate report" }).click();
  await expect(page.getByText("7 of 7 matched records counted.")).toBeVisible();
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("link", { name: "Download report" }).click(),
  ]);
  expect(download.suggestedFilename()).toBe("ibedc-dss-report.xlsx");
  await page.getByRole("combobox", { name: "Report template" }).selectOption("condition_metering");
  await page.getByRole("button", { name: "Generate report" }).click();
  await expect(page.getByText("Executive PDF ready.")).toBeVisible();
  expect(combinedRequested).toBe(true);
});

test("opens shared Copilot and shows evidence from SSE", async ({ page }) => {
  test.setTimeout(300_000);
  await page.route("**/api/v1/map/assets.geojson?**", (route) =>
    route.fulfill({
      json: {
        type: "FeatureCollection",
        features: [
          {
            type: "Feature",
            id: 12,
            geometry: { type: "Point", coordinates: [4, 7] },
            properties: { row_id: 12, status: "active" },
          },
        ],
        metadata: {
          total_matches: 1,
          mappable_matches: 1,
          excluded_invalid_coordinates: 0,
          viewport_matches: 1,
          returned_features: 1,
          truncated: false,
        },
      },
    }),
  );
  await page.route("**/api/v1/copilot/chat", (route) => {
    expect(route.request().postDataJSON()).toEqual({ message: "Count DSS" });
    const answer = {
      text: "7 DSS records matched.",
      envelopes: [
        {
          tool: "asset_query",
          summary: "7 DSS records matched.",
          evidence: {
            query_spec: "State = Oyo",
            row_count: 1,
            coverage: { used: 7, total: 7, note: "7 of 7 matched records counted." },
            record_ids: [12],
          },
          warnings: [],
          ui: {
            chart_spec: {
              type: "bar",
              series_label: "DSS records",
              unit: "records",
              partial: false,
              points: [{ label: "OYO", value: 7 }],
              coverage_note: "Synthetic chart coverage.",
            },
            map_action: {
              type: "highlight_dss",
              row_ids: [12],
              bounds: [4, 7, 4, 7],
              truncated: false,
            },
          },
        },
      ],
      suggested_followups: [],
    };
    return route.fulfill({
      contentType: "text/event-stream",
      body: `event: ready\ndata: {}\n\nevent: final\ndata: ${JSON.stringify(answer)}\n\n`,
    });
  });
  await page.goto("/reports");
  await page.getByRole("button", { name: "Copilot", exact: true }).click();
  const panel = page.getByRole("region", { name: "Copilot chat" });
  await panel.getByLabel("Your question").fill("Count DSS");
  await panel.getByRole("button", { name: "Send" }).click();
  await expect(panel.getByRole("log")).toContainText("7 DSS records matched.");
  await expect(panel.getByRole("img", { name: "DSS records" })).toBeVisible();
  await expect(panel.getByText(/Synthetic chart coverage/)).toBeVisible();
  await panel.getByText("How was this calculated?").click();
  await expect(panel.getByText("7 of 7 matched records counted.")).toBeVisible();
  await expect(panel.getByRole("link", { name: "Record 12" })).toHaveAttribute(
    "href",
    "/assets?row=12",
  );
  await page.getByRole("link", { name: "AI Copilot" }).click();
  await expect(page.getByRole("heading", { name: "AI Data Copilot" })).toBeVisible({
    timeout: 30_000,
  });
  await expect(panel.getByRole("log")).toContainText("7 DSS records matched.");
  await panel.getByRole("button", { name: "Show on map" }).click();
  await expect(page).toHaveURL(/\/map$/, { timeout: 180_000 });
  await expect(page.getByText("Copilot highlights · 1 of 1 requested IDs loaded")).toBeVisible({
    timeout: 90_000,
  });
  await page.getByRole("button", { name: "Clear Copilot highlights" }).click();
  await expect(page.getByText(/requested IDs loaded/)).toHaveCount(0);
});

test("resizes, regenerates, downloads and resets the Copilot conversation", async ({ page }) => {
  test.setTimeout(90_000);
  const calls: unknown[] = [];
  await page.route("**/api/v1/copilot/reset", (route) => route.fulfill({ status: 204 }));
  await page.route("**/api/v1/copilot/chat", (route) => {
    calls.push(route.request().postDataJSON());
    const answer = {
      text: calls.length === 1 ? "Original answer" : "Replacement answer",
      suggested_followups: ["Inspect coordinates next."],
      envelopes: [
        {
          tool: "asset_query",
          summary: "Synthetic result",
          warnings: [],
          data: { rows: [{ row_id: 7 }] },
          evidence: {
            query_spec: "Oyo",
            row_count: 1,
            coverage: { used: 1, total: 1, note: "Complete" },
          },
        },
      ],
    };
    return route.fulfill({
      contentType: "text/event-stream",
      body: `event: final\ndata: ${JSON.stringify(answer)}\n\n`,
    });
  });
  await page.goto("/reports");
  await page.getByRole("button", { name: "Copilot", exact: true }).click();
  const panel = page.getByRole("region", { name: "Copilot chat" });
  await panel.getByRole("button", { name: "Expand panel" }).click();
  await expect(panel.getByRole("button", { name: "Compact panel" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await panel.getByRole("button", { name: "Show inactive DSS records in Ogun." }).click();
  await panel.getByRole("button", { name: "Send" }).click();
  await expect(panel.getByText("Original answer", { exact: true })).toBeVisible();
  await panel.getByRole("button", { name: "Regenerate" }).click();
  await expect(panel.getByText("Replacement answer", { exact: true })).toBeVisible();
  await expect(panel.getByText("Original answer", { exact: true })).toHaveCount(0);
  expect(calls[1]).toMatchObject({ regenerate: true });
  await panel.getByRole("button", { name: "Inspect coordinates next." }).click();
  await expect(panel.getByLabel("Your question")).toHaveValue("Inspect coordinates next.");
  await panel.getByText("How was this calculated?").click();
  const [csv] = await Promise.all([
    page.waitForEvent("download"),
    panel.getByRole("button", { name: "Download results CSV" }).click(),
  ]);
  expect(csv.suggestedFilename()).toBe("ibedc-copilot-results.csv");
  await panel.getByRole("button", { name: "Reset chat" }).click();
  await expect(panel.getByText("Conversation cleared.")).toBeVisible();
  await expect(panel.getByText("Replacement answer", { exact: true })).toHaveCount(0);
});

test("loads the app shell, navigates with the palette, and toggles theme", async ({ page }) => {
  test.setTimeout(180_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.route("**/api/v1/filters/options**", async (route) => {
    const url = new URL(route.request().url());
    const region = url.searchParams.get("region");
    const hub = url.searchParams.get("business_hub_id");
    await route.fulfill({
      json: {
        states: ["OYO", "OGUN", "KWARA"],
        regions: ["REGION ALPHA", "REGION BETA"],
        business_hubs: region ? [{ id: "H-01", name: "Synthetic Hub" }] : [],
        feeders: hub ? [{ id: "F-01", name: "Synthetic Feeder" }] : [],
        statuses: ["active", "inactive"],
        conditions: ["good", "bad", "unknown"],
        voltage_levels: ["11kv", "other"],
        feeder_pillar_metering: ["metered", "unmetered", "unknown"],
      },
    });
  });
  await page.route("**/api/v1/kpis**", async (route) => {
    const coverage = {
      used: 9,
      eligible: 10,
      percent: 90,
      note: "9 of 10 synthetic records classified",
    };
    await route.fulfill({
      json: {
        total_dss_records: 10,
        status: { counts: { active: 7, inactive: 2, unknown: 1 }, coverage },
        condition: {
          counts: { good: 5, bad: 1, unknown: 4 },
          coverage: { ...coverage, used: 6, percent: 60 },
        },
        feeder_pillar_metering: { counts: { metered: 6, unmetered: 3, unknown: 1 }, coverage },
        voltage_level: {
          counts: { "11_kv": 8, "33_kv": 2 },
          coverage: { ...coverage, used: 10, percent: 100 },
        },
        recorded_transformer_rating: {
          total: "3.5",
          unit: "probable MVA - unit unconfirmed",
          coverage: { ...coverage, used: 8, percent: 80 },
        },
        filters: { states: ["OYO", "OGUN", "KWARA"] },
      },
    });
  });
  await page.route("**/api/v1/dashboard/breakdowns**", async (route) => {
    const row = {
      key: "OYO",
      label: "OYO",
      total: 10,
      active: 7,
      inactive: 2,
      unknown_status: 1,
      metered: 6,
      unmetered: 3,
      unknown_metering: 1,
    };
    await route.fulfill({
      json: {
        states: [row],
        regions: [{ ...row, key: "REGION ALPHA", label: "REGION ALPHA" }],
        feeders: [{ ...row, key: "F-01", label: "Synthetic Feeder" }],
        exact_ratings: [{ rating: "0.5", count: 6 }],
        rating_coverage: {
          used: 8,
          eligible: 10,
          percent: 80,
          note: "8 of 10 synthetic records have ratings",
        },
        filters: { states: ["OYO", "OGUN", "KWARA"] },
      },
    });
  });
  await page.route("**/api/v1/assets**", async (route) => {
    const url = new URL(route.request().url());
    const asset = {
      id: 1,
      asset_id: "SYN-001",
      dss_name: "Synthetic DSS",
      state: "OYO",
      region: "REGION ALPHA",
      business_hub_id: "H-01",
      business_hub_name: "Synthetic Hub",
      feeder_id: "F-01",
      feeder_name: "Synthetic Feeder",
      status: "active",
      condition: "good",
      feeder_pillar_metering: "metered",
      voltage_level: "11_kv",
      rating_mva_unconfirmed: "0.5",
      latitude: "7.4",
      longitude: "3.9",
    };
    if (url.pathname.endsWith("/rows/1")) {
      await route.fulfill({
        json: {
          ...asset,
          dss_address: "Synthetic fixture address",
          owner_site_label: "Synthetic site",
          feeder_band: "A",
          source_row: 2,
          ingest_batch_id: "00000000-0000-0000-0000-000000000001",
          data_quality_issues: [
            {
              rule_id: "synthetic_check",
              severity: "warning",
              field_name: "condition",
              detail: "Deliberately seeded synthetic test flag",
            },
          ],
        },
      });
      return;
    }
    await route.fulfill({ json: { rows: [asset], total: 1, page: 1, page_size: 50 } });
  });
  await page.route("**/api/v1/data-quality/summary**", async (route) => {
    await route.fulfill({
      json: { rules: [{ rule_id: "synthetic_check", severity: "warning", count: 1 }] },
    });
  });
  await page.route("**/api/v1/data-quality/issues**", async (route) => {
    await route.fulfill({
      json: {
        rows: [
          {
            id: 1,
            row_id: 1,
            asset_id: "SYN-001",
            dss_name: "Synthetic DSS",
            state: "OYO",
            region: "REGION ALPHA",
            source_row: 2,
            rule_id: "synthetic_check",
            severity: "warning",
            field_name: "condition",
            detail: "Deliberately seeded synthetic test flag",
          },
        ],
        total: 1,
        page: 1,
        page_size: 50,
      },
    });
  });
  await page.goto("/");

  await page.getByRole("link", { name: "Skip to main content" }).focus();
  await expect(page.getByRole("link", { name: "Skip to main content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#main-content")).toBeFocused();

  await expect(
    page.getByRole("heading", {
      level: 1,
      name: "Command Centre",
    }),
  ).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await page
    .context()
    .route("https://portal.test/portal/home/", (route) =>
      route.fulfill({ body: "Synthetic portal destination" }),
    );
  const gateway = page.getByRole("link", { name: /Open IBEDC ArcGIS Enterprise/ });
  await expect(gateway).toHaveAttribute("rel", "noopener noreferrer");
  const [portal] = await Promise.all([page.waitForEvent("popup"), gateway.click()]);
  await expect(portal).toHaveURL("https://portal.test/portal/home/");
  await portal.close();
  await expect(page.getByRole("article").filter({ hasText: "DSS records" }).first()).toBeVisible();

  const darkThemeAudit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(darkThemeAudit.violations).toEqual([]);

  await page.getByLabel("State").selectOption("OYO");
  await expect(page).toHaveURL(/state=OYO/);
  await page.getByLabel("Region", { exact: true }).selectOption("REGION ALPHA");
  await expect(page).toHaveURL(/region=REGION(?:\+|%20)ALPHA/);
  await page.getByLabel("Business Hub").selectOption("H-01");
  await expect(page).toHaveURL(/business_hub_id=H-01/);
  await page.getByLabel("Feeder", { exact: true }).selectOption("F-01");
  await expect(page).toHaveURL(/feeder_id=F-01/, { timeout: 30_000 });

  await page.keyboard.press("Control+k");
  await expect(page.getByRole("dialog", { name: "Command palette" })).toBeVisible();
  await page.getByRole("option", { name: /asset register/i }).click();
  await expect(page).toHaveURL(/\/assets\?/, { timeout: 30_000 });
  await expect(page).toHaveURL(/feeder_id=F-01/);
  await expect(page.getByRole("heading", { level: 1, name: "Asset Register" })).toBeVisible();

  const sortRequest = page.waitForRequest((request) => request.url().includes("sort_by=dss_name"));
  await page.getByRole("button", { name: "DSS name" }).click();
  await sortRequest;
  const assetRow = page.getByRole("button", { name: /SYN-001 Synthetic DSS/i });
  await assetRow.click();
  await expect(page.getByRole("dialog", { name: "Asset detail" })).toBeVisible();
  await expect(page.getByText("synthetic_check")).toBeVisible();
  await page.getByRole("button", { name: "Close detail drawer" }).click();
  await expect(assetRow).toBeFocused();

  await page.getByRole("link", { name: "Metering" }).click();
  await expect(
    page.getByRole("heading", { level: 1, name: "Metering & Infrastructure" }),
  ).toBeVisible({ timeout: 30_000 });
  await expect(
    page.getByRole("article").filter({ hasText: "Feeder pillars metered" }).first(),
  ).toBeVisible();

  await page.getByRole("link", { name: "Data Quality" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Data Quality" })).toBeVisible({
    timeout: 30_000,
  });
  await page.getByRole("link", { name: "SYN-001" }).click();
  await expect(page.getByRole("dialog", { name: "Asset detail" })).toBeVisible();
  await page.getByRole("button", { name: "Close detail drawer" }).click();

  await page.getByRole("button", { name: /switch to light theme/i }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page).toHaveTitle(/IBEDC/);
  const lightThemeAudit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(lightThemeAudit.violations).toEqual([]);
  const reducedDuration = await page
    .getByRole("link", { name: "Command Centre" })
    .evaluate((element) => Number.parseFloat(getComputedStyle(element).transitionDuration));
  expect(reducedDuration).toBeLessThanOrEqual(0.001);
});

test("loads coordinate coverage on the keyless map", async ({ page }) => {
  test.setTimeout(300_000);
  await page.route("**/api/v1/map/distance?**", (route) =>
    route.fulfill({ json: { distance_metres: 1250 } }),
  );
  await page.route("**/api/v1/map/nearby?**", (route) =>
    route.fulfill({ json: { total: 0, rows: [] } }),
  );
  await page.route("**/api/v1/map/assets.geojson?**", async (route) => {
    await route.fulfill({
      json: {
        type: "FeatureCollection",
        features: [],
        metadata: {
          total_matches: 2,
          mappable_matches: 0,
          excluded_invalid_coordinates: 2,
          viewport_matches: 0,
          returned_features: 0,
          truncated: false,
        },
      },
    });
  });
  await page.goto("/map", { timeout: 180_000 });
  await expect(page.getByRole("heading", { level: 1, name: "Network Map" })).toBeVisible({
    timeout: 180_000,
  });
  await expect(
    page.getByRole("application", { name: "Interactive map of the IBEDC V1 geographic scope" }),
  ).toBeVisible();
  await expect(page.getByText("DSS asset layer")).toBeVisible();
  await expect(page.getByText("0 of 2 matched records mappable")).toBeVisible({ timeout: 90_000 });
  await expect(page.locator("html")).toHaveCSS("--spacing", /^0?\.25rem$/);
  await expect(page.locator(".esri-view").first()).toHaveCSS("--esri-view-outline-offset", "-2px");
  await expect(page.getByRole("region", { name: "Shared data filters" })).toBeVisible();
  await expect(page.getByRole("list", { name: "DSS operating status legend" })).toBeVisible();
  await page.getByRole("checkbox", { name: "Show DSS assets" }).uncheck();
  await expect(page.getByText("0 in view · layer hidden")).toBeVisible();
  await expect(page.getByText("0 of 2 matched records mappable")).toBeVisible();
  const opacity = page.getByRole("slider", { name: "DSS layer opacity" });
  await opacity.press("ArrowLeft");
  await expect(opacity).toHaveAttribute("aria-valuetext", "95%");
  const map = page.getByRole("application", {
    name: "Interactive map of the IBEDC V1 geographic scope",
  });
  const bounds = await map.boundingBox();
  if (!bounds) throw new Error("Map has no rendered bounds");
  const centre = { x: bounds.width / 2, y: bounds.height / 2 };
  await page.getByRole("button", { name: "Measure distance" }).click();
  await map.click({ position: centre });
  await expect(page.getByText("Click the second point on the map.")).toBeVisible();
  await map.click({ position: { x: centre.x + 20, y: centre.y + 20 } });
  await expect(page.getByText("Straight-line distance · 1.25 km")).toBeVisible();
  await page.getByRole("button", { name: "Find nearby DSS" }).click();
  await map.click({ position: centre });
  await expect(page.getByText("Showing 0 of 0 nearby DSS records")).toBeVisible();
  await page.getByRole("button", { name: "Full-screen map" }).click();
  await expect(page.getByRole("button", { name: "Exit full screen" })).toBeVisible();
  await page.getByRole("button", { name: "Exit full screen" }).click();
  await expect(page.getByRole("button", { name: "Full-screen map" })).toBeVisible();
  const [snapshot] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download map snapshot" }).click(),
  ]);
  expect(snapshot.suggestedFilename()).toBe("ibedc-map.png");
  expect(await snapshot.failure()).toBeNull();
  const demo = page.getByRole("checkbox", { name: /Feeder routes and connectivity/ });
  await expect(demo).not.toBeChecked();
  await page.route("**/api/v1/map/demo-network.geojson", (route) =>
    route.fulfill({
      contentType: "application/geo+json",
      path: "../api/app/services/demo_network.geojson",
    }),
  );
  const demoRequest = page.waitForResponse("**/api/v1/map/demo-network.geojson");
  await demo.check();
  expect((await demoRequest).ok()).toBe(true);
  await expect(
    page.getByText("Dashed purple routes and pink branches are illustrative."),
  ).toBeVisible();
  await demo.uncheck();
  await expect(
    page.getByText("Dashed purple routes and pink branches are illustrative."),
  ).toHaveCount(0);
  await expect(page.getByText("Basemap key required")).toBeVisible();
  const mapAudit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(mapAudit.violations).toEqual([]);
  await page.getByRole("button", { name: "Use map snapshot in a report" }).click();
  await expect(page).toHaveURL(/\/reports/, { timeout: 45_000 });
  await expect(page.getByText("Map snapshot attached to this PDF.")).toBeVisible();
  await page.getByRole("button", { name: "Remove snapshot" }).click();
  await expect(page.getByText("Map snapshot attached to this PDF.")).toHaveCount(0);
});

test("zooms a DSS cluster, filters points, and opens the exact register link", async ({ page }) => {
  const hitDiagnostics: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "debug" && message.text().startsWith("[map-hit] ")) {
      hitDiagnostics.push(message.text());
    }
  });
  test.setTimeout(300_000);
  const coordinates = [
    (V1_MAP_EXTENT.xmin + V1_MAP_EXTENT.xmax) / 2,
    (V1_MAP_EXTENT.ymin + V1_MAP_EXTENT.ymax) / 2,
  ];
  const viewportWidths = new Map<string, number>();
  const exactBounds = new Map<string, { xmin: number; ymin: number; xmax: number; ymax: number }>();
  await page.route("**/api/v1/filters/options**", (route) =>
    route.fulfill({
      json: {
        states: ["OYO", "OGUN", "KWARA"],
        regions: [],
        business_hubs: [],
        feeders: [],
        statuses: ["active", "inactive"],
        conditions: [],
        voltage_levels: [],
        feeder_pillar_metering: [],
      },
    }),
  );
  await page.route("**/api/v1/map/assets.geojson?**", (route) => {
    const params = new URL(route.request().url()).searchParams;
    const state = params.get("state") ?? "";
    exactBounds.set(state, {
      xmin: Number(params.get("xmin")),
      ymin: Number(params.get("ymin")),
      xmax: Number(params.get("xmax")),
      ymax: Number(params.get("ymax")),
    });
    if (!viewportWidths.has(state)) {
      viewportWidths.set(state, Number(params.get("xmax")) - Number(params.get("xmin")));
    }
    const features = [1, 2].slice(0, state ? 1 : 2).map((id) => ({
      type: "Feature",
      id,
      geometry: { type: "Point", coordinates },
      properties: {
        row_id: id,
        asset_id: `SYN-${id}`,
        dss_name: `Synthetic DSS ${id}`,
        state: id === 1 ? "OYO" : "KWARA",
        region: "SYNTHETIC",
        status: "active",
        condition: "good",
        voltage_level: "11_kv",
        feeder_pillar_metering: "unknown",
      },
    }));
    return route.fulfill({
      json: {
        type: "FeatureCollection",
        features,
        metadata: {
          total_matches: features.length,
          mappable_matches: features.length,
          excluded_invalid_coordinates: 0,
          viewport_matches: features.length,
          returned_features: features.length,
          // Require a viewport reload after zoom so the test can wait for it before filtering.
          truncated: true,
        },
      },
    });
  });
  await page.goto("/map", { timeout: 180_000 });
  await expect(page.getByText("2 in view", { exact: true })).toBeVisible({ timeout: 90_000 });
  const map = page.getByRole("application", {
    name: "Interactive map of the IBEDC V1 geographic scope",
  });
  await map.scrollIntoViewIfNeeded();
  const bounds = await map.boundingBox();
  if (!bounds) throw new Error("Map has no rendered bounds");
  const center = { x: bounds.width / 2, y: bounds.height / 2 };
  await Promise.all([
    page.waitForRequest(
      (request) => {
        if (!request.url().includes("/map/assets.geojson?")) return false;
        const params = new URL(request.url()).searchParams;
        return (
          Number(params.get("xmax")) - Number(params.get("xmin")) < (viewportWidths.get("") ?? 0)
        );
      },
      { timeout: 30_000 },
    ),
    map.click({ position: center }),
  ]);
  await page.getByLabel("State", { exact: true }).selectOption("OYO");
  await expect(page).toHaveURL(/state=OYO/, { timeout: 30_000 });
  await expect(page.getByText("1 in view", { exact: true })).toBeVisible({ timeout: 30_000 });
  expect(viewportWidths.get("OYO")).toBeLessThan(viewportWidths.get("") ?? 0);
  const details = page.getByRole("complementary", { name: "DSS details" });
  const viewport = await map.boundingBox();
  const viewportBounds = exactBounds.get("OYO");
  if (!viewport || !viewportBounds) throw new Error("Missing the filtered map viewport");
  // The keyless fixture uses WGS84, so its exact viewport bounds project linearly.
  const { xmin, ymin, xmax, ymax } = viewportBounds;
  const marker = {
    x: ((coordinates[0] - xmin) / (xmax - xmin)) * viewport.width,
    y: ((ymax - coordinates[1]) / (ymax - ymin)) * viewport.height,
  };
  const heading = details.getByRole("heading", { name: "Synthetic DSS 1" });
  await map.evaluate((element) => {
    for (const type of [
      "pointerdown",
      "pointerup",
      "pointercancel",
      "lostpointercapture",
    ] as const) {
      element.addEventListener(
        type,
        (event) => {
          if (!(event instanceof PointerEvent)) return;
          const target = event.target;
          console.debug(
            "[map-hit] " +
              JSON.stringify({
                stage: event.type,
                time: Math.round(event.timeStamp),
                button: event.button,
                mapSurface:
                  target instanceof Element && Boolean(target.closest(".esri-view-surface")),
                targetTag: target instanceof Element ? target.tagName : undefined,
              }),
          );
        },
        { capture: true },
      );
    }
  });
  // The filtered feature count can update before Chromium draws the replacement layer.
  await expect(async () => {
    if (!(await heading.isVisible())) await map.click({ position: marker, timeout: 5_000 });
    await expect(heading).toBeVisible({ timeout: 1_000 });
  })
    .toPass({ timeout: 45_000, intervals: [1_000, 2_000] })
    .catch((error: unknown) => {
      console.info(hitDiagnostics.join("\n"));
      throw error;
    });
  await expect(details.getByRole("link", { name: "Open register record" })).toHaveAttribute(
    "href",
    /\/assets\?.*row=1/,
  );
  const { x, y } = marker;
  await page.getByRole("button", { name: "Select rectangle" }).click();
  await map.click({ position: { x: x - 25, y: y - 25 } });
  await map.click({ position: { x: x + 25, y: y + 25 } });
  await expect(page.getByText("1 loaded assets selected · 0 inactive")).toBeVisible();
});
