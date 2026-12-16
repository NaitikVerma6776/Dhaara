import { useEffect, useRef } from "react";
import {
  displayFacilityName,
  facilityKey,
  formatLatitude,
  formatLength,
  formatLongitude,
} from "../api";
import type { ConnectedFacility, FacilityCollection, FacilityProperties } from "../types";

export const FACILITY_NOTICE =
  "This dataset is incomplete. Facilities are mapped in OpenStreetMap and are not independently verified.";

type Props = {
  facilities: FacilityCollection | null;
  facilityError: string | null;
  connected: ConnectedFacility[];
  hasPath: boolean;
  inspectedKey: string | null;
  onInspect: (key: string) => void;
};

function countPhrase(counts: Record<string, number>): string {
  const part = (key: string, singular: string, plural: string) => {
    const count = counts[key] ?? 0;
    return `${count} ${count === 1 ? singular : plural}`;
  };
  const parts = [
    part("school", "school", "schools"),
    part("college", "college", "colleges"),
    part("hospital", "hospital", "hospitals"),
    part("clinic", "clinic", "clinics"),
  ];
  for (const [key, count] of Object.entries(counts)) {
    if (count > 0 && !["school", "college", "hospital", "clinic"].includes(key)) {
      parts.push(`${count} ${key}`);
    }
  }
  return parts.join(", ");
}

function statusLine(place: FacilityProperties, connected: boolean): string {
  if (connected) return "Drainage meets the selected path";
  if (place.trace_status === "outside_study_area") {
    return "Outside the elevation window. No drainage trace was made.";
  }
  if (place.trace_status === "missing_elevation") {
    return "No elevation in this cell. No drainage trace was made.";
  }
  return "Not connected. Its own downhill route does not join the one you selected.";
}

export function FacilityPanel({
  facilities,
  facilityError,
  connected,
  hasPath,
  inspectedKey,
  onInspect,
}: Props) {
  const features = facilities?.features ?? [];
  const connectedKeys = new Set(connected.map((place) => facilityKey(place.osm_type, place.osm_id)));
  const connectedByKey = new Map(connected.map((place) => [facilityKey(place.osm_type, place.osm_id), place]));
  const others = features.filter(
    (feature) => !connectedKeys.has(facilityKey(feature.properties.osm_type, feature.properties.osm_id)),
  );
  const connectedIds = connected.map((place) => facilityKey(place.osm_type, place.osm_id)).join(",");
  const inspected = features.find(
    (feature) => facilityKey(feature.properties.osm_type, feature.properties.osm_id) === inspectedKey,
  );
  const inspectedConnection = inspectedKey ? connectedByKey.get(inspectedKey) : undefined;
  const detailRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const node = detailRef.current;
    if (!inspected || !node || typeof node.scrollIntoView !== "function") return;
    node.scrollIntoView({ block: "start" });
  }, [inspectedKey, inspected]);

  return (
    <section className="facilities">
      <h2>Mapped facilities</h2>
      <p className="facility-notice" role="note" data-testid="facility-notice">
        {FACILITY_NOTICE}
      </p>
      <p className="path-note">Source: OpenStreetMap. {facilities?.attribution ?? "© OpenStreetMap contributors, ODbL."}</p>
      {facilities ? (
        <p className="path-note" data-testid="facility-counts" data-ready="true">
          Mapped places: {countPhrase(facilities.counts)}.
        </p>
      ) : null}
      {facilityError ? <p className="result-message">{facilityError}</p> : null}
      {!facilities && !facilityError ? <p className="path-note">Loading mapped facilities…</p> : null}
      {!hasPath ? (
        <p className="path-note">
          Choose a place inside the dashed area. A mapped place is connected only when its own downhill route
          joins the one you selected. Sitting near the line is not enough.
        </p>
      ) : null}
      {hasPath ? (
        <>
          <h3>Connected ({connected.length})</h3>
          {connected.length === 0 ? (
            <p className="path-note" data-testid="connected-empty">
              No mapped school, college, hospital, or clinic has a downstream trace that meets this path.
              {facilities ? ` The extract has ${countPhrase(facilities.counts)}.` : ""}
            </p>
          ) : null}
          <ul className="facility-list" data-testid="connected-facilities" data-count={connected.length} data-ids={connectedIds}>
            {connected.map((place) => {
              const key = facilityKey(place.osm_type, place.osm_id);
              return (
                <li key={key}>
                  <button
                    type="button"
                    className={inspectedKey === key ? "is-connected is-inspected" : "is-connected"}
                    data-testid={`connected-${place.osm_type}-${place.osm_id}`}
                    data-connected="true"
                    data-category={place.category}
                    data-latitude={place.latitude}
                    data-longitude={place.longitude}
                    onClick={() => onInspect(key)}
                  >
                    <span className="facility-name">
                      <span className="chip chip-on">Connected</span>
                      {displayFacilityName(place.name)}
                    </span>
                    <span className="facility-meta">
                      {place.category} · {formatLatitude(place.latitude)}, {formatLongitude(place.longitude)}
                    </span>
                    <span className="facility-meta">
                      Joins at {formatLatitude(place.meeting_latitude)}, {formatLongitude(place.meeting_longitude)}.{" "}
                      {formatLength(place.distance_along_path_m)} from the place you clicked
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
          <h3>Not connected ({others.length})</h3>
          <ul className="facility-list" data-testid="unconnected-facilities" data-count={others.length}>
            {others.map((feature) => {
              const place = feature.properties;
              const key = facilityKey(place.osm_type, place.osm_id);
              return (
                <li key={key}>
                  <button
                    type="button"
                    className={inspectedKey === key ? "is-inspected" : undefined}
                    data-testid={`mapped-${place.osm_type}-${place.osm_id}`}
                    data-connected="false"
                    data-category={place.category}
                    onClick={() => onInspect(key)}
                  >
                    <span className="facility-name">
                      <span className="chip">Not connected</span>
                      {displayFacilityName(place.name)}
                    </span>
                    <span className="facility-meta">
                      {place.category} · {statusLine(place, false)}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </>
      ) : null}
      {inspected ? (
        <article className="facility-detail" data-testid="facility-detail" ref={detailRef}>
          <h3>{displayFacilityName(inspected.properties.name)}</h3>
          <dl>
            <div>
              <dt>Category</dt>
              <dd>{inspected.properties.category}</dd>
            </div>
            <div>
              <dt>Latitude</dt>
              <dd>{formatLatitude(inspected.geometry.coordinates[1])}</dd>
            </div>
            <div>
              <dt>Longitude</dt>
              <dd>{formatLongitude(inspected.geometry.coordinates[0])}</dd>
            </div>
            <div>
              <dt>Source</dt>
              <dd>OpenStreetMap {inspected.properties.osm_type} {inspected.properties.osm_id}</dd>
            </div>
            {inspected.properties.osm_source ? (
              <div>
                <dt>How OpenStreetMap recorded this place</dt>
                <dd>{inspected.properties.osm_source}</dd>
              </div>
            ) : null}
            <div>
              <dt>Connection</dt>
              <dd>{statusLine(inspected.properties, Boolean(inspectedConnection))}</dd>
            </div>
            {inspectedConnection ? (
              <>
                <div>
                  <dt>Where the routes meet</dt>
                  <dd>
                    {formatLatitude(inspectedConnection.meeting_latitude)},{" "}
                    {formatLongitude(inspectedConnection.meeting_longitude)}
                  </dd>
                </div>
                <div>
                  <dt>Distance along the selected path</dt>
                  <dd>
                    {formatLength(inspectedConnection.distance_along_path_m)} from the clicked cell to this meeting
                    cell, measured along the selected drainage path
                  </dd>
                </div>
              </>
            ) : null}
          </dl>
          {(inspected.properties.drainage_path ?? []).length >= 2 ? (
            <p className="path-note">
              The dashed line is this place's stored drainage chain, its own downhill route. The solid line is the route you selected.
            </p>
          ) : null}
          <p className="path-note">Mapped, not independently verified.</p>
        </article>
      ) : null}
    </section>
  );
}
