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

  return (
    <div
      lang={language}
      className={`min-h-screen flex flex-col ${
        severeMode ? "severe-contrast-mode bg-slate-950 text-white" : "bg-slate-50 text-slate-900"
      }`}
    >
      <Header
        language={language}
        onToggleLanguage={handleToggleLanguage}
        severeMode={severeMode}
        onToggleSevereMode={() => setSevereMode((prev) => !prev)}
        simpleMode={simpleMode}
        onToggleSimpleMode={() => setSimpleMode((prev) => !prev)}
        onDeleteData={() => void handleDeleteData()}
      />

      <SafetyBanner
        demoMode={plan?.demo_mode ?? true}
        isOffline={isOffline}
        dataDeletedMessage={dataDeletedMessage}
        emergencyCard={plan?.emergency_card ?? null}
        severeMode={severeMode}
      />

      <main id="main-content" className="flex-1 max-w-6xl w-full mx-auto px-4 py-6 space-y-6">
        <LocationSelector
          currentLocation={location}
          onSelectLocation={handleSelectLocation}
          severeMode={severeMode}
        />

        {loading && !plan ? (
          <div
            role="status"
            aria-live="polite"
            className="p-8 rounded-2xl border border-slate-200 bg-white text-center space-y-3"
          >
            <div className="text-base font-bold">
              Loading live air quality snapshot & deterministic impact calculations...
            </div>
          </div>
        ) : (
          plan && (
            <>
              <AirSnapshotCard
                snapshot={plan.snapshot}
                headlineVerdict={plan.headline_verdict}
                severeMode={severeMode}
              />

              <HouseholdProfileForm
                profile={profile}
                onChangeProfile={setProfile}
                onRecalculate={handleRecalculatePlan}
                onSaveProfile={() => void handleSaveProfile()}
                profileSavedNote={profileSavedNote}
                severeMode={severeMode}
              />

              <DailyPlanView plan={plan} severeMode={severeMode} simpleMode={simpleMode} />

              <AskSaansChat
                location={location}
                profile={profile}
                language={language}
                severeMode={severeMode}
              />

              {communityBrief && (
                <CommunityBriefView
                  brief={communityBrief}
                  householdsCount={householdsCount}
                  onChangeHouseholdsCount={(c) => void handleChangeHouseholdsCount(c)}
                  severeMode={severeMode}
                />
              )}
            </>
          )
        )}
      </main>

      <footer
        className={`border-t py-6 px-4 text-xs ${
          severeMode
            ? "bg-slate-950 border-slate-800 text-slate-300"
            : "bg-white border-slate-200 text-slate-600"
        }`}
      >
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <strong>Saans ("breath")</strong> — Breathe smarter through smog season. Powered by
            Deterministic Impact Engine & Google Gemini 2.5 Flash.
          </div>
          <div>WCAG 2.2 AA Accessible • Coordinates rounded to 2 decimals (~1.1 km)</div>
        </div>
      </footer>
    </div>
  );
};

export default App;
