import { ShieldCheck } from "lucide-react";
import { DataQualityWorkspace } from "@/components/data-quality/data-quality-workspace";
import { FilterBar } from "@/components/filters/filter-bar";

export default function DataQualityPage() {
  return (
    <div className="mx-auto max-w-[96rem]">
      <header className="mb-8 flex items-start gap-4">
        <span className="grid size-12 shrink-0 place-items-center rounded-2xl border border-primary/25 bg-primary/10 text-primary">
          <ShieldCheck aria-hidden="true" className="size-5" />
        </span>
        <div>
          <p className="technical-label text-primary">Validation controls</p>
          <h1 className="mt-1 font-heading text-4xl font-semibold tracking-tight uppercase sm:text-5xl">
            Data Quality
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Filter-aware named validation checks with exact links to traced register rows. Issues
            never remove source records.
          </p>
        </div>
      </header>
      <FilterBar />
      <DataQualityWorkspace />
    </div>
  );
}
