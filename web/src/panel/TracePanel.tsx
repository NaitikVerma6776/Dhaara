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
  const drop = trace.start_elevation_m - trace.end_elevation_m;
  const distance =
    trace.path_length_m >= 1000
      ? `${(trace.path_length_m / 1000).toFixed(2)} km`
      : formatLength(trace.path_length_m);

  return (
    <section className="result" aria-live="polite">
      <h2>This route</h2>
      <div className="stat-grid">
        <article className="stat-card">
          <p className="stat-label">Drainage distance</p>
          <p className="stat-value" data-testid="path-length" data-metres={trace.path_length_m}>
            {distance}
          </p>
          <p className="stat-hint">Along the downhill route, not a straight line. {formatLength(trace.path_length_m)}.</p>
        </article>
        <article className="stat-card">
          <p className="stat-label">Total elevation drop</p>
          <p className="stat-value">{drop >= 0 ? `${drop.toFixed(1)} m` : `${Math.abs(drop).toFixed(1)} m higher at the end`}</p>
          <p className="stat-hint">
            From{" "}
            <span data-testid="start-elevation" data-metres={trace.start_elevation_m}>
              {formatElevation(trace.start_elevation_m)}
            </span>{" "}
            to{" "}
            <span data-testid="end-elevation" data-metres={trace.end_elevation_m}>
              {formatElevation(trace.end_elevation_m)}
            </span>
            . The chart can still rise where the model ground was changed.
          </p>
        </article>
        <article className="stat-card">
          <p className="stat-label">Connected places</p>
          <p className="stat-value">{trace.connected_facilities.length}</p>
          <p className="stat-hint">Mapped places whose own downhill route joins this one. Being nearby is not enough.</p>
        </article>
      </div>
      <p className="clicked-place">
        Place you clicked{" "}
        <span data-testid="selected-latitude" data-value={selectedLatitude}>
          {formatLatitude(selectedLatitude)}
        </span>
        ,{" "}
        <span data-testid="selected-longitude" data-value={selectedLongitude}>
          {formatLongitude(selectedLongitude)}
        </span>
      </p>
      <p className="path-note">
        The model raised the ground on <span data-testid="modified-count">{trace.modified_cell_count.toLocaleString("en-US")}</span>{" "}
        cells along this route.
      </p>
      <p className="path-note" data-testid="modified-note">
        {MODIFIED_CELL_NOTE}
      </p>
      <p className="boundary-line">
        <span>Reached study boundary</span>
        <span data-testid="reached-outlet">{trace.reached_outlet ? "Yes" : "No"}</span>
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
          <p className="path-note">
            The route stays close to this mapped stream. This is not a surveyed point where water enters a river.
          </p>
          <dl>
            <div>
              <dt>Name</dt>
              <dd>{displayFacilityName(trace.waterway_join.name)}</dd>
            </div>
            <div>
              <dt>Kind of waterway</dt>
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
              <dt>Closest distance to the mapped stream</dt>
              <dd>{trace.waterway_join.gap_m.toFixed(1)} m</dd>
            </div>
            <div>
              <dt>Land draining to this point</dt>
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
        <p className="path-note waterway-none" data-testid="waterway-none">
          {NO_WATERWAY_JOIN}
        </p>
      )}
      <ElevationProfile vertices={trace.vertices} />
    </section>
  );
}
