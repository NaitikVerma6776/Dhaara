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
import { FacilityPanel } from "./panel/FacilityPanel";
import { Legend } from "./panel/Legend";
import { TracePanel } from "./panel/TracePanel";
import type { FacilityCollection, Study, TraceResponse } from "./types";
import "leaflet/dist/leaflet.css";

const TAGLINE = "See where the water goes.";

const WELCOME_TITLE = "Discover the journey of water.";

const WELCOME_COPY =
  "Dhaara helps you understand how rainwater naturally flows across hills. Select a location to explore its downhill drainage path and discover which nearby schools, hospitals and other places share that drainage route.";

const WELCOME_NOTE =
  "Built using 30 m elevation data and mapped locations. Dhaara is a drainage-screening tool, not a flood prediction or warning system.";

type Screen = "welcome" | "map";

function prefersStackedLayout(): boolean {
  if (typeof window.matchMedia === "function") return window.matchMedia("(max-width: 900px)").matches;
  return window.innerWidth <= 900;
}

type Point = { latitude: number; longitude: number };

type Props = {
  mapRef?: { current: LeafletMap | null };
};

function BootScreen({ error, onAbout }: { error: string | null; onAbout: () => void }) {
  return (
    <div className="boot" role="status" data-testid="boot-screen">
      <div className="boot-card">
        <p className="boot-name">
          <span aria-hidden="true">🌿</span>
          <span className="logo-word">Dhaara</span>
          {" "}
          <span className="logo-hindi" lang="hi">धारा</span>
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
        <button type="button" className="text-about" onClick={onAbout}>About</button>
      </div>
    </div>
  );
}

function WelcomeScreen({ onExplore }: { onExplore: () => void }) {
  return (
    <section className="welcome" data-testid="welcome-screen" aria-labelledby="welcome-title">
      <div className="welcome-scene" aria-hidden="true">
        <svg viewBox="0 0 1440 420" preserveAspectRatio="xMidYMax slice">
          <path fill="#d5e3d2" d="M0 248 C 180 168, 280 196, 460 124 C 640 52, 760 150, 940 96 C 1100 48, 1240 128, 1440 92 L 1440 420 L 0 420 Z" />
          <path fill="#c5ddf0" d="M0 252 C 220 168, 360 210, 560 138 C 760 66, 920 158, 1140 108 C 1280 74, 1360 138, 1440 116 L 1440 420 L 0 420 Z" />
          <ellipse cx="520" cy="236" rx="250" ry="22" fill="#f7f8f2" opacity="0.72" />
          <path fill="#a8c3a0" d="M0 300 C 160 214, 300 268, 500 196 C 700 124, 860 214, 1080 168 C 1240 136, 1340 196, 1440 176 L 1440 420 L 0 420 Z" />
          <ellipse cx="980" cy="248" rx="220" ry="18" fill="#f7f8f2" opacity="0.55" />
          <path fill="#245c43" d="M0 348 C 200 286, 340 328, 560 268 C 780 208, 960 292, 1160 248 C 1300 220, 1380 268, 1440 252 L 1440 420 L 0 420 Z" />
        </svg>
      </div>
      <div className="welcome-card">
        <p className="welcome-brand">
          <span className="logo-word">Dhaara</span>
          {" "}
          <span className="logo-hindi" lang="hi">धारा</span>
          <span className="logo-leaf" aria-hidden="true">🌿</span>
        </p>
        <p className="tagline">{TAGLINE}</p>
        <h1 id="welcome-title">{WELCOME_TITLE}</h1>
        <p className="welcome-copy">{WELCOME_COPY}</p>
        <p className="welcome-note">{WELCOME_NOTE}</p>
        <button type="button" className="welcome-enter" onClick={onExplore}>
          Explore Dhaara
          <span aria-hidden="true">→</span>
        </button>
      </div>
    </section>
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
  const [view, setView] = useState<Screen>("welcome");
  const requestId = useRef(0);

  useEffect(() => {
    window.history.replaceState({ dhaara: "welcome" }, "");
    const onPop = (event: PopStateEvent) => {
      setView(event.state?.dhaara === "map" ? "map" : "welcome");
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  function showMap() {
    if (window.history.state?.dhaara !== "welcome") {
      window.history.replaceState({ dhaara: "welcome" }, "");
    }
    window.history.pushState({ dhaara: "map" }, "");
    setView("map");
  }

  function showWelcome() {
    if (window.history.state?.dhaara === "map") {
      window.history.back();
      return;
    }
    setView("welcome");
  }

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

  if (view === "welcome") {
    return (
      <div className="app">
        <WelcomeScreen onExplore={showMap} />
      </div>
    );
  }

  if (!study) {
    return (
      <div className="app">
        <BootScreen error={studyError} onAbout={showWelcome} />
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
        <button type="button" className="map-about" onClick={showWelcome}>About</button>
        <div className="logo">
          <h1>
            <span className="logo-leaf" aria-hidden="true">🌿</span>
            <span className="logo-word">Dhaara</span>
            {" "}
            <span className="logo-hindi" lang="hi">धारा</span>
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
