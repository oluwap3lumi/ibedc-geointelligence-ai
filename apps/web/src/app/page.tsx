import { ArrowUpRight, DatabaseZap, MapPinned, ShieldCheck } from "lucide-react";

import { Reveal } from "@/components/motion/reveal";
import { ThemeToggle } from "@/components/theme-toggle";

const foundationSignals = [
  {
    label: "Register",
    value: "22,502",
    detail: "source records reconciled",
    icon: DatabaseZap,
  },
  {
    label: "V1 scope",
    value: "83.21%",
    detail: "Oyo · Ogun · Kwara",
    icon: MapPinned,
  },
  {
    label: "Governance",
    value: "Read-only",
    detail: "traceable analytical access",
    icon: ShieldCheck,
  },
] as const;

export default function Home() {
  return (
    <main className="relative min-h-svh overflow-hidden px-5 py-5 text-foreground sm:px-8 sm:py-8 lg:px-12">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute top-[-18rem] left-[-12rem] size-[36rem] rounded-full bg-primary/10 blur-[120px]" />
        <div className="absolute right-[-10rem] bottom-[-20rem] size-[38rem] rounded-full bg-accent/8 blur-[140px]" />
      </div>

      <div className="relative mx-auto flex min-h-[calc(100svh-2.5rem)] w-full max-w-[90rem] flex-col sm:min-h-[calc(100svh-4rem)]">
        <header className="flex items-center justify-between gap-4 border-b border-border/70 pb-5">
          <div className="flex items-center gap-3">
            <div className="grid size-10 place-items-center rounded-xl border border-primary/30 bg-primary/12 shadow-[inset_0_0_18px_oklch(0.68_0.17_250_/_0.12)]">
              <span className="font-heading text-xl font-bold tracking-tight text-primary">IG</span>
            </div>
            <div>
              <p className="font-heading text-lg leading-none font-semibold tracking-wide uppercase">
                IBEDC GeoIntelligence
              </p>
              <p className="mt-1 text-[0.68rem] tracking-[0.14em] text-muted-foreground uppercase">
                Utility intelligence command centre
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden items-center gap-2 rounded-full border border-success/25 bg-success/10 px-3 py-1.5 text-xs font-medium text-success sm:flex">
              <span className="size-1.5 rounded-full bg-success shadow-[0_0_10px_var(--success)]" />
              Data foundation verified
            </span>
            <ThemeToggle />
          </div>
        </header>

        <div className="grid flex-1 items-center gap-10 py-12 lg:grid-cols-[1.12fr_0.88fr] lg:gap-16 lg:py-16">
          <Reveal>
            <section aria-labelledby="command-centre-heading" className="max-w-4xl">
              <p className="technical-label mb-5 flex items-center gap-3 text-primary">
                <span className="h-px w-9 bg-primary" />
                Phase 2 · Command centre systems online
              </p>
              <h1
                id="command-centre-heading"
                className="max-w-4xl font-heading text-5xl leading-[0.92] font-semibold tracking-[-0.025em] text-balance uppercase sm:text-7xl lg:text-[5.75rem]"
              >
                See the network. <span className="block text-primary">Know the evidence.</span>
              </h1>
              <p className="mt-7 max-w-2xl text-base leading-7 text-muted-foreground sm:text-lg sm:leading-8">
                A governed intelligence surface for distribution assets, operational hierarchy, data
                quality, and geographic decision-making across the IBEDC network.
              </p>

              <div className="mt-9 flex flex-wrap items-center gap-4">
                <span className="inline-flex h-11 items-center gap-2 rounded-lg bg-primary px-5 text-sm font-semibold text-primary-foreground shadow-[0_12px_30px_-14px_var(--primary)]">
                  Executive workspace
                  <ArrowUpRight aria-hidden="true" className="size-4" />
                </span>
                <span className="text-xs leading-5 text-muted-foreground">
                  Snapshot: 30 October 2026
                  <span className="block">Coverage is shown wherever data is partial.</span>
                </span>
              </div>
            </section>
          </Reveal>

          <Reveal delay={0.08}>
            <aside
              aria-label="Verified data foundation"
              className="panel-surface relative overflow-hidden rounded-3xl border border-border/75 p-3"
            >
              <div aria-hidden="true" className="absolute inset-x-10 top-0 h-px bg-primary/80" />
              <div className="rounded-[calc(var(--radius)*2)] border border-border/65 bg-background/35 p-5 sm:p-7">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="technical-label text-muted-foreground">Foundation telemetry</p>
                    <h2 className="mt-2 font-heading text-3xl font-semibold tracking-tight uppercase">
                      Trusted by construction
                    </h2>
                  </div>
                  <span className="rounded-md border border-accent/30 bg-accent/10 px-2 py-1 text-[0.65rem] font-semibold tracking-wider text-accent uppercase">
                    v0.1.0
                  </span>
                </div>

                <dl className="mt-7 space-y-3">
                  {foundationSignals.map(({ label, value, detail, icon: Icon }, index) => (
                    <div
                      key={label}
                      className="group grid grid-cols-[auto_1fr_auto] items-center gap-4 rounded-2xl border border-border/60 bg-card/55 p-4 transition-[border-color,background-color,transform] duration-200 hover:-translate-y-0.5 hover:border-primary/35 hover:bg-card/80"
                    >
                      <span className="grid size-10 place-items-center rounded-xl bg-secondary text-primary">
                        <Icon aria-hidden="true" className="size-5" />
                      </span>
                      <div>
                        <dt className="technical-label text-muted-foreground">{label}</dt>
                        <dd className="mt-1 text-sm text-foreground/80">{detail}</dd>
                      </div>
                      <dd className="font-heading text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
                        {value}
                      </dd>
                      <span
                        aria-hidden="true"
                        className="col-span-3 h-px origin-left scale-x-0 bg-gradient-to-r from-primary/70 to-transparent transition-transform duration-300 group-hover:scale-x-100"
                        style={{ transitionDelay: `${index * 25}ms` }}
                      />
                    </div>
                  ))}
                </dl>

                <div className="mt-5 flex items-center justify-between border-t border-border/70 pt-5 text-xs text-muted-foreground">
                  <span>Raw source preserved</span>
                  <span>Evidence attached</span>
                  <span>No write paths</span>
                </div>
              </div>
            </aside>
          </Reveal>
        </div>

        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-border/70 pt-5 text-[0.68rem] tracking-[0.08em] text-muted-foreground uppercase">
          <span>Premium utility intelligence · governed analytics</span>
          <span>Oyo · Ogun · Kwara</span>
        </footer>
      </div>
    </main>
  );
}
