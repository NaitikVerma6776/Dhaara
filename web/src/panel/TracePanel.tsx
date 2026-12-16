import { displayFacilityName, formatElevation, formatLatitude, formatLength, formatLongitude } from "../api";
import type { TraceResponse } from "../types";
import { ElevationProfile, MODIFIED_CELL_NOTE } from "./ElevationProfile";

export const NO_WATERWAY_JOIN =
  "No mapped waterway connection was identified.";

export const OUTLET_EXPLANATION =
  "Reached study boundary means the calculated path reached the edge of the study window. It is not a real-world river outlet.";

type Props = {
  trace: TraceResponse;
  selectedLatitude: number;
  selectedLongitude: number;
};

export function TracePanel({ trace, selectedLatitude, selectedLongitude }: Props) {
  const start = trace.vertices[0];
  const end = trace.vertices[trace.vertices.length - 1];
  return (
    <section className="result" aria-live="polite">
      <h2>Drainage path</h2>
      <dl>
        <div>
          <dt>Selected latitude</dt>
          <dd data-testid="selected-latitude" data-value={selectedLatitude}>
            {formatLatitude(selectedLatitude)}
          </dd>
        </div>
        <div>
          <dt>Selected longitude</dt>
          <dd data-testid="selected-longitude" data-value={selectedLongitude}>
            {formatLongitude(selectedLongitude)}
          </dd>
        </div>
        <div>
          <dt>Starting elevation</dt>
          <dd data-testid="start-elevation" data-metres={trace.start_elevation_m}>
            {formatElevation(trace.start_elevation_m)}
          </dd>
        </div>
        <div>
          <dt>Ending elevation</dt>
          <dd data-testid="end-elevation" data-metres={trace.end_elevation_m}>
            {formatElevation(trace.end_elevation_m)}
          </dd>
        </div>
        <div>
          <dt>Drainage-path length</dt>
          <dd data-testid="path-length" data-metres={trace.path_length_m}>
            {formatLength(trace.path_length_m)}
          </dd>
        </div>
        <div>
          <dt>Modified cells</dt>
          <dd data-testid="modified-count">{trace.modified_cell_count.toLocaleString("en-US")}</dd>
        </div>
        <div>
          <dt>Reached study boundary</dt>
          <dd data-testid="reached-outlet">{trace.reached_outlet ? "Yes" : "No"}</dd>
        </div>
      </dl>
      <p className="path-note" data-testid="modified-note">
        {MODIFIED_CELL_NOTE}
      </p>
      <p className="path-note" data-testid="outlet-note">
        {OUTLET_EXPLANATION}
      </p>
      <p className="path-ends" data-testid="vertex-count" data-count={trace.cell_count}>
        <span data-testid="path-start" data-latitude={start.latitude} data-longitude={start.longitude}>
          Start {formatLatitude(start.latitude)}, {formatLongitude(start.longitude)}
        </span>
        <span data-testid="path-end" data-latitude={end.latitude} data-longitude={end.longitude}>
          End {formatLatitude(end.latitude)}, {formatLongitude(end.longitude)}
        </span>
      </p>
      {trace.note ? <p className="path-note">{trace.note}</p> : null}
      <p className="path-note">{trace.channel_note}</p>
      {trace.waterway_join ? (
        <article className="waterway-detail" data-testid="waterway-detail">
          <h3>Joins mapped waterway</h3>
          <dl>
            <div>
              <dt>Name</dt>
              <dd>{displayFacilityName(trace.waterway_join.name)}</dd>
            </div>
            <div>
              <dt>Type</dt>
              <dd>{trace.waterway_join.waterway}</dd>
            </div>
            <div>
              <dt>Latitude</dt>
              <dd>{formatLatitude(trace.waterway_join.latitude)}</dd>
            </div>
            <div>
              <dt>Longitude</dt>
              <dd>{formatLongitude(trace.waterway_join.longitude)}</dd>
            </div>
            <div>
              <dt>Distance along the selected path</dt>
              <dd>{formatLength(trace.waterway_join.distance_along_path_m)} from the clicked cell</dd>
            </div>
            <div>
              <dt>Gap to the mapped line</dt>
              <dd>{trace.waterway_join.gap_m.toFixed(1)} m</dd>
            </div>
            <div>
              <dt>Upstream area</dt>
              <dd>{trace.waterway_join.upstream_area_km2.toFixed(1)} km²</dd>
            </div>
            <div>
              <dt>Source</dt>
              <dd>OpenStreetMap {trace.waterway_join.osm_type} {trace.waterway_join.osm_id}</dd>
            </div>
          </dl>
          <p className="path-note">{trace.waterway_join.note}</p>
        </article>
      ) : (
        <p className="path-note" data-testid="waterway-none">
          {NO_WATERWAY_JOIN}
        </p>
      )}
      <ElevationProfile vertices={trace.vertices} />
    </section>
  );
}
