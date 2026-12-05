import { ArrowUpRight, Database, Gauge, Map, MessageSquare } from "lucide-react";
import Link from "next/link";
import { CommandCentre } from "@/components/dashboard/command-centre";
import { FilterBar } from "@/components/filters/filter-bar";

const previewLinks = [
  {
    href: "/map",
    label: "GIS network map",
    description: "Explore the map workspace, layers, and geographic controls.",
    icon: Map,
  },
  {
    href: "/assets",
    label: "Asset register",
    description: "See the workspace for browsing and filtering substation records.",
    icon: Database,
  },
  {
    href: "/copilot",
    label: "Data Copilot",
    description: "Explore the interface for asking questions and reviewing evidence.",
    icon: MessageSquare,
  },
];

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
      {process.env.NEXT_PUBLIC_PAGES_PREVIEW === "1" ? (
        <nav aria-label="Explore the preview" className="grid gap-4 lg:grid-cols-3">
          {previewLinks.map(({ href, label, description, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className="panel-surface group rounded-2xl border p-5 transition-colors hover:border-primary"
            >
              <div className="mb-5 flex items-center justify-between text-primary">
                <Icon aria-hidden="true" className="size-5" />
                <ArrowUpRight aria-hidden="true" className="size-4" />
              </div>
              <h2 className="text-lg font-semibold">{label}</h2>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">{description}</p>
            </Link>
          ))}
        </nav>
      ) : (
        <>
          <FilterBar />
          <CommandCentre />
        </>
      )}
    </div>
  );
}
