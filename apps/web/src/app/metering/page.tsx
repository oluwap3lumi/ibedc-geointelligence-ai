import { BarChart3 } from "lucide-react";
import { FilterBar } from "@/components/filters/filter-bar";
import { MeteringAnalytics } from "@/components/metering/metering-analytics";

export default function MeteringPage() {
  return (
    <div className="mx-auto max-w-[96rem]">
      <header className="mb-8 flex items-start gap-4">
        <span className="grid size-12 shrink-0 place-items-center rounded-2xl border border-primary/25 bg-primary/10 text-primary">
          <BarChart3 aria-hidden="true" className="size-5" />
        </span>
        <div>
          <p className="technical-label text-primary">Infrastructure analytics</p>
          <h1 className="mt-1 font-heading text-4xl font-semibold tracking-tight uppercase sm:text-5xl">
            Metering & Infrastructure
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Feeder-pillar metering, recorded transformer ratings, and high-side voltage with
            explicit coverage and interpretation guardrails.
          </p>
        </div>
      </header>
      <FilterBar />
      <MeteringAnalytics />
    </div>
  );
}
