declare namespace GeoJSON {
  type Position = [number, number] | [number, number, number];

  interface Point {
    type: "Point";
    coordinates: Position;
  }

  interface Feature<G> {
    type: "Feature";
    id?: string | number;
    geometry: G;
    properties: Record<string, unknown> | null;
  }

  interface FeatureCollection<G> {
    type: "FeatureCollection";
    features: Array<Feature<G>>;
  }
}
