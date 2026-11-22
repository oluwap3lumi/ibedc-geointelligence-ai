"use client";

import { Command } from "cmdk";
import { ArrowRight, Search, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useFilters } from "@/components/filters/filter-provider";
import { navigationItems } from "@/lib/navigation";

const questions = [
  "Compare asset status by region",
  "Show feeder pillar metering coverage",
  "Find records with invalid coordinates",
];

export function CommandMenu({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const router = useRouter();
  const { hrefWithFilters } = useFilters();
  const [query, setQuery] = useState("");
  const handleOpenChange = (nextOpen: boolean) => {
    if (!nextOpen) setQuery("");
    onOpenChange(nextOpen);
  };
  const navigate = (href: string) => {
    handleOpenChange(false);
    router.push(hrefWithFilters(href));
  };

  return (
    <Command.Dialog
      open={open}
      onOpenChange={handleOpenChange}
      label="Command palette"
      className="fixed inset-0 z-50"
    >
      <div className="absolute inset-0 bg-background/75 backdrop-blur-sm" aria-hidden="true" />
      <div className="panel-surface absolute top-[12vh] left-1/2 w-[calc(100%-2rem)] max-w-2xl -translate-x-1/2 overflow-hidden rounded-2xl border border-border shadow-2xl">
        <div className="flex items-center gap-3 border-b border-border px-4">
          <Search aria-hidden="true" className="size-4 text-muted-foreground" />
          <Command.Input
            autoFocus
            value={query}
            onValueChange={setQuery}
            placeholder="Navigate, search an asset, or ask a common question…"
            className="h-14 flex-1 bg-transparent text-sm outline-none placeholder:text-muted-foreground"
          />
          <kbd className="rounded border border-border bg-muted px-1.5 py-0.5 text-[0.65rem] text-muted-foreground">
            ESC
          </kbd>
        </div>
        <Command.List className="max-h-[24rem] overflow-y-auto p-2">
          <Command.Empty className="p-6 text-center text-sm text-muted-foreground">
            <button
              type="button"
              className="rounded-lg border border-border px-4 py-3 hover:bg-muted"
              onClick={() => navigate(`/assets?search=${encodeURIComponent(query)}`)}
            >
              Search the asset register for “{query}”
            </button>
          </Command.Empty>
          <Command.Group heading="Navigate" className="command-group">
            {navigationItems.map(({ href, label, icon: Icon }) => (
              <Command.Item
                key={href}
                value={label}
                onSelect={() => navigate(href)}
                className="command-item"
              >
                <Icon aria-hidden="true" className="size-4 text-primary" />
                <span>{label}</span>
                <ArrowRight aria-hidden="true" className="ml-auto size-3.5 text-muted-foreground" />
              </Command.Item>
            ))}
          </Command.Group>
          <Command.Separator className="my-2 h-px bg-border" />
          <Command.Group heading="Common questions" className="command-group">
            {questions.map((question) => (
              <Command.Item
                key={question}
                value={question}
                onSelect={() => navigate(`/copilot?prompt=${encodeURIComponent(question)}`)}
                className="command-item"
              >
                <Sparkles aria-hidden="true" className="size-4 text-accent" />
                <span>{question}</span>
              </Command.Item>
            ))}
          </Command.Group>
        </Command.List>
        <p className="border-t border-border px-4 py-2 text-[0.65rem] text-muted-foreground">
          Prepared actions open their workspace; live data arrives in later Phase 2 tasks.
        </p>
      </div>
    </Command.Dialog>
  );
}
