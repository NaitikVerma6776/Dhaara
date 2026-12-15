import type { FacilityCollection, Study, TraceResponse } from "./types";

const configured = import.meta.env.VITE_API_BASE;
export const API_BASE = typeof configured === "string" ? configured.replace(/\/$/, "") : "";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string) {
    super(code);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

async function readError(response: Response): Promise<ApiError> {
  let code = "request_failed";
  try {
    const body = (await response.json()) as { error?: string };
    if (body.error) code = body.error;
  } catch {
    code = "request_failed";
  }
  return new ApiError(response.status, code);
}

export async function fetchStudy(signal?: AbortSignal): Promise<Study> {
  const response = await fetch(`${API_BASE}/api/study`, { signal });
  if (!response.ok) throw await readError(response);
  return (await response.json()) as Study;
}

export async function fetchTrace(
  latitude: number,
  longitude: number,
  signal?: AbortSignal,
): Promise<TraceResponse> {
  const response = await fetch(`${API_BASE}/api/trace`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ latitude, longitude }),
    signal,
  });
  if (!response.ok) throw await readError(response);
  const body = (await response.json()) as TraceResponse;
  if (!body.path || !Array.isArray(body.path.coordinates) || body.path.coordinates.length === 0) {
    throw new ApiError(response.status, "empty_path");
  }
  return body;
}

export async function fetchFacilities(signal?: AbortSignal): Promise<FacilityCollection> {
  const response = await fetch(`${API_BASE}/api/facilities`, { signal });
  if (!response.ok) throw await readError(response);
  return (await response.json()) as FacilityCollection;
}

export function filledMaskEndpoint(): string {
  return `${API_BASE}/api/filled-mask`;
}

export function describeFailure(error: unknown, latitude?: number, longitude?: number): string {
  if (error instanceof DOMException && error.name === "AbortError") return "";
  if (error instanceof ApiError) {
    if (error.code === "outside_study_area") {
      const where =
        latitude !== undefined && longitude !== undefined
          ? `${formatCoordPair(latitude, longitude)} is outside the Kunah Khad study window. `
          : "That point is outside the Kunah Khad study window. ";
      return `${where}No new path was drawn.`;
    }
    if (error.code === "missing_elevation") {
      return "The selected cell has no elevation. No path was drawn.";
    }
    if (error.code === "invalid_coordinates") {
      return "That selection could not be read as a coordinate.";
    }
    if (error.code === "grid_not_loaded" || error.status === 503) {
      return "The drainage grid is not available.";
    }
    if (error.code === "empty_path") {
      return "No drainage path was returned for that cell.";
    }
    if (error.code === "facilities_not_loaded") {
      return "Mapped facilities are not available.";
    }
  }
  return "The drainage service could not be reached.";
}

export function formatCoordPair(latitude: number, longitude: number): string {
  return `${formatLatitude(latitude)}, ${formatLongitude(longitude)}`;
}

export function formatLatitude(value: number): string {
  const hemisphere = value >= 0 ? "N" : "S";
  return `${Math.abs(value).toFixed(5)}° ${hemisphere}`;
}

export function formatLongitude(value: number): string {
  const hemisphere = value >= 0 ? "E" : "W";
  return `${Math.abs(value).toFixed(5)}° ${hemisphere}`;
}

export function formatElevation(metres: number): string {
  return `${metres.toFixed(1)} m`;
}

export function facilityKey(osmType: string, osmId: number): string {
  return `${osmType}:${osmId}`;
}

export function displayFacilityName(name: string | null): string {
  return name && name.trim() ? name : "Name not mapped";
}

export function formatLength(metres: number): string {
  if (metres >= 1000) {
    const kilometres = metres / 1000;
    return `${kilometres.toFixed(2)} km (${Math.round(metres).toLocaleString("en-US")} m)`;
  }
  return `${metres.toFixed(1)} m`;
}
