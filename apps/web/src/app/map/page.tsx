import { Map } from "lucide-react";
import { RoutePlaceholder } from "@/components/layout/route-placeholder";
export default function MapPage() {
  return (
    <RoutePlaceholder
      eyebrow="Geographic intelligence"
      title="Network Map"
      description="The map workspace will plot only validated workbook coordinates and will clearly distinguish any future demonstration overlays."
      icon={Map}
    />
  );
}
