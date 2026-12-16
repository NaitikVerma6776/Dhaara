import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { latLng, type Map as LeafletMap } from "leaflet";
import { createRef, type RefObject } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { API_BASE, fetchFacilities, fetchTrace } from "./api";
import type { ConnectedFacility } from "./types";

const HILLSIDE = { latitude: 31.698194444444443, longitude: 76.6048611111111 };
const HAMIRPUR = { latitude: 31.6848695, longitude: 76.5254488 };
const OUTSIDE = { latitude: 32.2, longitude: 76.5 };

afterEach(() => {
  cleanup();
});

async function openMap() {
  expect(await screen.findByTestId("welcome-screen")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Explore Dhaara" }));
}

async function renderMap(): Promise<RefObject<LeafletMap | null>> {
  const mapRef = createRef<LeafletMap>();
  render(<App mapRef={mapRef} />);
  await openMap();
  expect(await screen.findByRole("heading", { name: "Dhaara धारा" })).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "About Dhaara" })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "About" })).toBeInTheDocument();
  expect(document.body).not.toHaveTextContent("Downstream");
  expect(screen.getByTestId("map-prompt")).toHaveTextContent(
    "Tap inside the dashed boundary to see the drainage route.",
  );
  expect(await screen.findByTestId("connection-status")).toHaveTextContent("has not yet been determined");
  expect(screen.getByText("See where the water goes.")).toBeInTheDocument();
  expect(screen.getByText(/Copernicus WorldDEM-30/)).toBeInTheDocument();
  expect(screen.getByText(/not liable for this use and do not endorse the project/)).toBeInTheDocument();
  expect(screen.queryByTestId("boot-screen")).not.toBeInTheDocument();
  await waitFor(() => expect(mapRef.current).not.toBeNull());
  return mapRef;
}

function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

function fireLayer(map: LeafletMap, title: string) {
  let fired = false;
  map.eachLayer((layer) => {
    if (fired) return;
    const layerTitle = (layer as { options?: { title?: string } }).options?.title;
    if (layerTitle !== title) return;
    (layer as { fire: (name: string, data: object) => void }).fire("click", {
      originalEvent: { stopPropagation() {} },
    });
    fired = true;
  });
  return fired;
}

function connectedIds(places: ConnectedFacility[]): string {
  return places.map((place) => `${place.osm_type}:${place.osm_id}`).join(",");
}

function clickMap(mapRef: RefObject<LeafletMap | null>, latitude: number, longitude: number) {
  const map = mapRef.current;
  if (!map) throw new Error("map was not ready");
  map.fire("click", { latlng: latLng(latitude, longitude) });
}

describe("map selection against the drainage API", () => {
  it("introduces Dhaara before opening the map", async () => {
    render(<App />);
    expect(await screen.findByTestId("welcome-screen")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Discover the journey of water." })).toBeInTheDocument();
    expect(document.querySelector(".welcome-brand .logo-globe")).toHaveTextContent("🌍");
    expect(document.querySelector(".welcome-brand .logo-leaf")).toHaveTextContent("🌿");
    expect(document.querySelector(".welcome-brand .logo-globe")).toHaveAttribute("aria-hidden", "true");
    expect(screen.getByText("See where the water goes.")).toBeInTheDocument();
    expect(screen.getByText(/drainage-screening tool, not a flood prediction or warning system/)).toBeInTheDocument();
    expect(screen.getByText(/does not say whether a place is safe/)).toBeInTheDocument();
    expect(screen.queryByTestId("boot-screen")).not.toBeInTheDocument();
    expect(screen.queryByTestId("map-prompt")).not.toBeInTheDocument();
  });

  it("sends the clicked coordinate to the trace endpoint and shows the returned path", async () => {
    const mapRef = await renderMap();
    const expected = await fetchTrace(HILLSIDE.latitude, HILLSIDE.longitude);
    const fetchSpy = vi.spyOn(globalThis, "fetch");

    clickMap(mapRef, HILLSIDE.latitude, HILLSIDE.longitude);
    expect(screen.queryByRole("button", { name: "Check this route" })).not.toBeInTheDocument();

    await screen.findByTestId("path-length");
    const start = await screen.findByTestId("path-start");
    const end = await screen.findByTestId("path-end");
    const first = expected.vertices[0];
    const last = expected.vertices[expected.vertices.length - 1];

    expect(start).toHaveAttribute("data-latitude", String(first.latitude));
    expect(start).toHaveAttribute("data-longitude", String(first.longitude));
    expect(end).toHaveAttribute("data-latitude", String(last.latitude));
    expect(end).toHaveAttribute("data-longitude", String(last.longitude));
    expect(screen.getByTestId("start-elevation")).toHaveAttribute("data-metres", String(expected.start_elevation_m));
    expect(screen.getByTestId("end-elevation")).toHaveAttribute("data-metres", String(expected.end_elevation_m));
    expect(screen.getByTestId("path-length")).toHaveAttribute("data-metres", String(expected.path_length_m));
    expect(screen.getByTestId("modified-count")).toHaveTextContent(expected.modified_cell_count.toLocaleString("en-US"));
    expect(screen.getByTestId("reached-outlet")).toHaveTextContent(expected.reached_outlet ? "Yes" : "No");
    expect(screen.getByTestId("vertex-count")).toHaveAttribute("data-count", String(expected.cell_count));
    expect(screen.getByTestId("elevation-profile")).toBeInTheDocument();
    expect(screen.getByTestId("selected-latitude")).toHaveAttribute("data-value", String(HILLSIDE.latitude));
    expect(screen.getByTestId("selected-longitude")).toHaveAttribute("data-value", String(HILLSIDE.longitude));

    const facilities = await fetchFacilities();
    await screen.findByTestId("facility-counts");
    const connectedList = await screen.findByTestId("connected-facilities");
    expect(connectedList).toHaveAttribute("data-count", String(expected.connected_facilities.length));
    expect(connectedList).toHaveAttribute("data-ids", connectedIds(expected.connected_facilities));
    for (const place of expected.connected_facilities) {
      const row = screen.getByTestId(`connected-${place.osm_type}-${place.osm_id}`);
      expect(row).toHaveAttribute("data-latitude", String(place.latitude));
      expect(row).toHaveAttribute("data-longitude", String(place.longitude));
      expect(row).toHaveAttribute("data-category", place.category);
      expect(row).toHaveAttribute("data-connected", "true");
      if (place.name) expect(row).toHaveTextContent(place.name);
    }
    expect(expected.connected_facilities.length).toBe(29);
    expect(expected.waterway_join?.osm_id).toBe(284637232);
    expect(expected.waterway_join?.name).toBeNull();
    expect(expected.waterway_join?.waterway).toBe("stream");
    expect(screen.getByTestId("waterway-detail")).toHaveTextContent("Joins mapped waterway");
    expect(screen.getByTestId("waterway-detail")).toHaveTextContent("Name not mapped");
    expect(screen.getByTestId("waterway-detail")).toHaveTextContent("OpenStreetMap way 284637232");
    expect(screen.getByTestId("waterway-detail")).toHaveTextContent(
      "This is not a measured point where water enters a river.",
    );
    expect(screen.queryByTestId("waterway-none")).not.toBeInTheDocument();
    expect(screen.getByTestId("waterway-join")).toBeInTheDocument();
    const pathLatitude = screen.getByTestId("path-start").getAttribute("data-latitude");
    mapRef.current?.eachLayer((layer) => {
      const title = (layer as { options?: { title?: string } }).options?.title;
      if (title !== "Joins mapped waterway") return;
      (layer as { fire: (name: string, data: object) => void }).fire("click", {
        originalEvent: { stopPropagation() {} },
      });
    });
    expect(screen.getByTestId("path-start")).toHaveAttribute("data-latitude", pathLatitude);
    expect(screen.getByRole("heading", { name: "Connected (29)" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Not connected (13)" })).toBeInTheDocument();
    expect(screen.getByTestId("modified-note")).toHaveTextContent(
      "These cells were raised in the terrain model so water could drain out of enclosed low areas. They are model adjustments, not observed water.",
    );
    expect(screen.getByText("Reached study boundary")).toBeInTheDocument();
    expect(screen.getByTestId("outlet-note")).toHaveTextContent(
      "Reached study boundary means the calculated path reached the edge of the study window. It is not a real-world river outlet.",
    );
    expect(screen.getByTestId("profile-surface-note")).toHaveTextContent(
      "The downhill route uses a corrected elevation model. Hollows in that model were raised so water could drain out. This chart shows the original ground height, so the line can rise in places.",
    );
    expect(screen.getByTestId("map-prompt")).toHaveTextContent(
      "Tap another place inside the dashed boundary.",
    );
    expect(screen.getByTestId("profile-elevation-unit")).toHaveTextContent("m");
    expect(screen.getByTestId("connection-status")).toHaveTextContent(
      "A solid marker means drainage meets the selected path",
    );
    expect(screen.getByTestId("connection-status")).not.toHaveTextContent("has not yet been determined");

    const gss = expected.connected_facilities.find((place) => place.name?.startsWith("GSS School"));
    const dav = facilities.features.find((feature) => feature.properties.name?.startsWith("DAV School"));
    expect(gss).toBeTruthy();
    expect(dav).toBeTruthy();
    if (dav) {
      expect(screen.getByTestId(`mapped-${dav.properties.osm_type}-${dav.properties.osm_id}`)).toHaveAttribute(
        "data-connected",
        "false",
      );
    }
    if (gss) {
      screen.getByTestId(`connected-${gss.osm_type}-${gss.osm_id}`).click();
      const detail = await screen.findByTestId("facility-detail");
      expect(detail).toHaveTextContent("measured along the selected drainage path");
      expect(detail).toHaveTextContent("stored drainage chain");
      expect(screen.getByTestId("meeting-cell")).toBeInTheDocument();
      const stored = facilities.features.find(
        (feature) => feature.properties.osm_type === gss.osm_type && feature.properties.osm_id === gss.osm_id,
      );
      const drawn: { getLatLngs: () => { lat: number; lng: number }[] }[] = [];
      mapRef.current?.eachLayer((layer) => {
        const options = (layer as { options?: { className?: string }; getLatLngs?: () => { lat: number; lng: number }[] }).options;
        const path = layer as { getLatLngs?: () => { lat: number; lng: number }[] };
        if (options?.className === "facility-chain" && path.getLatLngs) drawn.push({ getLatLngs: path.getLatLngs.bind(path) });
      });
      expect(drawn).toHaveLength(1);
      const positions = drawn[0].getLatLngs();
      expect(stored?.properties.drainage_path.length).toBeGreaterThan(1);
      expect(positions).toHaveLength(stored?.properties.drainage_path.length ?? 0);
      expect(positions[0].lng).toBeCloseTo(stored?.properties.drainage_path[0][0] ?? 0);
      expect(positions[0].lat).toBeCloseTo(stored?.properties.drainage_path[0][1] ?? 0);
      expect(screen.getByTestId("path-start")).toHaveAttribute("data-latitude", String(first.latitude));
      expect(screen.getByTestId("path-end")).toHaveAttribute("data-latitude", String(last.latitude));
    }

    const linked = new Set(expected.connected_facilities.map((place) => `${place.osm_type}:${place.osm_id}`));
    const elsewhere = facilities.features.find(
      (feature) => !linked.has(`${feature.properties.osm_type}:${feature.properties.osm_id}`),
    );
    if (elsewhere) {
      expect(
        screen.getByTestId(`mapped-${elsewhere.properties.osm_type}-${elsewhere.properties.osm_id}`),
      ).toHaveAttribute("data-connected", "false");
    } else {
      expect(screen.getByTestId("unconnected-facilities")).toHaveAttribute("data-count", "0");
    }

    const traceCall = fetchSpy.mock.calls.find((call) => String(call[0]).includes("/api/trace"));
    expect(traceCall).toBeTruthy();
    const init = traceCall?.[1] as RequestInit;
    expect(JSON.parse(String(init.body))).toEqual({
      latitude: HILLSIDE.latitude,
      longitude: HILLSIDE.longitude,
    });
    fetchSpy.mockRestore();
  });

  it("replaces the previous path when another hillside is selected", async () => {
    const mapRef = await renderMap();
    clickMap(mapRef, HILLSIDE.latitude, HILLSIDE.longitude);
    await screen.findByTestId("path-length");
    const firstStart = (await screen.findByTestId("path-start")).getAttribute("data-latitude");

    const hamirpur = await fetchTrace(HAMIRPUR.latitude, HAMIRPUR.longitude);
    clickMap(mapRef, HAMIRPUR.latitude, HAMIRPUR.longitude);

    await waitFor(() => {
      expect(screen.getByTestId("path-start")).toHaveAttribute(
        "data-latitude",
        String(hamirpur.vertices[0].latitude),
      );
    });
    expect(screen.getByTestId("path-start").getAttribute("data-latitude")).not.toBe(firstStart);
    expect(screen.getByTestId("start-elevation")).toHaveAttribute("data-metres", String(hamirpur.start_elevation_m));
    expect(screen.getByTestId("selected-latitude")).toHaveAttribute("data-value", String(HAMIRPUR.latitude));
    expect(screen.queryByText(/No hillside is selected/)).not.toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByTestId("connected-facilities")).toHaveAttribute(
        "data-ids",
        connectedIds(hamirpur.connected_facilities),
      );
    });
  });

  it("keeps the current path when the API rejects a point outside the study window", async () => {
    const mapRef = await renderMap();
    const hamirpur = await fetchTrace(HAMIRPUR.latitude, HAMIRPUR.longitude);
    clickMap(mapRef, HAMIRPUR.latitude, HAMIRPUR.longitude);
    await screen.findByTestId("path-length");
    await screen.findByTestId("path-start");

    clickMap(mapRef, OUTSIDE.latitude, OUTSIDE.longitude);

    const message = await screen.findByTestId("result-message");
    expect(message).toHaveTextContent("outside the Kunah Khad study window");
    expect(message).toHaveTextContent("No new path was drawn");
    expect(screen.getByTestId("path-start")).toHaveAttribute("data-latitude", String(hamirpur.vertices[0].latitude));
    expect(screen.getByTestId("start-elevation")).toHaveAttribute("data-metres", String(hamirpur.start_elevation_m));
    expect(screen.getByTestId("connected-facilities")).toHaveAttribute(
      "data-ids",
      connectedIds(hamirpur.connected_facilities),
    );
  });

  it("shows the loading screen only until the drainage study is ready", async () => {
    const realFetch = globalThis.fetch.bind(globalThis);
    let releaseStudy: (response: Response) => void = () => {};
    const studyGate = new Promise<Response>((resolve) => {
      releaseStudy = resolve;
    });
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      if (String(input).includes("/api/study")) return studyGate;
      return realFetch(input, init);
    });

    render(<App />);
    expect(screen.getByTestId("welcome-screen")).toBeInTheDocument();
    expect(screen.queryByTestId("boot-screen")).not.toBeInTheDocument();
    await openMap();
    expect(screen.getByTestId("boot-screen")).toHaveTextContent("Preparing the drainage map…");
    expect(screen.getByTestId("boot-screen")).toHaveTextContent("See where the water goes.");
    expect(document.querySelector(".boot-name .logo-globe")).toHaveTextContent("🌍");
    expect(document.querySelector(".boot-name .logo-leaf")).toHaveTextContent("🌿");
    expect(document.querySelector(".boot-name .logo-globe")).toHaveAttribute("aria-hidden", "true");
    expect(screen.queryByRole("heading", { name: "Dhaara धारा" })).not.toBeInTheDocument();

    const study = await realFetch(`${API_BASE}/api/study`);
    releaseStudy(study);
    expect(await screen.findByRole("heading", { name: "Dhaara धारा" })).toBeInTheDocument();
    expect(screen.queryByTestId("boot-screen")).not.toBeInTheDocument();
    fetchSpy.mockRestore();
  });

  it("shows a useful message when the drainage study cannot be loaded", async () => {
    const realFetch = globalThis.fetch.bind(globalThis);
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      if (String(input).includes("/api/study")) {
        return Promise.resolve(
          new Response(JSON.stringify({ error: "grid_not_loaded" }), {
            status: 503,
            headers: { "Content-Type": "application/json" },
          }),
        );
      }
      return realFetch(input, init);
    });

    render(<App />);
    expect(screen.getByTestId("welcome-screen")).toBeInTheDocument();
    await openMap();
    expect(await screen.findByTestId("boot-error")).toHaveTextContent("The drainage grid is not available.");
    expect(screen.getByTestId("boot-screen")).toBeInTheDocument();
    expect(screen.queryByText("Preparing the drainage map…")).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Dhaara धारा" })).not.toBeInTheDocument();
    fetchSpy.mockRestore();
  });

  it("keeps only the latest route when an older request finishes later", async () => {
    const mapRef = await renderMap();
    const hillside = await fetchTrace(HILLSIDE.latitude, HILLSIDE.longitude);
    const hamirpur = await fetchTrace(HAMIRPUR.latitude, HAMIRPUR.longitude);
    const realFetch = globalThis.fetch.bind(globalThis);
    let releaseHillside: (response: Response) => void = () => {};
    const hillsideGate = new Promise<Response>((resolve) => {
      releaseHillside = resolve;
    });
    let releaseHamirpur: (response: Response) => void = () => {};
    const hamirpurGate = new Promise<Response>((resolve) => {
      releaseHamirpur = resolve;
    });
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      if (!String(input).includes("/api/trace")) return realFetch(input, init);
      const body = JSON.parse(String((init as RequestInit).body)) as { latitude: number };
      if (Math.abs(body.latitude - HILLSIDE.latitude) < 1e-9) return hillsideGate;
      return hamirpurGate;
    });

    clickMap(mapRef, HILLSIDE.latitude, HILLSIDE.longitude);
    clickMap(mapRef, HAMIRPUR.latitude, HAMIRPUR.longitude);
    expect(await screen.findByTestId("route-pending")).toHaveTextContent("Tracing this route…");
    expect(screen.queryByTestId("path-length")).not.toBeInTheDocument();

    releaseHamirpur(jsonResponse(hamirpur));
    await waitFor(() => {
      expect(screen.getByTestId("path-start")).toHaveAttribute(
        "data-latitude",
        String(hamirpur.vertices[0].latitude),
      );
    });
    expect(screen.queryByTestId("route-pending")).not.toBeInTheDocument();
    expect(screen.getByTestId("path-length")).toHaveAttribute("data-metres", String(hamirpur.path_length_m));

    releaseHillside(jsonResponse(hillside));
    await waitFor(() => {
      expect(screen.getByTestId("path-start")).toHaveAttribute(
        "data-latitude",
        String(hamirpur.vertices[0].latitude),
      );
    });
    expect(screen.queryByTestId("route-pending")).not.toBeInTheDocument();
    expect(screen.getByTestId("path-length")).toHaveAttribute("data-metres", String(hamirpur.path_length_m));

    let releaseNext: (response: Response) => void = () => {};
    const nextGate = new Promise<Response>((resolve) => {
      releaseNext = resolve;
    });
    fetchSpy.mockImplementation((input, init) => {
      if (!String(input).includes("/api/trace")) return realFetch(input, init);
      return nextGate;
    });
    clickMap(mapRef, HILLSIDE.latitude, HILLSIDE.longitude);
    expect(await screen.findByTestId("route-pending")).toBeInTheDocument();
    expect(screen.getByText("These results are for the last checked point.")).toBeInTheDocument();
    expect(screen.getByTestId("path-length")).toHaveAttribute("data-metres", String(hamirpur.path_length_m));
    releaseNext(jsonResponse(hillside));
    await waitFor(() => {
      expect(screen.getByTestId("path-length")).toHaveAttribute("data-metres", String(hillside.path_length_m));
    });
    expect(screen.queryByTestId("boot-screen")).not.toBeInTheDocument();
    fetchSpy.mockRestore();
  });

  it("returns to the welcome page without dropping the traced route", async () => {
    const mapRef = await renderMap();
    clickMap(mapRef, HILLSIDE.latitude, HILLSIDE.longitude);
    const path = await screen.findByTestId("path-length");
    const metres = path.getAttribute("data-metres");

    fireEvent.click(screen.getByRole("button", { name: "About" }));
    expect(await screen.findByTestId("welcome-screen")).toBeInTheDocument();
    expect(screen.queryByTestId("path-length")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Explore Dhaara" }));
    expect(await screen.findByTestId("path-length")).toHaveAttribute("data-metres", metres);
    expect(mapRef.current).not.toBeNull();
  });

  it("opens a facility from its map marker without starting another trace", async () => {
    const mapRef = await renderMap();
    clickMap(mapRef, HILLSIDE.latitude, HILLSIDE.longitude);
    await screen.findByTestId("path-length");
    const pathLatitude = screen.getByTestId("path-start").getAttribute("data-latitude");
    const map = mapRef.current;
    if (!map) throw new Error("map was not ready");

    const realFetch = globalThis.fetch.bind(globalThis);
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => realFetch(input, init));
    let opened = false;
    map.eachLayer((layer) => {
      if (opened) return;
      const html = (layer as { options?: { icon?: { options?: { html?: string } } } }).options?.icon?.options?.html ?? "";
      if (!html.includes('data-connected="true"') || !html.includes("data-amenity=")) return;
      (layer as { fire: (name: string, data: object) => void }).fire("click", {
        originalEvent: { stopPropagation() {} },
      });
      opened = true;
    });
    expect(opened).toBe(true);
    expect(await screen.findByTestId("facility-detail")).toBeInTheDocument();
    expect(screen.getByTestId("path-start")).toHaveAttribute("data-latitude", pathLatitude);
    expect(fetchSpy.mock.calls.some((call) => String(call[0]).includes("/api/trace"))).toBe(false);

    expect(fireLayer(map, "Meeting cell on the selected drainage path")).toBe(true);
    expect(screen.getByTestId("path-start")).toHaveAttribute("data-latitude", pathLatitude);
    expect(fetchSpy.mock.calls.some((call) => String(call[0]).includes("/api/trace"))).toBe(false);
    fetchSpy.mockRestore();
  });
});
