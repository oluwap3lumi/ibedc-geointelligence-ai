import type { NextConfig } from "next";

const pagesPreview = process.env.NEXT_PUBLIC_PAGES_PREVIEW === "1";

const nextConfig: NextConfig = {
  output: pagesPreview ? "export" : "standalone",
  ...(pagesPreview && { basePath: process.env.PAGES_BASE_PATH ?? "", trailingSlash: true }),
  poweredByHeader: false,
  headers: pagesPreview
    ? undefined
    : () => {
        return [
          {
            source: "/:path*",
            headers: [
              { key: "X-Content-Type-Options", value: "nosniff" },
              { key: "X-Frame-Options", value: "DENY" },
              { key: "Referrer-Policy", value: "same-origin" },
              { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
              {
                key: "Content-Security-Policy",
                value:
                  "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'",
              },
            ],
          },
        ];
      },
  turbopack: {
    rules: {
      "globals.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
