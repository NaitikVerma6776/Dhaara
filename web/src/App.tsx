import type { Map as LeafletMap } from "leaflet";
import { useEffect, useRef, useState } from "react";
import { describeFailure, fetchFacilities, fetchStudy, fetchTrace, filledMaskEndpoint, formatCoordPair } from "./api";
import { colorizeFilledMask } from "./map/mask";
import { StudyMap } from "./map/StudyMap";
import { FacilityPanel } from "./panel/FacilityPanel";
import { Legend } from "./panel/Legend";
import { Limitations } from "./panel/Limitations";
import { TracePanel } from "./panel/TracePanel";
import type { FacilityCollection, Study, TraceResponse } from "./types";
import "leaflet/dist/leaflet.css";

const NOTICE =
  "Downstream visualizes drainage connectivity using a 30 m elevation model. It is not a flood forecast, hazard warning, or safety assessment.";

const INTRO =
  "Downstream shows the calculated drainage route from a hillside in the Kunah Khad study window near Hamirpur. Click inside the dashed boundary to see that route, and which mapped schools, colleges, hospitals, and clinics share it.";

function prefersStackedLayout(): boolean {
  if (typeof window.matchMedia === "function") return window.matchMedia("(max-width: 900px)").matches;
  return window.innerWidth <= 900;
}

function scrollPanelTo(element: HTMLElement | null) {
  if (!element || typeof element.scrollIntoView !== "function") return;
  element.scrollIntoView({ block: "start" });
}

type Selection = { latitude: number; longitude: number };

type Props = {
  mapRef?: { current: LeafletMap | null };
};

export function App({ mapRef }: Props) {
  const [study, setStudy] = useState<Study | null>(null);
  const [studyError, setStudyError] = useState<string | null>(null);
  const [trace, setTrace] = useState<TraceResponse | null>(null);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [pending, setPending] = useState(false);
  const [resultMessage, setResultMessage] = useState<string | null>(null);
  const [maskVisible, setMaskVisible] = useState(false);
  const [maskUrl, setMaskUrl] = useState<string | null>(null);
  const [maskBusy, setMaskBusy] = useState(false);
  const [maskError, setMaskError] = useState<string | null>(null);
  const [facilities, setFacilities] = useState<FacilityCollection | null>(null);
  const [facilityError, setFacilityError] = useState<string | null>(null);
  const [inspectedKey, setInspectedKey] = useState<string | null>(null);
  const requestId = useRef(0);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!trace || prefersStackedLayout()) return;
    scrollPanelTo(resultRef.current);
  }, [trace]);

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

  async function selectHillside(latitude: number, longitude: number) {
    const id = requestId.current + 1;
    requestId.current = id;
    setPending(true);
    setResultMessage(null);
    try {
      const next = await fetchTrace(latitude, longitude);
      if (requestId.current !== id) return;
      setTrace(next);
      setSelection({ latitude, longitude });
      setResultMessage(null);
    } catch (error: unknown) {
      if (requestId.current !== id) return;
      const message = describeFailure(error, latitude, longitude);
      if (message) setResultMessage(message);
    } finally {
      if (requestId.current === id) setPending(false);
    }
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

  return (
    <div className="app">
      <header className="topbar">
        <div className="title-block">
          <p className="eyebrow">Kunah Khad, near Hamirpur</p>
          <h1>Downstream</h1>
          <p className="intro" data-testid="product-intro">
            {INTRO}
          </p>
        </div>
      </header>
      <p className="notice" role="note">
        {NOTICE}
      </p>
      {studyError ? (
        <main className="unavailable">
          <p>{studyError}</p>
        </main>
      ) : null}
      {!study && !studyError ? (
        <main className="unavailable">
          <p>Loading the Kunah Khad window…</p>
        </main>
      ) : null}
      {study ? (
        <main className="workspace">
          <div className="map-frame">
            <StudyMap
              study={study}
              trace={trace}
              facilities={facilities}
              maskUrl={maskUrl}
              maskVisible={maskVisible}
              inspectedKey={inspectedKey}
              onSelect={selectHillside}
              onInspectFacility={setInspectedKey}
              onInspectWaterway={() => {
                const node = document.querySelector("[data-testid='waterway-detail']");
                if (node instanceof HTMLElement) scrollPanelTo(node);
              }}
              mapRef={mapRef}
            />
            <p className="map-prompt" data-testid="map-prompt">
              {trace
                ? "Click another location inside the dashed boundary to explore a different drainage route."
                : "Click inside the dashed window to explore a drainage route"}
            </p>
          </div>
          <aside className="side">
            <section className="instructions">
              <h2>Select a hillside</h2>
              <p>
                Click inside the study window. Downstream sends that latitude and longitude to the drainage
                service and draws the path it returns. The click stays on the cell you choose. It is not moved
                onto a channel.
              </p>
              <p>
                Schools, colleges, hospitals, and clinics are shown from OpenStreetMap. One is listed as
                connected only when its own elevation cell drains into the selected path.
              </p>
              <p>Click another hillside to replace the path.</p>
            </section>
            <Legend
              cellsRaised={study.cells_raised}
              maskVisible={maskVisible}
              maskBusy={maskBusy}
              hasPath={Boolean(trace)}
              onToggleMask={toggleMask}
            />
            {maskError ? <p className="result-message">{maskError}</p> : null}
            {pending ? (
              <p className="result-message" role="status">
                Tracing the downstream path…
              </p>
            ) : null}
            {resultMessage ? (
              <p className="result-message" role="status" data-testid="result-message">
                {resultMessage}
              </p>
            ) : null}
            {!trace && !pending && !resultMessage ? (
              <p className="empty-result" data-testid="empty-result">
                No hillside is selected yet. Mapped facilities stay on the map. A drainage path appears when the service returns one.
              </p>
            ) : null}
            {trace && selection ? (
              <div ref={resultRef}>
                <TracePanel
                  trace={trace}
                  selectedLatitude={selection.latitude}
                  selectedLongitude={selection.longitude}
                />
              </div>
            ) : null}
            <FacilityPanel
              facilities={facilities}
              facilityError={facilityError}
              connected={trace?.connected_facilities ?? []}
              hasPath={Boolean(trace)}
              inspectedKey={inspectedKey}
              onInspect={setInspectedKey}
            />
            <Limitations statements={study.statements} />
          </aside>
        </main>
      ) : null}
      <footer className="colophon">
        <p>Map tiles and facility locations © OpenStreetMap contributors, ODbL.</p>
        {study ? <p>{study.citation}</p> : null}
        <p>Copernicus organisations are not liable for this use and do not endorse the project.</p>
        {selection ? (
          <p className="sr-only">
            Last accepted selection {formatCoordPair(selection.latitude, selection.longitude)}
          </p>
        ) : null}
      </footer>
    </div>
  );
}
