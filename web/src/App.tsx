import type { Map as LeafletMap } from "leaflet";
import { useEffect, useRef, useState } from "react";
import {
  describeFailure,
  fetchFacilities,
  fetchStudy,
  fetchTrace,
  filledMaskEndpoint,
  formatCoordPair,
  formatLatitude,
  formatLongitude,
} from "./api";
import { colorizeFilledMask } from "./map/mask";
import { StudyMap } from "./map/StudyMap";
import { FacilityPanel, FACILITY_NOTICE } from "./panel/FacilityPanel";
import { Legend } from "./panel/Legend";
import { Limitations } from "./panel/Limitations";
import { TracePanel } from "./panel/TracePanel";
import type { FacilityCollection, Study, TraceResponse } from "./types";
import "leaflet/dist/leaflet.css";

const NOTICE =
  "Downstream visualizes drainage connectivity using a 30 m elevation model. It is not a flood forecast, hazard warning, or safety assessment.";

const INTRO =
  "See where rainwater flows across the hills. Select a location on the map to see its downhill drainage path and discover which nearby schools, hospitals and other places share that route.";

const ABOUT_NOTE =
  "Uses 30 m elevation data and mapped locations. Results are for drainage screening, not flood prediction.";

const TAGLINE = "See where the water goes.";

function prefersStackedLayout(): boolean {
  if (typeof window.matchMedia === "function") return window.matchMedia("(max-width: 900px)").matches;
  return window.innerWidth <= 900;
}

type Point = { latitude: number; longitude: number };

type Props = {
  mapRef?: { current: LeafletMap | null };
};

function BootScreen({ error }: { error: string | null }) {
  return (
    <div className="boot" role="status" data-testid="boot-screen">
      <div className="boot-card">
        <p className="boot-name">
          <span aria-hidden="true">🌍</span>
          <span aria-hidden="true">🌿</span>
          Downstream
        </p>
        <p className="boot-tagline">{TAGLINE}</p>
        {error ? (
          <p className="boot-error" data-testid="boot-error">{error}</p>
        ) : (
          <>
            <span className="boot-indicator" aria-hidden="true" />
            <p className="boot-status">Preparing the drainage map…</p>
          </>
        )}
      </div>
    </div>
  );
}

export function App({ mapRef }: Props) {
  const [study, setStudy] = useState<Study | null>(null);
  const [studyError, setStudyError] = useState<string | null>(null);
  const [trace, setTrace] = useState<TraceResponse | null>(null);
  const [pick, setPick] = useState<Point | null>(null);
  const [checked, setChecked] = useState<Point | null>(null);
  const [pending, setPending] = useState(false);
  const [resultMessage, setResultMessage] = useState<string | null>(null);
  const [minimized, setMinimized] = useState(false);
  const [maskVisible, setMaskVisible] = useState(false);
  const [maskUrl, setMaskUrl] = useState<string | null>(null);
  const [maskBusy, setMaskBusy] = useState(false);
  const [maskError, setMaskError] = useState<string | null>(null);
  const [facilities, setFacilities] = useState<FacilityCollection | null>(null);
  const [facilityError, setFacilityError] = useState<string | null>(null);
  const [inspectedKey, setInspectedKey] = useState<string | null>(null);
  const [narrow, setNarrow] = useState(prefersStackedLayout);
  const requestId = useRef(0);

  useEffect(() => {
    if (typeof window.matchMedia !== "function") return;
    const media = window.matchMedia("(max-width: 900px)");
    const onChange = () => setNarrow(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    fetchStudy(controller.signal)
      .then((loaded) => {
        if (!controller.signal.aborted) setStudy(loaded);
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setStudyError(describeFailure(error) || "The drainage grid is not available.");
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    fetchFacilities(controller.signal)
      .then((loaded) => {
        if (!controller.signal.aborted) setFacilities(loaded);
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setFacilityError(describeFailure(error) || "Mapped facilities are not available.");
      });
    return () => controller.abort();
  }, []);

  function selectHillside(latitude: number, longitude: number) {
    const id = requestId.current + 1;
    requestId.current = id;
    setPick({ latitude, longitude });
    setResultMessage(null);
    setPending(true);
    setMinimized(false);
    fetchTrace(latitude, longitude)
      .then((next) => {
        if (requestId.current !== id) return;
        setTrace(next);
        setChecked({ latitude, longitude });
      })
      .catch((error: unknown) => {
        if (requestId.current !== id) return;
        const message = describeFailure(error, latitude, longitude);
        if (message) setResultMessage(message);
      })
      .finally(() => {
        if (requestId.current === id) setPending(false);
      });
  }

  async function toggleMask(visible: boolean) {
    setMaskVisible(visible);
    setMaskError(null);
    if (!visible || maskUrl) return;
    setMaskBusy(true);
    try {
      const response = await fetch(filledMaskEndpoint());
      if (!response.ok) {
        setMaskError("The raised-cell layer is not available.");
        setMaskVisible(false);
        return;
      }
      const colored = await colorizeFilledMask(await response.blob());
      setMaskUrl(colored);
    } catch {
      setMaskError("The raised-cell layer could not be loaded.");
      setMaskVisible(false);
    } finally {
      setMaskBusy(false);
    }
  }

  const selectionDiffers = Boolean(
    pick && checked && (pick.latitude !== checked.latitude || pick.longitude !== checked.longitude),
  );
  const framePad = trace && !minimized
    ? narrow
      ? { right: 12, bottom: Math.round(window.innerHeight * 0.42) }
      : { right: 380, bottom: 24 }
    : { right: 24, bottom: pick ? 140 : 24 };

  if (!study) {
    return (
      <div className="app">
        <BootScreen error={studyError} />
      </div>
    );
  }

  const docked = Boolean(pick);
  const sheetOpen = Boolean(trace && checked && !minimized);

  return (
    <div className={`app${docked ? " has-dock" : ""}${sheetOpen ? " sheet-open" : ""}`}>
      <div className="map-stage">
        <StudyMap
          study={study}
          trace={trace}
          facilities={facilities}
          maskUrl={maskUrl}
          maskVisible={maskVisible}
          inspectedKey={inspectedKey}
          picked={pick}
          framePad={framePad}
          onSelect={selectHillside}
          onInspectFacility={setInspectedKey}
          onInspectWaterway={() => {
            const waterway = document.querySelector("details.waterway");
            if (waterway instanceof HTMLDetailsElement) waterway.open = true;
          }}
          mapRef={mapRef}
        />
      </div>
      <div className="hud">
        <div className="logo">
          <h1>
            <span className="logo-globe" aria-hidden="true">🌍</span>
            <span className="logo-leaf" aria-hidden="true">🌿</span>
            Downstream
          </h1>
          <p className="tagline">{TAGLINE}</p>
        </div>
        <div className="hud-key">
          <Legend
            cellsRaised={study.cells_raised}
            maskVisible={maskVisible}
            maskBusy={maskBusy}
            hasPath={Boolean(trace)}
            onToggleMask={toggleMask}
          />
          {maskError ? <p className="result-message">{maskError}</p> : null}
        </div>
        <div className="hud-tools">
          <aside className="about-card" aria-label="About Downstream">
            <h2 className="about-title">
              About Downstream
              <span className="logo-leaf" aria-hidden="true">🌿</span>
            </h2>
            <p className="intro" data-testid="product-intro">{INTRO}</p>
            <p className="about-note">{ABOUT_NOTE}</p>
            <p className="facility-notice" role="note" data-testid="facility-notice">{FACILITY_NOTICE}</p>
            <details className="about-sources">
              <summary>Data and limits</summary>
              <p className="notice" role="note">{NOTICE}</p>
              <Limitations statements={study.statements} citation={study.citation} />
            </details>
          </aside>
        </div>
        <p className="map-prompt" data-testid="map-prompt">
          {trace
            ? "Tap another place inside the dashed boundary."
            : "Tap inside the dashed boundary to see the drainage route."}
        </p>
        <div className="hud-bottom">
          {pick ? (
            <section className="pick-card" aria-live="polite" aria-busy={pending}>
              <p>
                <span data-testid="selected-latitude" data-value={pick.latitude}>{formatLatitude(pick.latitude)}</span>
                {", "}
                <span data-testid="selected-longitude" data-value={pick.longitude}>{formatLongitude(pick.longitude)}</span>
              </p>
              {pending ? (
                <p className="route-pending" role="status" data-testid="route-pending">Tracing this route…</p>
              ) : null}
              {resultMessage ? (
                <p className="result-message" role="status" data-testid="result-message">{resultMessage}</p>
              ) : null}
            </section>
          ) : null}
          {trace && checked ? (
            minimized ? (
              <button type="button" className="sheet-tab" data-testid="show-results" onClick={() => setMinimized(false)}>
                Show results
              </button>
            ) : (
              <section className="sheet" aria-label="Route results">
                <div className="sheet-bar">
                  <h2>This route</h2>
                  <button type="button" data-testid="minimize-results" onClick={() => setMinimized(true)}>
                    Minimize
                  </button>
                </div>
                {selectionDiffers ? (
                  <p className="path-note">These results are for the last checked point.</p>
                ) : null}
                <TracePanel trace={trace} selectedLatitude={checked.latitude} selectedLongitude={checked.longitude} />
                <details className="extra">
                  <summary>Places</summary>
                  <FacilityPanel
                    facilities={facilities}
                    facilityError={facilityError}
                    connected={trace.connected_facilities}
                    hasPath
                    inspectedKey={inspectedKey}
                    onInspect={setInspectedKey}
                  />
                </details>
              </section>
            )
          ) : null}
        </div>
      </div>
      {pick ? (
        <p className="sr-only">Last accepted selection {formatCoordPair(pick.latitude, pick.longitude)}</p>
      ) : null}
    </div>
  );
}
