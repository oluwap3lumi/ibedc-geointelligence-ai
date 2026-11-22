import { ShieldCheck } from "lucide-react";
import { RoutePlaceholder } from "@/components/layout/route-placeholder";
export default function DataQualityPage() {
  return (
    <RoutePlaceholder
      eyebrow="Validation controls"
      title="Data Quality"
      description="Review named quality checks, coverage limitations, classification conflicts, and records excluded from mapping."
      icon={ShieldCheck}
    />
  );
}
