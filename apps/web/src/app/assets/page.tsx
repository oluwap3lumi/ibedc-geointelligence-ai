import { RadioTower } from "lucide-react";
import { AssetRegister } from "@/components/assets/asset-register";
import { FilterBar } from "@/components/filters/filter-bar";

export default function AssetsPage() {
  return (
    <div className="mx-auto max-w-[96rem]">
      <header className="mb-8 flex items-start gap-4">
        <span className="grid size-12 shrink-0 place-items-center rounded-2xl border border-primary/25 bg-primary/10 text-primary">
          <RadioTower aria-hidden="true" className="size-5" />
        </span>
        <div>
          <p className="technical-label text-primary">Technical register</p>
          <h1 className="mt-1 font-heading text-4xl font-semibold tracking-tight uppercase sm:text-5xl">
            Asset Register
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Search and inspect uniquely traced DSS source records. Duplicate asset IDs remain
            separate register rows.
          </p>
        </div>
      </header>
      <FilterBar />
      <AssetRegister />
    </div>
  );
}
