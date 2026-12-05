"use client";

import { ExternalLink, Menu, PanelLeftClose, PanelLeftOpen, Search } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { type ReactNode, useEffect, useState, useSyncExternalStore } from "react";
import { useFilters } from "@/components/filters/filter-provider";
import { CopilotPanel } from "@/components/copilot/copilot-panel";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { getPageLabel, navigationItems } from "@/lib/navigation";
import { cn } from "@/lib/utils";
import { CommandMenu } from "./command-menu";

const sidebarKey = "ibedc-sidebar-collapsed";
const sidebarEvent = "ibedc-sidebar-change";

function subscribeToSidebar(onChange: () => void) {
  window.addEventListener(sidebarEvent, onChange);
  return () => window.removeEventListener(sidebarEvent, onChange);
}

function getSidebarSnapshot() {
  return localStorage.getItem(sidebarKey) === "true";
}

export function AppShell({
  children,
  enterpriseUrl,
  pagesPreview = false,
}: {
  children: ReactNode;
  enterpriseUrl?: string;
  pagesPreview?: boolean;
}) {
  const pathname = usePathname();
  const { hrefWithFilters } = useFilters();
  const collapsed = useSyncExternalStore(subscribeToSidebar, getSidebarSnapshot, () => false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMobileOpen(false);
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((value) => !value);
      }
    };
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  const toggleSidebar = () => {
    localStorage.setItem(sidebarKey, String(!collapsed));
    window.dispatchEvent(new Event(sidebarEvent));
  };

  return (
    <div
      className="min-h-svh lg:grid"
      style={{ gridTemplateColumns: collapsed ? "5rem 1fr" : "17rem 1fr" }}
    >
      <a
        href="#main-content"
        className="fixed top-2 left-2 z-[60] -translate-y-20 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground focus:translate-y-0"
      >
        Skip to main content
      </a>
      {mobileOpen && (
        <button
          className="fixed inset-0 z-30 bg-background/70 backdrop-blur-sm lg:hidden"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      )}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-68 -translate-x-full flex-col border-r border-sidebar-border bg-sidebar text-sidebar-foreground transition-[transform,width] duration-200 lg:sticky lg:top-0 lg:h-svh lg:translate-x-0",
          mobileOpen && "translate-x-0",
          collapsed && "lg:w-20",
        )}
      >
        <div className="flex h-18 items-center gap-3 border-b border-sidebar-border px-4">
          <div className="grid size-10 shrink-0 place-items-center rounded-xl border border-primary/30 bg-primary/12 font-heading text-xl font-bold text-primary">
            IG
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <p className="truncate font-heading text-base font-semibold tracking-wide uppercase">
                GeoIntelligence
              </p>
              <p className="truncate text-[0.6rem] tracking-[0.14em] text-muted-foreground uppercase">
                Command centre
              </p>
            </div>
          )}
        </div>
        <nav aria-label="Primary navigation" className="flex-1 space-y-1 overflow-y-auto p-3">
          {navigationItems.map(({ href, label, icon: Icon }) => {
            const active = href === "/" ? pathname === href : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={hrefWithFilters(href)}
                title={collapsed ? label : undefined}
                aria-current={active ? "page" : undefined}
                onNavigate={() => setMobileOpen(false)}
                className={cn(
                  "flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-sidebar-ring focus-visible:outline-none",
                  active
                    ? "bg-sidebar-primary text-sidebar-primary-foreground shadow-lg shadow-primary/15"
                    : "text-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
                  collapsed && "lg:justify-center lg:px-0",
                )}
              >
                <Icon aria-hidden="true" className="size-4.5 shrink-0" />
                {!collapsed && <span>{label}</span>}
              </Link>
            );
          })}
          {enterpriseUrl ? (
            <a
              href={enterpriseUrl}
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Open IBEDC ArcGIS Enterprise (opens in a new tab)"
              title="Open IBEDC ArcGIS Enterprise"
              className={cn(
                "flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-medium text-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
                collapsed && "lg:justify-center lg:px-0",
              )}
            >
              <ExternalLink aria-hidden="true" className="size-4.5 shrink-0" />
              {!collapsed && <span>Open IBEDC ArcGIS Enterprise</span>}
            </a>
          ) : null}
        </nav>
        <div className="border-t border-sidebar-border p-3">
          <button
            type="button"
            onClick={toggleSidebar}
            className="hidden min-h-10 w-full items-center justify-center gap-2 rounded-lg text-xs text-muted-foreground hover:bg-sidebar-accent hover:text-foreground lg:flex"
          >
            {collapsed ? (
              <PanelLeftOpen aria-hidden="true" className="size-4" />
            ) : (
              <PanelLeftClose aria-hidden="true" className="size-4" />
            )}
            {!collapsed && "Collapse sidebar"}
          </button>
          {!collapsed && (
            <p className="mt-2 text-center text-[0.6rem] tracking-wider text-muted-foreground uppercase">
              Snapshot · 30 Oct 2026
            </p>
          )}
        </div>
      </aside>
      <div className="min-w-0">
        <header className="sticky top-0 z-20 flex h-18 items-center gap-3 border-b border-border bg-background/85 px-4 backdrop-blur-xl sm:px-6">
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            aria-label="Open navigation"
            onClick={() => setMobileOpen(true)}
          >
            <Menu />
          </Button>
          <div className="min-w-0 flex-1">
            <p className="technical-label truncate text-muted-foreground">IBEDC / Workspace</p>
            <p className="truncate font-heading text-lg font-semibold uppercase">
              {getPageLabel(pathname)}
            </p>
          </div>
          <button
            type="button"
            onClick={() => setPaletteOpen(true)}
            className="hidden h-9 min-w-56 items-center gap-2 rounded-lg border border-input bg-card/60 px-3 text-left text-xs text-muted-foreground hover:border-primary/40 sm:flex"
          >
            <Search aria-hidden="true" className="size-3.5" />
            <span className="flex-1">Search or run a command</span>
            <kbd className="rounded border border-border bg-muted px-1.5 py-0.5 text-[0.62rem]">
              Ctrl K
            </kbd>
          </button>
          <Button
            variant="ghost"
            size="icon"
            className="sm:hidden"
            aria-label="Open command palette"
            onClick={() => setPaletteOpen(true)}
          >
            <Search />
          </Button>
          <ThemeToggle />
          {!pagesPreview && (
            <Link href="/sign-in" className="text-sm font-semibold text-primary hover:underline">
              Session
            </Link>
          )}
        </header>
        <main
          id="main-content"
          tabIndex={-1}
          className="min-h-[calc(100svh-4.5rem)] p-4 sm:p-6 lg:p-8"
        >
          {pagesPreview && (
            <p className="mb-5 rounded-xl border border-border bg-card px-4 py-3 text-sm text-muted-foreground">
              <strong className="text-foreground">Public interface preview.</strong> Live asset
              data, reports, sign-in and Copilot require the private deployment.
            </p>
          )}
          {children}
          <CopilotPanel embedded={pathname === "/copilot"} />
        </main>
      </div>
      <CommandMenu open={paletteOpen} onOpenChange={setPaletteOpen} />
    </div>
  );
}
