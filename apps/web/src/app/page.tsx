import { Gauge } from "lucide-react";
import { CommandCentre } from "@/components/dashboard/command-centre";
import { FilterBar } from "@/components/filters/filter-bar";
export default function Home() {
  return (
    <div className="mx-auto max-w-[96rem]">
      <header className="mb-8 flex items-start gap-4">
        <span className="grid size-12 shrink-0 place-items-center rounded-2xl border border-primary/25 bg-primary/10 text-primary">
          <Gauge aria-hidden="true" className="size-5" />
        </span>
        <div>
          <p className="technical-label text-primary">Executive intelligence</p>
          <h1 className="mt-1 font-heading text-4xl font-semibold tracking-tight uppercase sm:text-5xl">
            Command Centre
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            A governed view of network assets, operational performance, metering, and data quality
            across Oyo, Ogun, and Kwara.
          </p>
        </div>
      </header>
      <FilterBar />
      <CommandCentre />
    </div>
  );
}
