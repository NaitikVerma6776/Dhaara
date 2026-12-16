import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { TraceResponse } from "../types";
import { SURFACE_ELEVATION_NOTE } from "./ElevationProfile";
import { NO_WATERWAY_JOIN, OUTLET_EXPLANATION, TracePanel } from "./TracePanel";

function trace(waterway: TraceResponse["waterway_join"]): TraceResponse {
  const vertex = {
    row: 0,
    col: 0,
    latitude: 31.7,
    longitude: 76.5,
    elevation_m: 800,
    conditioned_elevation_m: 800,
    lift_m: 0,
    modified: false,
    upstream_area_km2: 1,
    distance_from_start_m: 0,
  };
  return {
    snapped_cell: { row: 0, col: 0, latitude: 31.7, longitude: 76.5, snap_distance_m: 0 },
    start_elevation_m: 800,
    end_elevation_m: 700,
    path_length_m: 30,
    max_lift_on_path_m: 0,
    modified_cell_count: 0,
    cell_count: 2,
    reached_outlet: true,
    end_reason: "outlet",
    upstream_area_km2: 1,
    path: { type: "LineString", coordinates: [[76.5, 31.7], [76.5, 31.69]] },
    vertices: [vertex, { ...vertex, latitude: 31.69, distance_from_start_m: 30, elevation_m: 700 }],
    channel_note: "Smaller branches did not have a complete stream map to check against.",
    note: null,
    connected_facilities: [],
    waterway_join: waterway,
  };
}

describe("waterway join copy", () => {
  it("says when no mapped waterway connection was identified", () => {
    render(<TracePanel trace={trace(null)} selectedLatitude={31.7} selectedLongitude={76.5} />);
    expect(screen.getByTestId("waterway-none")).toHaveTextContent(NO_WATERWAY_JOIN);
    expect(screen.queryByTestId("waterway-detail")).not.toBeInTheDocument();
    expect(screen.getByText("Reached study boundary")).toBeInTheDocument();
    expect(screen.getByTestId("outlet-note")).toHaveTextContent(OUTLET_EXPLANATION);
    expect(screen.getByTestId("profile-surface-note")).toHaveTextContent(SURFACE_ELEVATION_NOTE);
  });
});
