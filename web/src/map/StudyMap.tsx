import { divIcon, type Map as LeafletMap } from "leaflet";
import { useEffect, useState } from "react";
import { CircleMarker, ImageOverlay, MapContainer, Marker, Polygon, Polyline, TileLayer, useMap, useMapEvents } from "react-leaflet";
import { displayFacilityName, facilityKey } from "../api";
import type { FacilityCollection, Study, TraceResponse } from "../types";
import { channelSegments, facilityMarkup, toLatLng } from "./layers";

type Props = {
  study: Study;
  trace: TraceResponse | null;
  facilities: FacilityCollection | null;
  maskUrl: string | null;
  maskVisible: boolean;
  inspectedKey: string | null;
  picked: { latitude: number; longitude: number } | null;
  framePad: { right: number; bottom: number };
  onSelect: (latitude: number, longitude: number) => void;
  onInspectFacility: (key: string) => void;
  onInspectWaterway?: () => void;
  mapRef?: { current: LeafletMap | null };
};

function MapBridge({ mapRef }: { mapRef?: { current: LeafletMap | null } }) {
  const map = useMap();
  useEffect(() => {
    if (!mapRef) return;
    mapRef.current = map;
    return () => {
      mapRef.current = null;
    };
  }, [map, mapRef]);
  return null;
}

function MapClick({ onSelect }: { onSelect: (latitude: number, longitude: number) => void }) {
  useMapEvents({
    click(event) {
      onSelect(event.latlng.lat, event.latlng.lng);
    },
  });
  return null;
}

function KeepMapSized() {
  const map = useMap();
  useEffect(() => {
    const update = () => {
      const size = map.getSize();
      if (size.x > 0 && size.y > 0) map.invalidateSize();
    };
    update();
    window.addEventListener("resize", update);
    const observer = typeof ResizeObserver === "function" ? new ResizeObserver(update) : null;
    observer?.observe(map.getContainer());
    return () => {
      window.removeEventListener("resize", update);
      observer?.disconnect();
    };
  }, [map]);
  return null;
}

function FrameRoute({
  trace,
  framePad,
}: {
  trace: TraceResponse | null;
  framePad: { right: number; bottom: number };
}) {
  const map = useMap();
  const signature = trace
    ? `${trace.path.coordinates.length}:${trace.path.coordinates[0]?.join(",")}:${framePad.right}:${framePad.bottom}`
    : "none";
  useEffect(() => {
    const size = map.getSize();
    if (size.x === 0 || size.y === 0) return;
    map.invalidateSize();
    if (!trace || trace.path.coordinates.length < 2) return;
    const latlngs = trace.path.coordinates.map(([longitude, latitude]) => [latitude, longitude] as [number, number]);
    map.fitBounds(latlngs, {
      paddingTopLeft: [36, 72],
      paddingBottomRight: [framePad.right + 24, framePad.bottom + 24],
      maxZoom: 13,
      animate: false,
    });
  }, [map, signature, trace, framePad.right, framePad.bottom]);
  return null;
}

function useMarkerScale(): { visual: number; hit: number } {
  const map = useMap();
  const [zoom, setZoom] = useState(map.getZoom());
  const [narrow, setNarrow] = useState(() => window.matchMedia?.("(max-width: 900px)")?.matches ?? false);
  useMapEvents({
    zoomend() {
      setZoom(map.getZoom());
    },
  });
  useEffect(() => {
    if (typeof window.matchMedia !== "function") return;
    const media = window.matchMedia("(max-width: 900px)");
    const onChange = () => setNarrow(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);
  const visual = zoom < 12 ? 14 : 18;
  // Keep the phone hit box under 40px. A larger box covered nearby ground and the map never received the tap.
  const hit = narrow ? 34 : visual + 10;
  return { visual, hit };
}

function stopMapClick(event: { originalEvent?: Event }) {
  event.originalEvent?.stopPropagation();
}

export function StudyMap({
  study,
  trace,
  facilities,
  maskUrl,
  maskVisible,
  inspectedKey,
  picked,
  framePad,
  onSelect,
  onInspectFacility,
  onInspectWaterway,
  mapRef,
}: Props) {
  const bounds: [[number, number], [number, number]] = [
    [study.bounds.south, study.bounds.west],
    [study.bounds.north, study.bounds.east],
  ];
  const frame: [number, number][] = [
    [study.bounds.south, study.bounds.west],
    [study.bounds.north, study.bounds.west],
    [study.bounds.north, study.bounds.east],
    [study.bounds.south, study.bounds.east],
  ];
  const segments = trace ? channelSegments(trace.vertices) : { smaller: [], larger: [] };
  const start = trace?.vertices[0];
  const end = trace?.vertices[trace.vertices.length - 1];
  const connectedKeys = new Set(
    (trace?.connected_facilities ?? []).map((place) => facilityKey(place.osm_type, place.osm_id)),
  );
  const mapped = facilities?.features ?? [];
  const ordered = [...mapped].sort((left, right) => {
    const leftKey = facilityKey(left.properties.osm_type, left.properties.osm_id);
    const rightKey = facilityKey(right.properties.osm_type, right.properties.osm_id);
    return Number(connectedKeys.has(leftKey)) - Number(connectedKeys.has(rightKey));
  });
  const inspected = mapped.find(
    (feature) => facilityKey(feature.properties.osm_type, feature.properties.osm_id) === inspectedKey,
  );
  const chain = inspected?.properties.drainage_path ?? [];
  const meeting = inspectedKey
    ? (trace?.connected_facilities ?? []).find(
        (place) => facilityKey(place.osm_type, place.osm_id) === inspectedKey,
      )
    : undefined;
  const waterway = trace?.waterway_join ?? null;
  const waterwayLine = waterway && waterway.geometry.length >= 2
    ? waterway.geometry.map(([longitude, latitude]) => toLatLng(longitude, latitude))
    : null;

  return (
    <MapContainer
      bounds={bounds}
      boundsOptions={{ padding: [28, 28] }}
      scrollWheelZoom
      className="study-map"
      aria-label="Map of the Kunah Khad study window"
    >
      <MapBridge mapRef={mapRef} />
      <KeepMapSized />
      <FrameRoute trace={trace} framePad={framePad} />
      <MapClick onSelect={onSelect} />
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {maskVisible && maskUrl ? <ImageOverlay url={maskUrl} bounds={bounds} opacity={0.9} /> : null}
      <Polygon
        positions={frame}
        pathOptions={{ color: "#245c43", weight: 1.5, dashArray: "5 7", fill: false }}
      />
      {chain.length >= 2 ? (
        <Polyline
          positions={chain.map(([longitude, latitude]) => toLatLng(longitude, latitude))}
          pathOptions={{
            className: "facility-chain",
            color: "#5c4d86",
            weight: 2.5,
            opacity: 0.95,
            dashArray: "7 6",
            lineCap: "round",
            lineJoin: "round",
            bubblingMouseEvents: false,
          }}
          eventHandlers={{ click: stopMapClick }}
        />
      ) : null}
      {waterwayLine ? (
        <Polyline
          positions={waterwayLine}
          pathOptions={{
            className: "waterway-match",
            color: "#1a4f8b",
            weight: 2.5,
            opacity: 0.9,
            dashArray: "2 7",
            lineCap: "round",
            bubblingMouseEvents: false,
          }}
          eventHandlers={{ click: stopMapClick }}
        />
      ) : null}
      {picked ? (
        <CircleMarker
          center={[picked.latitude, picked.longitude]}
          radius={8}
          pathOptions={{ color: "#245c43", weight: 3, fillColor: "#ffffff", fillOpacity: 1, bubblingMouseEvents: false }}
        />
      ) : null}
      <FacilityMarkers
        features={ordered}
        connectedKeys={connectedKeys}
        onInspectFacility={onInspectFacility}
      />
      {segments.smaller.map((positions, index) => (
        <Polyline
          key={`small-${index}`}
          positions={positions}
          pathOptions={{ color: "#3d7a62", weight: 3, opacity: 0.95, lineCap: "round", lineJoin: "round" }}
        />
      ))}
      {segments.larger.map((positions, index) => (
        <Polyline
          key={`large-${index}`}
          positions={positions}
          pathOptions={{ color: "#163e2e", weight: 4.5, opacity: 0.95, lineCap: "round", lineJoin: "round" }}
        />
      ))}
      {start ? (
        <CircleMarker
          center={[start.latitude, start.longitude]}
          radius={7}
          pathOptions={{ color: "#245c43", weight: 2, fillColor: "#f7f8f2", fillOpacity: 1, bubblingMouseEvents: false }}
          eventHandlers={{ click: stopMapClick }}
        />
      ) : null}
      {end ? (
        <CircleMarker
          center={[end.latitude, end.longitude]}
          radius={7}
          pathOptions={{ color: "#245c43", weight: 2, fillColor: "#163e2e", fillOpacity: 1, bubblingMouseEvents: false }}
          eventHandlers={{ click: stopMapClick }}
        />
      ) : null}
      {meeting ? (
        <Marker
          position={[meeting.meeting_latitude, meeting.meeting_longitude]}
          zIndexOffset={700}
          title="Meeting cell on the selected drainage path"
          icon={divIcon({
            className: "meeting-marker",
            html: `<span class="meeting-glyph" data-testid="meeting-cell"></span>`,
            iconSize: [32, 32],
            iconAnchor: [16, 16],
          })}
          eventHandlers={{ click: stopMapClick }}
        />
      ) : null}
      {waterway ? (
        <Marker
          position={[waterway.latitude, waterway.longitude]}
          zIndexOffset={800}
          title="Joins mapped waterway"
          icon={divIcon({
            className: "waterway-marker",
            html: `<span class="waterway-pin" data-testid="waterway-join"></span>`,
            iconSize: [32, 32],
            iconAnchor: [16, 22],
          })}
          eventHandlers={{
            click: (event) => {
              stopMapClick(event);
              onInspectWaterway?.();
            },
          }}
        />
      ) : null}
    </MapContainer>
  );
}

function FacilityMarkers({
  features,
  connectedKeys,
  onInspectFacility,
}: {
  features: FacilityCollection["features"];
  connectedKeys: Set<string>;
  onInspectFacility: (key: string) => void;
}) {
  const { visual, hit } = useMarkerScale();
  return (
    <>
      {features.map((feature) => {
        const [longitude, latitude] = feature.geometry.coordinates;
        const place = feature.properties;
        const key = facilityKey(place.osm_type, place.osm_id);
        const connected = connectedKeys.has(key);
        const name = `${displayFacilityName(place.name)} (${place.category})`;
        const icon = divIcon({
          className: "facility-marker",
          html: facilityMarkup(place.amenity, connected, `facility-marker-${place.osm_type}-${place.osm_id}`, visual),
          iconSize: [hit, hit],
          iconAnchor: [hit / 2, hit / 2],
        });
        return (
          <Marker
            key={`${key}-${connected ? "connected" : "mapped"}-${hit}`}
            position={[latitude, longitude]}
            icon={icon}
            title={name}
            alt={name}
            riseOnHover
            zIndexOffset={connected ? 500 : 0}
            eventHandlers={{
              click: (event) => {
                stopMapClick(event);
                onInspectFacility(key);
              },
            }}
          />
        );
      })}
    </>
  );
}
