import type { AirQualitySnapshot, HouseholdProfile, PersonalizedPlanResponse } from "../types/api";

const STORAGE_KEYS = {
  ANON_UID: "saans_anonymous_uid",
  LAST_SNAPSHOT: "saans_last_snapshot_v1",
  LAST_PLAN: "saans_last_plan_v1",
  LAST_PROFILE: "saans_last_profile_v1",
} as const;

export function getOrCreateAnonymousUid(): string {
  try {
    const existing = localStorage.getItem(STORAGE_KEYS.ANON_UID);
    if (existing && /^[a-zA-Z0-9_-]{8,64}$/.test(existing)) {
      return existing;
    }
    const randomPart = Array.from({ length: 16 }, () =>
      Math.floor(Math.random() * 16).toString(16)
    ).join("");
    const uid = `anon_${randomPart}`;
    localStorage.setItem(STORAGE_KEYS.ANON_UID, uid);
    return uid;
  } catch {
    return "anon_fallback_session";
  }
}

export function roundCoordinate(coord: number): number {
  return Math.round(coord * 100) / 100;
}

export function cacheOfflineState(
  snapshot: AirQualitySnapshot,
  plan: PersonalizedPlanResponse,
  profile: HouseholdProfile
): void {
  try {
    localStorage.setItem(STORAGE_KEYS.LAST_SNAPSHOT, JSON.stringify(snapshot));
    localStorage.setItem(STORAGE_KEYS.LAST_PLAN, JSON.stringify(plan));
    localStorage.setItem(STORAGE_KEYS.LAST_PROFILE, JSON.stringify(profile));
  } catch {
    // Ignore quota errors in restricted browsing modes
  }
}

export function loadCachedOfflineState(): {
  snapshot: AirQualitySnapshot | null;
  plan: PersonalizedPlanResponse | null;
  profile: HouseholdProfile | null;
} {
  try {
    const snapRaw = localStorage.getItem(STORAGE_KEYS.LAST_SNAPSHOT);
    const planRaw = localStorage.getItem(STORAGE_KEYS.LAST_PLAN);
    const profRaw = localStorage.getItem(STORAGE_KEYS.LAST_PROFILE);
    return {
      snapshot: snapRaw ? (JSON.parse(snapRaw) as AirQualitySnapshot) : null,
      plan: planRaw ? (JSON.parse(planRaw) as PersonalizedPlanResponse) : null,
      profile: profRaw ? (JSON.parse(profRaw) as HouseholdProfile) : null,
    };
  } catch {
    return { snapshot: null, plan: null, profile: null };
  }
}

export function clearAllLocalUserData(): void {
  try {
    localStorage.removeItem(STORAGE_KEYS.ANON_UID);
    localStorage.removeItem(STORAGE_KEYS.LAST_SNAPSHOT);
    localStorage.removeItem(STORAGE_KEYS.LAST_PLAN);
    localStorage.removeItem(STORAGE_KEYS.LAST_PROFILE);
  } catch {
    // Ignore storage removal errors
  }
}
