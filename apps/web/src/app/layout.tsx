import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "IBEDC GeoIntelligence AI",
  description: "Enterprise utility intelligence for governed IBEDC asset data.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="dark">
      <body>{children}</body>
    </html>
  );
}
