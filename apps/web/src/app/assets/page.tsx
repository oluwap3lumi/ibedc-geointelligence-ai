import { RadioTower } from "lucide-react";
import { RoutePlaceholder } from "@/components/layout/route-placeholder";
export default function AssetsPage() {
  return (
    <RoutePlaceholder
      eyebrow="Technical register"
      title="Asset Register"
      description="Search, filter, and inspect traceable DSS records while preserving source-row and ingest-batch evidence."
      icon={RadioTower}
      filters
    />
  );
}
