import { facilityMarkup } from "../map/layers";
import { MODIFIED_CELL_NOTE } from "./ElevationProfile";

type Props = {
  cellsRaised: number;
  maskVisible: boolean;
  maskBusy: boolean;
  hasPath: boolean;
  statements: string[];
  citation: string;
  onToggleMask: (visible: boolean) => void;
};

export function Legend({ cellsRaised, maskVisible, maskBusy, hasPath, statements, citation, onToggleMask }: Props) {
  return (
    <section className="legend" aria-label="Map legend">
      <label className="mask-toggle">
        <input
          type="checkbox"
          checked={maskVisible}
          onChange={(event) => onToggleMask(event.target.checked)}
        />
        <span className="swatch swatch-mask" />
        Show raised ground ({cellsRaised.toLocaleString("en-US")} cells)
      </label>
      {maskBusy ? <span className="mask-status">Loading the raised-ground layer…</span> : null}
      <details className="map-key">
        <summary>Map key</summary>
        <ul>
          <li>
            <span className="swatch swatch-window" />
            Dashed line: the area you can click
          </li>
          <li>
            <span className="swatch swatch-small" />
            Thinner line: a smaller part of the route. The stream map does not cover it fully
          </li>
          <li>
            <span className="swatch swatch-large" />
            Thicker line: the main part of the route, draining at least 50 km²
          </li>
          <li>
            <span className="swatch swatch-start" />
            Start, the place you clicked
          </li>
          <li>
            <span className="swatch swatch-end" />
            End of the route
          </li>
          <li>
            <span className="swatch swatch-meeting" />
            Where a place’s own downhill route joins the one you selected
          </li>
          <li>
            <span className="swatch swatch-waterway" />
            Where the route stays near a mapped stream
          </li>
          <li>
            <span className="swatch swatch-waterway-line" />
            That mapped stream
          </li>
          <li>
            <span className="swatch swatch-chain" />
            A selected place’s own downhill route
          </li>
          <li className="legend-label">Place shapes</li>
          <li>
            <span className="glyph" dangerouslySetInnerHTML={{ __html: facilityMarkup("school", false) }} />
            School
          </li>
          <li>
            <span className="glyph" dangerouslySetInnerHTML={{ __html: facilityMarkup("college", false) }} />
            College
          </li>
          <li>
            <span className="glyph" dangerouslySetInnerHTML={{ __html: facilityMarkup("hospital", false) }} />
            Hospital
          </li>
          <li>
            <span className="glyph" dangerouslySetInnerHTML={{ __html: facilityMarkup("clinic", false) }} />
            Clinic
          </li>
          <li>
            <span className="swatch swatch-solid" />
            Filled: its downhill route joins the one you selected
          </li>
          <li>
            <span className="swatch swatch-outline" />
            Outline: its downhill route does not join
          </li>
          <li className="legend-note" data-testid="connection-status">
            {hasPath
              ? "A solid marker means drainage meets the selected path. An outline does not."
              : "Connection has not yet been determined. Choose a place inside the dashed area."}
          </li>
          <li className="legend-note">Mapped in OpenStreetMap. Not independently verified.</li>
          <li className="legend-note">{MODIFIED_CELL_NOTE}</li>
          {statements.map((statement) => (
            <li key={statement} className="legend-note">{statement}</li>
          ))}
          <li className="legend-note">{citation}</li>
          <li className="legend-note">Copernicus organisations are not liable for this use and do not endorse the project.</li>
        </ul>
      </details>
    </section>
  );
}
