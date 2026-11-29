import type {
  AirQualitySnapshot,
  CoarseLocation,
  CommunityBriefResponse,
  DeleteProfileResponse,
  HouseholdProfile,
  LocationSearchResponse,
  PersonalizedPlanResponse,
  ProfileRecordResponse,
  SupportedLanguage,
} from "../types/api";
import { getOrCreateAnonymousUid, roundCoordinate } from "./storage";

const DEFAULT_COMMUNITY_COMMUTE_KM = 12.0;

function getHeaders(): HeadersInit {
  return {
    "Content-Type": "application/json",
    "X-Anonymous-UID": getOrCreateAnonymousUid(),
  };
}

function toCoarseLocation(location: CoarseLocation): CoarseLocation {
  return {
    city: location.city,
    lat: roundCoordinate(location.lat),
    lon: roundCoordinate(location.lon),
  };
}

async function requestJson<T>(url: string, label: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, { ...init, headers: getHeaders() });
  if (!res.ok) {
    throw new Error(`${label} failed: ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function searchLocationsApi(query: string): Promise<LocationSearchResponse> {
  const params = new URLSearchParams({ q: query.trim() });
  return requestJson<LocationSearchResponse>(
    `/api/v1/locations?${params.toString()}`,
    "Location search"
  );
}

export async function fetchAirSnapshotApi(location: CoarseLocation): Promise<AirQualitySnapshot> {
  const safe = toCoarseLocation(location);
  const params = new URLSearchParams({
    lat: safe.lat.toFixed(2),
    lon: safe.lon.toFixed(2),
    city: safe.city,
  });
  return requestJson<AirQualitySnapshot>(`/api/v1/air?${params.toString()}`, "Air snapshot fetch");
}

export async function generatePlanApi(
  location: CoarseLocation,
  profile: HouseholdProfile,
  language: SupportedLanguage
): Promise<PersonalizedPlanResponse> {
  const safeLocation = toCoarseLocation(location);
  return requestJson<PersonalizedPlanResponse>("/api/v1/plan", "Plan generation", {
    method: "POST",
    body: JSON.stringify({
      location: safeLocation,
      profile: { ...profile, city: safeLocation.city },
      language,
    }),
  });
}

export async function generateCommunityBriefApi(
  location: CoarseLocation,
  participatingHouseholds: number,
  language: SupportedLanguage
): Promise<CommunityBriefResponse> {
  return requestJson<CommunityBriefResponse>("/api/v1/community-brief", "Community brief request", {
    method: "POST",
    body: JSON.stringify({
      location: toCoarseLocation(location),
      participating_households: participatingHouseholds,
      avg_commute_Shift_km_per_day: DEFAULT_COMMUNITY_COMMUTE_KM,
      language,
    }),
  });
}

export async function saveProfileApi(profile: HouseholdProfile): Promise<ProfileRecordResponse> {
  return requestJson<ProfileRecordResponse>("/api/v1/profile", "Profile save", {
    method: "PUT",
    body: JSON.stringify(profile),
  });
}

export async function deleteProfileApi(): Promise<DeleteProfileResponse> {
  return requestJson<DeleteProfileResponse>("/api/v1/profile", "Profile delete", {
    method: "DELETE",
  });
}

function parseSseDataLine(line: string): { done: boolean; text: string | null } {
  const trimmed = line.trim();
  if (!trimmed.startsWith("data:")) return { done: false, text: null };
  const payloadStr = trimmed.slice(5).trim();
  if (payloadStr === "[DONE]") return { done: true, text: null };
  try {
    const parsed = JSON.parse(payloadStr) as { text?: string };
    return { done: false, text: parsed.text ?? null };
  } catch {
    return { done: false, text: null };
  }
}

export async function streamChatApi(
  question: string,
  location: CoarseLocation,
  profile: HouseholdProfile,
  language: SupportedLanguage,
  onChunk: (textChunk: string) => void
): Promise<void> {
  const res = await fetch("/api/v1/chat", {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({
      question,
      location: toCoarseLocation(location),
      profile,
      language,
    }),
  });
  if (!res.ok || !res.body) {
    throw new Error(`Chat stream failed: ${res.status}`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      const frame = parseSseDataLine(line);
      if (frame.done) return;
      if (frame.text) onChunk(frame.text);
    }
  }
}
