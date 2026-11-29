import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  deleteProfileApi,
  generateCommunityBriefApi,
  generatePlanApi,
  saveProfileApi,
} from "../services/apiClient";
import {
  cacheOfflineState,
  clearAllLocalUserData,
  loadCachedOfflineState,
} from "../services/storage";
import type {
  CoarseLocation,
  CommunityBriefResponse,
  HouseholdProfile,
  PersonalizedPlanResponse,
  SupportedLanguage,
} from "../types/api";

const PROFILE_TOAST_MS = 5000;
const DELETE_TOAST_MS = 6000;

export const DEFAULT_LOCATION: CoarseLocation = {
  city: "Delhi",
  lat: 28.61,
  lon: 77.21,
};

export const DEFAULT_PROFILE: HouseholdProfile = {
  city: "Delhi",
  household_size: 4,
  has_children_under_5: true,
  has_elderly: false,
  has_sensitive_member: false,
  commute_mode: "two_wheeler",
  daily_commute_km: 16.0,
  has_purifier: false,
  room_area_sqft: 150.0,
  windows_sealed: false,
  cooking_fuel: "lpg",
  budget_band: "low",
  can_work_from_home: false,
};

export function useSaansAlmanac() {
  const { t, i18n } = useTranslation();
  const initializedRef = useRef(false);

  const [language, setLanguage] = useState<SupportedLanguage>("en");
  const [darkMode, setDarkMode] = useState(false);
  const [severeMode, setSevereMode] = useState(false);
  const [simpleMode, setSimpleMode] = useState(false);
  const [location, setLocation] = useState<CoarseLocation>(DEFAULT_LOCATION);
  const [profile, setProfile] = useState<HouseholdProfile>(DEFAULT_PROFILE);
  const [plan, setPlan] = useState<PersonalizedPlanResponse | null>(null);
  const [communityBrief, setCommunityBrief] = useState<CommunityBriefResponse | null>(null);
  const [householdsCount, setHouseholdsCount] = useState<number>(100);
  const [loading, setLoading] = useState<boolean>(true);
  const [isOffline, setIsOffline] = useState<boolean>(false);
  const [profileSavedNote, setProfileSavedNote] = useState<string | null>(null);
  const [dataDeletedMessage, setDataDeletedMessage] = useState<string | null>(null);

  const loadAllData = useCallback(
    async (
      targetLoc: CoarseLocation,
      targetProf: HouseholdProfile,
      targetLang: SupportedLanguage,
      targetHouseholds: number
    ) => {
      setLoading(true);
      try {
        const [planResp, briefResp] = await Promise.all([
          generatePlanApi(targetLoc, targetProf, targetLang),
          generateCommunityBriefApi(targetLoc, targetHouseholds, targetLang),
        ]);
        setPlan(planResp);
        setCommunityBrief(briefResp);
        setIsOffline(false);
        cacheOfflineState(planResp.snapshot, planResp, targetProf);
      } catch {
        const cached = loadCachedOfflineState();
        if (cached.plan) {
          setPlan(cached.plan);
          setIsOffline(true);
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (initializedRef.current) return;
    initializedRef.current = true;
    void loadAllData(DEFAULT_LOCATION, DEFAULT_PROFILE, "en", 100);
  }, [loadAllData]);

  const handleToggleLanguage = () => {
    const nextLang: SupportedLanguage = language === "en" ? "hi" : "en";
    setLanguage(nextLang);
    void i18n.changeLanguage(nextLang);
    document.documentElement.lang = nextLang;
    void loadAllData(location, profile, nextLang, householdsCount);
  };

  const handleToggleDarkMode = () => {
    setDarkMode((prev) => {
      const next = !prev;
      if (next) setSevereMode(false);
      return next;
    });
  };

  const handleToggleSevereMode = () => {
    setSevereMode((prev) => {
      const next = !prev;
      if (next) setDarkMode(false);
      return next;
    });
  };

  const handleSelectLocation = (newLoc: CoarseLocation) => {
    const updatedProf = { ...profile, city: newLoc.city };
    setLocation(newLoc);
    setProfile(updatedProf);
    void loadAllData(newLoc, updatedProf, language, householdsCount);
  };

  const handleSaveProfile = async () => {
    try {
      const saved = await saveProfileApi(profile);
      setProfileSavedNote(
        `Saved (${saved.storage_backend}, 30-day TTL until ${saved.expires_at_iso.slice(0, 10)})`
      );
      setTimeout(() => setProfileSavedNote(null), PROFILE_TOAST_MS);
    } catch {
      setProfileSavedNote("Saved locally in browser.");
    }
  };

  const handleChangeHouseholdsCount = async (count: number) => {
    setHouseholdsCount(count);
    try {
      const briefResp = await generateCommunityBriefApi(location, count, language);
      setCommunityBrief(briefResp);
    } catch {
      // Keep last brief if offline
    }
  };

  const handleDeleteData = async () => {
    clearAllLocalUserData();
    try {
      await deleteProfileApi();
    } catch {
      // Ignore if offline
    }
    setProfile(DEFAULT_PROFILE);
    setDataDeletedMessage(t("app.dataDeletedNotice"));
    setTimeout(() => setDataDeletedMessage(null), DELETE_TOAST_MS);
  };

  return {
    language,
    darkMode,
    severeMode,
    simpleMode,
    setSimpleMode,
    location,
    profile,
    setProfile,
    plan,
    communityBrief,
    householdsCount,
    loading,
    isOffline,
    profileSavedNote,
    dataDeletedMessage,
    handleToggleLanguage,
    handleToggleDarkMode,
    handleToggleSevereMode,
    handleSelectLocation,
    handleRecalculatePlan: () => void loadAllData(location, profile, language, householdsCount),
    handleSaveProfile: () => void handleSaveProfile(),
    handleChangeHouseholdsCount: (c: number) => void handleChangeHouseholdsCount(c),
    handleDeleteData: () => void handleDeleteData(),
  };
}
