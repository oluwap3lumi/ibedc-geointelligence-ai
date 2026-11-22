import { AlertTriangle, Inbox, LoaderCircle, RefreshCw } from "lucide-react";

export function LoadingState({ label = "Loading workspace" }: { label?: string }) {
  return (
    <div role="status" aria-live="polite" className="space-y-5">
      <span className="sr-only">{label}</span>
      <div aria-hidden="true" className="h-8 w-64 animate-pulse rounded-lg bg-muted" />
      <div aria-hidden="true" className="grid gap-4 sm:grid-cols-3">
        {[0, 1, 2].map((item) => (
          <div
            key={item}
            className="h-32 animate-pulse rounded-2xl border border-border bg-card/50"
          />
        ))}
      </div>
      <div
        aria-hidden="true"
        className="grid min-h-72 place-items-center rounded-2xl border border-border bg-card/35"
      >
        <LoaderCircle aria-hidden="true" className="size-6 animate-spin text-primary" />
      </div>
    </div>
  );
}
export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="grid min-h-64 place-items-center rounded-2xl border border-dashed border-border bg-card/35 p-8 text-center">
      <div className="max-w-md">
        <Inbox aria-hidden="true" className="mx-auto size-8 text-primary" />
        <h2 className="mt-4 font-heading text-2xl font-semibold uppercase">{title}</h2>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">{description}</p>
      </div>
    </div>
  );
}
export function ErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <div
      role="alert"
      className="grid min-h-64 place-items-center rounded-2xl border border-danger/30 bg-danger/5 p-8 text-center"
    >
      <div className="max-w-md">
        <AlertTriangle aria-hidden="true" className="mx-auto size-8 text-danger" />
        <h2 className="mt-4 font-heading text-2xl font-semibold uppercase">
          Workspace unavailable
        </h2>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">
          The view could not be loaded. Your filters and source data were not changed.
        </p>
        <button
          type="button"
          onClick={onRetry}
          className="mt-5 inline-flex h-9 items-center gap-2 rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground"
        >
          <RefreshCw aria-hidden="true" className="size-4" /> Retry
        </button>
      </div>
    </div>
  );
}
