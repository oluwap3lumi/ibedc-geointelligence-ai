import type { MapDataSource } from "@/lib/map-data-source";

/**
 * Future authenticated FeatureServer adapter. Implementations must enforce the approved
 * operational scope, preserve coverage semantics and honor cancellation.
 */
export interface ArcGISAdapter extends MapDataSource {
  readonly kind: "feature-layer";
}

/** Accept a plain HTTPS portal URL without credentials, query parameters or fragments. */
export function getEnterpriseGatewayUrl(value: string | undefined): string | undefined {
  if (!value?.trim()) return undefined;
  try {
    const url = new URL(value.trim());
    if (url.protocol === "https:" && !url.username && !url.password && !url.search && !url.hash) {
      return url.href;
    }
  } catch {
    return undefined;
  }
}
