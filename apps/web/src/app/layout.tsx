import type { Metadata } from "next";
import { Barlow_Condensed, IBM_Plex_Sans } from "next/font/google";
import { Suspense } from "react";

import { FilterProvider } from "@/components/filters/filter-provider";
import { AppShell } from "@/components/layout/app-shell";
import { LoadingState } from "@/components/states/view-states";
import { AppQueryProvider } from "@/components/query-provider";
import { ThemeProvider } from "@/components/theme-provider";
import { getEnterpriseGatewayUrl } from "@/lib/arcgis-enterprise";

import "./globals.css";

const ibmPlexSans = IBM_Plex_Sans({
  subsets: ["latin"],
  variable: "--font-ibm-plex-sans",
  display: "swap",
});

const barlowCondensed = Barlow_Condensed({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-barlow-condensed",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "IBEDC GeoIntelligence AI",
    template: "%s · IBEDC GeoIntelligence AI",
  },
  description: "Enterprise utility intelligence for governed IBEDC asset data.",
};

const themeScript = `
try {
  const theme = localStorage.getItem("ibedc-theme") || "dark";
  document.documentElement.classList.toggle("dark", theme === "dark");
  document.documentElement.dataset.theme = theme;
} catch (_) {
  document.documentElement.classList.add("dark");
  document.documentElement.dataset.theme = "dark";
}`;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en-NG"
      className={`dark ${ibmPlexSans.variable} ${barlowCondensed.variable}`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <ThemeProvider>
          <Suspense
            fallback={
              <main className="p-8">
                <LoadingState />
              </main>
            }
          >
            <FilterProvider>
              <AppQueryProvider>
                <AppShell
                  enterpriseUrl={getEnterpriseGatewayUrl(process.env.ARCGIS_ENTERPRISE_URL)}
                  pagesPreview={process.env.NEXT_PUBLIC_PAGES_PREVIEW === "1"}
                >
                  {children}
                </AppShell>
              </AppQueryProvider>
            </FilterProvider>
          </Suspense>
        </ThemeProvider>
      </body>
    </html>
  );
}
