import { FileText } from "lucide-react";
import { RoutePlaceholder } from "@/components/layout/route-placeholder";
export default function ReportsPage() {
  return (
    <RoutePlaceholder
      eyebrow="Governed outputs"
      title="Reports"
      description="Report generation remains read-only and will carry snapshot dates, applied filters, row counts, and coverage caveats."
      icon={FileText}
    />
  );
}
