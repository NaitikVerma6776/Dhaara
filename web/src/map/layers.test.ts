import { describe, expect, it } from "vitest";
import type { Vertex } from "../types";
import { channelSegments, facilityMarkup, facilitySymbol, modifiedCells, toLatLng } from "./layers";

function vertex(partial: Partial<Vertex> & Pick<Vertex, "latitude" | "longitude" | "upstream_area_km2">): Vertex {
  return {
    row: 0,
    col: 0,
    elevation_m: 1,
    conditioned_elevation_m: 1,
    lift_m: 0,
    modified: false,
    distance_from_start_m: 0,
    ...partial,
  };
}

describe("path display geometry", () => {
  it("keeps GeoJSON longitude first and Leaflet latitude first", () => {
    expect(toLatLng(76.6, 31.7)).toEqual([31.7, 76.6]);
  });

  it("splits the drawn line where upstream area reaches 50 km²", () => {
    const vertices = [
      vertex({ latitude: 1, longitude: 10, upstream_area_km2: 1 }),
      vertex({ latitude: 2, longitude: 11, upstream_area_km2: 10 }),
      vertex({ latitude: 3, longitude: 12, upstream_area_km2: 60 }),
      vertex({ latitude: 4, longitude: 13, upstream_area_km2: 80 }),
    ];
    const segments = channelSegments(vertices);
    expect(segments.smaller).toEqual([
      [
        [1, 10],
        [2, 11],
        [3, 12],
      ],
    ]);
    expect(segments.larger).toEqual([
      [
        [3, 12],
        [4, 13],
      ],
    ]);
  });

  it("uses a different mark for each facility category and for a path connection", () => {
    expect(facilitySymbol("school")).toBe("school");
    expect(facilitySymbol("university")).toBe("college");
    expect(facilitySymbol("hospital")).toBe("hospital");
    expect(facilitySymbol("doctors")).toBe("clinic");
    const mapped = facilityMarkup("school", false, "facility-marker-node-1");
    const linked = facilityMarkup("school", true, "facility-marker-node-1");
    expect(mapped).toContain('data-connected="false"');
    expect(linked).toContain('data-connected="true"');
    expect(mapped).not.toBe(linked);
    expect(`${mapped} ${linked}`.toLowerCase()).not.toMatch(/safe|danger|warning|risk/);
  });

  it("collects only cells the service marked as modified", () => {
    const vertices = [
      vertex({ latitude: 1, longitude: 10, upstream_area_km2: 1, modified: false }),
      vertex({ latitude: 2, longitude: 11, upstream_area_km2: 1, modified: true }),
    ];
    expect(modifiedCells(vertices)).toEqual([[2, 11]]);
  });
});
