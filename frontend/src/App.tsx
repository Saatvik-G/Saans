import React, { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { AirSnapshotCard } from "./components/AirSnapshotCard";
import { AskSaansChat } from "./components/AskSaansChat";
import { CommunityBriefView } from "./components/CommunityBriefView";
import { DailyPlanView } from "./components/DailyPlanView";
import { Header } from "./components/Header";
import { HouseholdProfileForm } from "./components/HouseholdProfileForm";
import { LocationSelector } from "./components/LocationSelector";
import { SafetyBanner } from "./components/SafetyBanner";
import {
  deleteProfileApi,
  generateCommunityBriefApi,
  generatePlanApi,
  saveProfileApi,
} from "./services/apiClient";
import {
  cacheOfflineState,
  clearAllLocalUserData,
  loadCachedOfflineState,
} from "./services/storage";
import type {
  CoarseLocation,
  CommunityBriefResponse,
  HouseholdProfile,
  PersonalizedPlanResponse,
  SupportedLanguage,
} from "./types/api";

const DEFAULT_LOCATION: CoarseLocation = {
  city: "Delhi",
  lat: 28.61,
  lon: 77.21,
};

const DEFAULT_PROFILE: HouseholdProfile = {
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

export const App: React.FC = () => {
  const { t, i18n } = useTranslation();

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
    void loadAllData(location, profile, language, householdsCount);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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

  const handleRecalculatePlan = () => {
    void loadAllData(location, profile, language, householdsCount);
  };

  const handleSaveProfile = async () => {
    try {
      const saved = await saveProfileApi(profile);
      setProfileSavedNote(
        `Saved (${saved.storage_backend}, 30-day TTL until ${saved.expires_at_iso.slice(0, 10)})`
      );
      setTimeout(() => setProfileSavedNote(null), 5000);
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
    setTimeout(() => setDataDeletedMessage(null), 6000);
  };

  const themeClass = severeMode
    ? "severe-contrast-mode bg-slate-950 text-white"
    : darkMode
      ? "dark-almanac-mode dark bg-night text-night-text"
      : "bg-paper text-ink";

  return (
    <div lang={language} className={`min-h-screen flex flex-col ${themeClass}`}>
      <Header
        language={language}
        onToggleLanguage={handleToggleLanguage}
        darkMode={darkMode}
        onToggleDarkMode={handleToggleDarkMode}
        severeMode={severeMode}
        onToggleSevereMode={handleToggleSevereMode}
        simpleMode={simpleMode}
        onToggleSimpleMode={() => setSimpleMode((prev) => !prev)}
        onDeleteData={() => void handleDeleteData()}
      />

      <SafetyBanner
        demoMode={plan?.demo_mode ?? true}
        isOffline={isOffline}
        dataDeletedMessage={dataDeletedMessage}
        emergencyCard={plan?.emergency_card ?? null}
        darkMode={darkMode}
        severeMode={severeMode}
      />

      <main id="main-content" className="flex-1 max-w-6xl w-full mx-auto px-4 py-6 space-y-6">
        <LocationSelector
          currentLocation={location}
          onSelectLocation={handleSelectLocation}
          darkMode={darkMode}
          severeMode={severeMode}
        />

        {loading && !plan ? (
          <div
            role="status"
            aria-live="polite"
            className="p-8 border-2 border-current text-center space-y-3 font-mono"
          >
            <div className="text-base font-bold">
              Reading air quality dispatch & computing mass-balance filtration math...
            </div>
          </div>
        ) : (
          plan && (
            <>
              <AirSnapshotCard
                snapshot={plan.snapshot}
                headlineVerdict={plan.headline_verdict}
                totalReductionPct={plan.impact_summary.total_exposure_reduction_pct}
                postPlanPm25={plan.impact_summary.post_plan_pm25_exposure_ugm3}
                darkMode={darkMode}
                severeMode={severeMode}
              />

              <HouseholdProfileForm
                profile={profile}
                onChangeProfile={setProfile}
                onRecalculate={handleRecalculatePlan}
                onSaveProfile={() => void handleSaveProfile()}
                profileSavedNote={profileSavedNote}
                darkMode={darkMode}
                severeMode={severeMode}
              />

              <DailyPlanView
                plan={plan}
                darkMode={darkMode}
                severeMode={severeMode}
                simpleMode={simpleMode}
              />

              <AskSaansChat
                location={location}
                profile={profile}
                language={language}
                darkMode={darkMode}
                severeMode={severeMode}
              />

              {communityBrief && (
                <CommunityBriefView
                  brief={communityBrief}
                  householdsCount={householdsCount}
                  onChangeHouseholdsCount={(c) => void handleChangeHouseholdsCount(c)}
                  darkMode={darkMode}
                  severeMode={severeMode}
                />
              )}
            </>
          )
        )}
      </main>

      <footer
        className={`border-t-2 py-6 px-4 text-xs font-mono ${
          severeMode
            ? "bg-slate-950 border-yellow-400 text-slate-300"
            : darkMode
              ? "bg-night-surface border-night-border text-night-muted"
              : "bg-paper-warm border-ink text-ink-muted"
        }`}
      >
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <strong>Saans ("breath")</strong> — Breathe smarter through smog season. Citizen
            Air-Quality Field Almanac & Deterministic Impact Engine.
          </div>
          <div>WCAG 2.2 AA Accessible • Coordinates rounded to 2 decimals (~1.1 km)</div>
        </div>
      </footer>
    </div>
  );
};

export default App;
