import { BarChart3 } from "lucide-react";
import { RoutePlaceholder } from "@/components/layout/route-placeholder";
export default function MeteringPage() {
  return (
    <RoutePlaceholder
      eyebrow="Infrastructure analytics"
      title="Metering"
      description="Analyse feeder pillar metering as recorded, with explicit denominators, consistency defects, and data coverage."
      icon={BarChart3}
      filters
    />
  );
}
