import type { LucideIcon } from "lucide-react";
import { FilterBar } from "@/components/filters/filter-bar";
import { EmptyState } from "@/components/states/view-states";

export function RoutePlaceholder({
  eyebrow,
  title,
  description,
  icon: Icon,
  filters = false,
}: {
  eyebrow: string;
  title: string;
  description: string;
  icon: LucideIcon;
  filters?: boolean;
}) {
  return (
    <div className="mx-auto max-w-[96rem]">
      <header className="mb-8 flex items-start gap-4">
        <span className="grid size-12 shrink-0 place-items-center rounded-2xl border border-primary/25 bg-primary/10 text-primary">
          <Icon aria-hidden="true" className="size-5" />
        </span>
        <div>
          <p className="technical-label text-primary">{eyebrow}</p>
          <h1 className="mt-1 font-heading text-4xl font-semibold tracking-tight uppercase sm:text-5xl">
            {title}
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">{description}</p>
        </div>
      </header>
      {filters && <FilterBar />}
      <EmptyState
        title="Workspace ready"
        description="The governed application route and its accessible states are established. Data-backed controls arrive in the next focused Phase 2 task."
      />
    </div>
  );
}
