import { ReportWorkspace } from "@/components/reports/report-workspace";
export default function ReportsPage() {
  return (
    <div className="space-y-6">
      <header>
        <p className="technical-label text-primary">Governed outputs</p>
        <h1 className="mt-1 text-4xl font-semibold">Reports</h1>
        <p className="mt-2 max-w-2xl text-muted-foreground">
          Export filtered DSS summaries with the snapshot date and data coverage.
        </p>
      </header>
      <ReportWorkspace />
    </div>
  );
}
