import { facilityMarkup } from "../map/layers";
import { MODIFIED_CELL_NOTE } from "./ElevationProfile";

type Props = {
  cellsRaised: number;
  maskVisible: boolean;
  maskBusy: boolean;
  hasPath: boolean;
  onToggleMask: (visible: boolean) => void;
};

export function Legend({ cellsRaised, maskVisible, maskBusy, hasPath, onToggleMask }: Props) {
  return (
    <section className="legend" aria-label="Map legend">
      <h2>Legend</h2>
      <ul>
        <li>
          <span className="swatch swatch-window" />
          Study window
        </li>
        <li>
          <span className="swatch swatch-small" />
          Smaller branch of the selected hillside path. Stream map incomplete
        </li>
        <li>
          <span className="swatch swatch-large" />
          Large channel of the selected hillside path, upstream area at least 50 km²
        </li>
        <li>
          <span className="swatch swatch-chain" />
          Selected facility's stored drainage chain
        </li>
        <li>
          <span className="swatch swatch-start" />
          Start of the selected hillside path
        </li>
        <li>
          <span className="swatch swatch-end" />
          End of the selected hillside path
        </li>
        <li>
          <span className="swatch swatch-meeting" />
          Meeting cell, where that facility's drainage joins the selected path
        </li>
        <li>
          <span className="swatch swatch-waterway" />
          Joins mapped waterway
        </li>
        <li>
          <span className="swatch swatch-waterway-line" />
          Mapped line used for that match
        </li>
        <li className="legend-label">Facility shapes</li>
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
          Solid fill: drainage meets the selected path
        </li>
        <li>
          <span className="swatch swatch-outline" />
          Outline: drainage does not meet the selected path
        </li>
        <li className="legend-note" data-testid="connection-status">
          {hasPath
            ? "A solid marker means drainage meets the selected path. An outline means drainage does not meet the selected path."
            : "Connection status has not yet been determined. After a hillside is selected, a solid marker means drainage meets that path. An outline means drainage does not meet that path."}
        </li>
        <li className="legend-note">Mapped in OpenStreetMap. Not independently verified.</li>
        <li>
          <label className="mask-toggle">
            <input
              type="checkbox"
              checked={maskVisible}
              onChange={(event) => onToggleMask(event.target.checked)}
            />
            <span className="swatch swatch-mask" />
            Raised cells in the window ({cellsRaised.toLocaleString("en-US")})
          </label>
          <p className="legend-note">{MODIFIED_CELL_NOTE}</p>
          {maskBusy ? <span className="mask-status">Loading the raised-cell layer…</span> : null}
        </li>
      </ul>
    </section>
  );
}
