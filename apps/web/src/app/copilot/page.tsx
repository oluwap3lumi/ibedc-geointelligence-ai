import { Bot } from "lucide-react";
import { RoutePlaceholder } from "@/components/layout/route-placeholder";
export default function CopilotPage() {
  return (
    <RoutePlaceholder
      eyebrow="Evidence-first assistant"
      title="AI Data Copilot"
      description="The future Copilot will answer only through six governed read-only tools and expose evidence for every data answer."
      icon={Bot}
    />
  );
}
