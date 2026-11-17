export default function Home() {
  return (
    <main className="relative flex min-h-svh items-center justify-center overflow-hidden bg-background px-6 py-16 text-foreground">
      <div
        aria-hidden="true"
        className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,oklch(0.55_0.18_255_/_0.18),transparent_42%),radial-gradient(circle_at_bottom_right,oklch(0.65_0.14_190_/_0.12),transparent_38%)]"
      />
      <section className="relative w-full max-w-5xl rounded-3xl border border-border/70 bg-card/80 p-8 shadow-2xl shadow-black/30 backdrop-blur md:p-12">
        <div className="mb-12 flex flex-wrap items-center justify-between gap-4">
          <p className="text-sm font-semibold tracking-[0.18em] text-primary uppercase">
            IBEDC GeoIntelligence AI
          </p>
          <span className="rounded-full border border-border bg-muted/60 px-3 py-1 text-xs text-muted-foreground">
            Phase 0 · Foundation
          </span>
        </div>

        <div className="max-w-3xl">
          <p className="mb-4 text-sm font-medium text-primary">Command centre foundation</p>
          <h1 className="text-4xl font-semibold tracking-tight text-balance md:text-6xl">
            Trusted utility intelligence starts with governed data.
          </h1>
          <p className="mt-6 max-w-2xl text-base leading-7 text-muted-foreground md:text-lg">
            The application shell is ready. Dashboard, geographic intelligence, and the
            evidence-backed copilot will be delivered phase by phase after the data foundation is
            approved.
          </p>
        </div>

        <dl className="mt-12 grid gap-4 md:grid-cols-3">
          {[
            ["API", "Typed health service ready"],
            ["Data", "Private workbook protected"],
            ["Web", "Strict application scaffold ready"],
          ].map(([label, detail]) => (
            <div key={label} className="rounded-2xl border border-border/70 bg-muted/30 p-5">
              <dt className="text-xs font-semibold tracking-widest text-primary uppercase">
                {label}
              </dt>
              <dd className="mt-2 text-sm text-muted-foreground">{detail}</dd>
            </div>
          ))}
        </dl>

        <p className="mt-10 text-xs text-muted-foreground">
          Real asset data remains private and is not exposed by this placeholder.
        </p>
      </section>
    </main>
  );
}
