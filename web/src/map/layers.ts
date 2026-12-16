import type { LatLngTuple, Vertex } from "../types";

export type FacilitySymbol = "school" | "college" | "hospital" | "clinic";

const SYMBOL_COLOR: Record<FacilitySymbol, string> = {
  school: "#1f4e5f",
  college: "#245c43",
  hospital: "#163e2e",
  clinic: "#8a5a2a",
};

export function facilitySymbol(amenity: string): FacilitySymbol {
  if (amenity === "school") return "school";
  if (amenity === "college" || amenity === "university") return "college";
  if (amenity === "hospital") return "hospital";
  return "clinic";
}

export function facilityMarkup(amenity: string, connected: boolean, testId?: string, size = 16): string {
  const symbol = facilitySymbol(amenity);
  const color = SYMBOL_COLOR[symbol];
  const fill = connected ? color : "#f7f8f2";
  const weight = connected ? 2.2 : 1.4;
  const plus = connected ? "#f7f8f2" : color;
  let shape = "";
  if (symbol === "school") {
    shape = `<rect x="2.5" y="2.5" width="11" height="11" rx="1" fill="${fill}" stroke="${color}" stroke-width="${weight}"/>`;
  } else if (symbol === "college") {
    shape = `<polygon points="8,1.5 14.5,8 8,14.5 1.5,8" fill="${fill}" stroke="${color}" stroke-width="${weight}"/>`;
  } else if (symbol === "hospital") {
    shape = `<rect x="2.5" y="2.5" width="11" height="11" rx="1" fill="${fill}" stroke="${color}" stroke-width="${weight}"/><path d="M8 4.5 v7 M4.5 8 h7" stroke="${plus}" stroke-width="1.6" stroke-linecap="square"/>`;
  } else {
    shape = `<circle cx="8" cy="8" r="5.5" fill="${fill}" stroke="${color}" stroke-width="${weight}"/>`;
  }
  const amenityAttr = /^[a-z_]+$/.test(amenity) ? amenity : "other";
  const marker = testId
    ? ` data-testid="${testId}" data-connected="${connected ? "true" : "false"}" data-amenity="${amenityAttr}"`
    : "";
  return `<span class="facility-glyph"${marker}><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="${size}" height="${size}" aria-hidden="true">${shape}</svg></span>`;
}

/** Leaflet order is latitude, longitude. GeoJSON order is longitude, latitude. */
export function toLatLng(longitude: number, latitude: number): LatLngTuple {
  return [latitude, longitude];
}

export function modifiedCells(vertices: Vertex[]): LatLngTuple[] {
  return vertices.filter((vertex) => vertex.modified).map((vertex) => toLatLng(vertex.longitude, vertex.latitude));
}

const LARGE_CHANNEL_KM2 = 50;

export function channelSegments(vertices: Vertex[]): { smaller: LatLngTuple[][]; larger: LatLngTuple[][] } {
  const smaller: LatLngTuple[][] = [];
  const larger: LatLngTuple[][] = [];
  if (vertices.length < 2) return { smaller, larger };

  let current: LatLngTuple[] = [toLatLng(vertices[0].longitude, vertices[0].latitude)];
  let currentLarge = vertices[0].upstream_area_km2 >= LARGE_CHANNEL_KM2;

  for (let index = 1; index < vertices.length; index += 1) {
    const vertex = vertices[index];
    const large = vertex.upstream_area_km2 >= LARGE_CHANNEL_KM2;
    const point = toLatLng(vertex.longitude, vertex.latitude);
    if (large !== currentLarge) {
      current.push(point);
      (currentLarge ? larger : smaller).push(current);
      current = [point];
      currentLarge = large;
    } else {
      current.push(point);
    }
  }
  (currentLarge ? larger : smaller).push(current);
  return { smaller, larger };
}
