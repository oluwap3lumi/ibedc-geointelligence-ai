import { Gauge } from "lucide-react";
import { RoutePlaceholder } from "@/components/layout/route-placeholder";
export default function Home() {
  return (
    <RoutePlaceholder
      eyebrow="Executive intelligence"
      title="Command Centre"
      description="A governed view of network assets, operational performance, metering, and data quality across Oyo, Ogun, and Kwara."
      icon={Gauge}
      filters
    />
  );
}
