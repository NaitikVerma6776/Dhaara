export type Bounds = {
  south: number;
  north: number;
  west: number;
  east: number;
};

export type Study = {
  name: string;
  bounds: Bounds;
  shape: [number, number];
  cell_height_m: number;
  cell_width_m: number;
  cell_area_m2: number;
  max_upstream_area_km2: number;
  cells_raised: number;
  statements: string[];
  citation: string;
  dem: string;
  facility_counts: Record<string, number>;
};

export type Vertex = {
  row: number;
  col: number;
  latitude: number;
  longitude: number;
  elevation_m: number;
  conditioned_elevation_m: number;
  lift_m: number;
  modified: boolean;
  upstream_area_km2: number;
  distance_from_start_m: number;
};

export type TraceResponse = {
  snapped_cell: {
    row: number;
    col: number;
    latitude: number;
    longitude: number;
    snap_distance_m: number;
  };
  start_elevation_m: number;
  end_elevation_m: number;
  path_length_m: number;
  max_lift_on_path_m: number;
  modified_cell_count: number;
  cell_count: number;
  reached_outlet: boolean;
  end_reason: "outlet" | "left_window" | "cycle" | "step_limit" | "missing_elevation";
  upstream_area_km2: number;
  path: {
    type: "LineString";
    coordinates: [number, number][];
  };
  vertices: Vertex[];
  channel_note: string;
  note: string | null;
  connected_facilities: ConnectedFacility[];
  waterway_join: WaterwayJoin | null;
};

export type WaterwayJoin = {
  osm_type: string;
  osm_id: number;
  name: string | null;
  waterway: string;
  latitude: number;
  longitude: number;
  distance_along_path_m: number;
  gap_m: number;
  upstream_area_km2: number;
  verified: false;
  source: "openstreetmap";
  note: string;
  geometry: [number, number][];
};

export type ConnectedFacility = {
  osm_type: string;
  osm_id: number;
  name: string | null;
  amenity: string;
  category: string;
  latitude: number;
  longitude: number;
  source: "openstreetmap";
  osm_source: string | null;
  verified: false;
  meeting_row: number;
  meeting_col: number;
  meeting_latitude: number;
  meeting_longitude: number;
  distance_along_path_m: number;
};

export type FacilityProperties = {
  osm_type: string;
  osm_id: number;
  name: string | null;
  amenity: string;
  category: string;
  source: "openstreetmap";
  osm_source: string | null;
  verified: false;
  in_window: boolean;
  trace_status: "traced" | "outside_study_area" | "missing_elevation";
  drainage_path: [number, number][];
};

export type FacilityCollection = {
  type: "FeatureCollection";
  source: "openstreetmap";
  attribution: string;
  verified: false;
  notice: string;
  counts: Record<string, number>;
  features: {
    type: "Feature";
    geometry: { type: "Point"; coordinates: [number, number] };
    properties: FacilityProperties;
  }[];
};

export type LatLngTuple = [number, number];
