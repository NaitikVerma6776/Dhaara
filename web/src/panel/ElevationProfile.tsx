import type { Vertex } from "../types";

export const MODIFIED_CELL_NOTE =
  "These cells were raised in the terrain model so water could drain out of enclosed low areas. They are model adjustments, not observed water.";

export const SURFACE_ELEVATION_NOTE =
  "The downhill route uses a corrected elevation model. Hollows in that model were raised so water could drain out. This chart shows the original ground height, so the line can rise in places.";

type Props = {
  vertices: Vertex[];
};

export function ElevationProfile({ vertices }: Props) {
  const width = 340;
  const height = 168;
  const pad = { left: 44, right: 10, top: 18, bottom: 28 };
  const distances = vertices.map((vertex) => vertex.distance_from_start_m);
  const elevations = vertices.map((vertex) => vertex.elevation_m);
  const maxDistance = Math.max(...distances, 1);
  const minElevation = Math.min(...elevations);
  const maxElevation = Math.max(...elevations);
  const span = Math.max(maxElevation - minElevation, 1);
  const xOf = (distance: number) => pad.left + (distance / maxDistance) * (width - pad.left - pad.right);
  const yOf = (elevation: number) => pad.top + (1 - (elevation - minElevation) / span) * (height - pad.top - pad.bottom);
  const line = vertices.map((vertex) => `${xOf(vertex.distance_from_start_m)},${yOf(vertex.elevation_m)}`).join(" ");
  const modified = vertices.filter((vertex) => vertex.modified);

  return (
    <figure className="profile" data-testid="elevation-profile">
      <figcaption>Elevation along the drainage path</figcaption>
      <p className="profile-key" data-testid="profile-surface-note">
        {SURFACE_ELEVATION_NOTE}
      </p>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Elevation in metres along the drainage path, from the selected cell to the end">
        <text x={4} y={12} className="tick" data-testid="profile-elevation-unit">
          m
        </text>
        <line x1={pad.left} y1={pad.top} x2={pad.left} y2={height - pad.bottom} className="axis" />
        <line x1={pad.left} y1={height - pad.bottom} x2={width - pad.right} y2={height - pad.bottom} className="axis" />
        <text x={4} y={yOf(maxElevation) + 4} className="tick">
          {Math.round(maxElevation)}
        </text>
        <text x={4} y={yOf(minElevation) + 4} className="tick">
          {Math.round(minElevation)}
        </text>
        <text x={pad.left} y={height - 6} className="tick">
          0
        </text>
        <text x={width - pad.right} y={height - 6} textAnchor="end" className="tick">
          {(maxDistance / 1000).toFixed(1)} km
        </text>
        {vertices.length > 1 ? <polyline points={line} className="profile-line" /> : null}
        {modified.map((vertex) => (
          <circle
            key={`${vertex.row}-${vertex.col}`}
            cx={xOf(vertex.distance_from_start_m)}
            cy={yOf(vertex.elevation_m)}
            r={2.2}
            className="profile-modified"
          />
        ))}
        {vertices.length === 1 ? (
          <circle cx={xOf(0)} cy={yOf(vertices[0].elevation_m)} r={4} className="profile-line" />
        ) : null}
      </svg>
      <p className="profile-key">Amber marks on this chart are modified cells. {MODIFIED_CELL_NOTE}</p>
    </figure>
  );
}
