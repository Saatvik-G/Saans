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

function getHeaders(): HeadersInit {
  return {
    "Content-Type": "application/json",
    "X-Anonymous-UID": getOrCreateAnonymousUid(),
  };
}

export async function searchLocationsApi(query: string): Promise<LocationSearchResponse> {
  const params = new URLSearchParams({ q: query.trim() });
  const res = await fetch(`/api/v1/locations?${params.toString()}`, {
    headers: getHeaders(),
  });
  if (!res.ok) {
    throw new Error(`Location search failed: ${res.status}`);
  }
  return (await res.json()) as LocationSearchResponse;
}

export async function fetchAirSnapshotApi(location: CoarseLocation): Promise<AirQualitySnapshot> {
  const lat = roundCoordinate(location.lat);
  const lon = roundCoordinate(location.lon);
  const params = new URLSearchParams({
    lat: lat.toFixed(2),
    lon: lon.toFixed(2),
    city: location.city,
  });
  const res = await fetch(`/api/v1/air?${params.toString()}`, {
    headers: getHeaders(),
  });
  if (!res.ok) {
    throw new Error(`Air snapshot fetch failed: ${res.status}`);
  }
  return (await res.json()) as AirQualitySnapshot;
}

export async function generatePlanApi(
  location: CoarseLocation,
  profile: HouseholdProfile,
  language: SupportedLanguage
): Promise<PersonalizedPlanResponse> {
  const safeLocation: CoarseLocation = {
    city: location.city,
    lat: roundCoordinate(location.lat),
    lon: roundCoordinate(location.lon),
  };
  const res = await fetch("/api/v1/plan", {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({
      location: safeLocation,
      profile: { ...profile, city: safeLocation.city },
      language,
    }),
  });
  if (!res.ok) {
    throw new Error(`Plan generation failed: ${res.status}`);
  }
  return (await res.json()) as PersonalizedPlanResponse;
}

export async function generateCommunityBriefApi(
  location: CoarseLocation,
  participatingHouseholds: number,
  language: SupportedLanguage
): Promise<CommunityBriefResponse> {
  const safeLocation: CoarseLocation = {
    city: location.city,
    lat: roundCoordinate(location.lat),
    lon: roundCoordinate(location.lon),
  };
  const res = await fetch("/api/v1/community-brief", {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({
      location: safeLocation,
      participating_households: participatingHouseholds,
      avg_commute_Shift_km_per_day: 12.0,
      language,
    }),
  });
  if (!res.ok) {
    throw new Error(`Community brief request failed: ${res.status}`);
  }
  return (await res.json()) as CommunityBriefResponse;
}

export async function saveProfileApi(profile: HouseholdProfile): Promise<ProfileRecordResponse> {
  const res = await fetch("/api/v1/profile", {
    method: "PUT",
    headers: getHeaders(),
    body: JSON.stringify(profile),
  });
  if (!res.ok) {
    throw new Error(`Profile save failed: ${res.status}`);
  }
  return (await res.json()) as ProfileRecordResponse;
}

export async function deleteProfileApi(): Promise<DeleteProfileResponse> {
  const res = await fetch("/api/v1/profile", {
    method: "DELETE",
    headers: getHeaders(),
  });
  if (!res.ok) {
    throw new Error(`Profile delete failed: ${res.status}`);
  }
  return (await res.json()) as DeleteProfileResponse;
}

export async function streamChatApi(
  question: string,
  location: CoarseLocation,
  profile: HouseholdProfile,
  language: SupportedLanguage,
  onChunk: (textChunk: string) => void
): Promise<void> {
  const safeLocation: CoarseLocation = {
    city: location.city,
    lat: roundCoordinate(location.lat),
    lon: roundCoordinate(location.lon),
  };
  const res = await fetch("/api/v1/chat", {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({
      question,
      location: safeLocation,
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

  let reading = true;
  while (reading) {
    const { value, done } = await reader.read();
    if (done) {
      reading = false;
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed.startsWith("data:")) continue;
      const payloadStr = trimmed.slice(5).trim();
      if (payloadStr === "[DONE]") return;
      try {
        const parsed = JSON.parse(payloadStr) as { text?: string };
        if (parsed.text) {
          onChunk(parsed.text);
        }
      } catch {
        // Ignore partial SSE frame
      }
    }
  }
}
