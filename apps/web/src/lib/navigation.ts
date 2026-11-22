import { BarChart3, Bot, FileText, Gauge, Map, RadioTower, ShieldCheck } from "lucide-react";

export const navigationItems = [
  { href: "/", label: "Command Centre", icon: Gauge },
  { href: "/map", label: "Network Map", icon: Map },
  { href: "/assets", label: "Asset Register", icon: RadioTower },
  { href: "/data-quality", label: "Data Quality", icon: ShieldCheck },
  { href: "/metering", label: "Metering", icon: BarChart3 },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/copilot", label: "AI Copilot", icon: Bot },
] as const;

export function getPageLabel(pathname: string): string {
  return (
    navigationItems.find(({ href }) =>
      href === "/" ? pathname === href : pathname.startsWith(href),
    )?.label ?? "Workspace"
  );
}
