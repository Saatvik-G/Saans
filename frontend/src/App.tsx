import React from "react";
import { AirSnapshotCard } from "./components/AirSnapshotCard";
import { AskSaansChat } from "./components/AskSaansChat";
import { CommunityBriefView } from "./components/CommunityBriefView";
import { DailyPlanView } from "./components/DailyPlanView";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { Header } from "./components/Header";
import { HouseholdProfileForm } from "./components/HouseholdProfileForm";
import { LocationSelector } from "./components/LocationSelector";
import { SafetyBanner } from "./components/SafetyBanner";
import { useSaansAlmanac } from "./hooks/useSaansAlmanac";
import { themed, type ThemeFlags, type ThemeVariants } from "./utils/theme";

const APP_SHELL_THEME: ThemeVariants = {
  severe: "severe-contrast-mode bg-slate-950 text-white",
  dark: "dark-almanac-mode dark bg-night text-night-text",
  light: "bg-paper text-ink",
};

const FOOTER_THEME: ThemeVariants = {
  severe: "bg-slate-950 border-yellow-400 text-slate-300",
  dark: "bg-night-surface border-night-border text-night-muted",
  light: "bg-paper-warm border-ink text-ink-muted",
};

export const App: React.FC = () => {
  const state = useSaansAlmanac();
  const theme: ThemeFlags = { darkMode: state.darkMode, severeMode: state.severeMode };

  return (
    <ErrorBoundary>
      <div
        lang={state.language}
        className={`min-h-screen flex flex-col ${themed(APP_SHELL_THEME, theme)}`}
      >
        <Header
          language={state.language}
          onToggleLanguage={state.handleToggleLanguage}
          darkMode={state.darkMode}
          onToggleDarkMode={state.handleToggleDarkMode}
          severeMode={state.severeMode}
          onToggleSevereMode={state.handleToggleSevereMode}
          simpleMode={state.simpleMode}
          onToggleSimpleMode={() => state.setSimpleMode((prev) => !prev)}
          onDeleteData={state.handleDeleteData}
        />

        <SafetyBanner
          demoMode={state.plan?.demo_mode ?? true}
          isOffline={state.isOffline}
          dataDeletedMessage={state.dataDeletedMessage}
          emergencyCard={state.plan?.emergency_card ?? null}
          darkMode={state.darkMode}
          severeMode={state.severeMode}
        />

        <main id="main-content" className="flex-1 max-w-6xl w-full mx-auto px-4 py-6 space-y-6">
          <LocationSelector
            currentLocation={state.location}
            onSelectLocation={state.handleSelectLocation}
            darkMode={state.darkMode}
            severeMode={state.severeMode}
          />

          {state.loading && !state.plan ? (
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
            state.plan && (
              <>
                <AirSnapshotCard
                  snapshot={state.plan.snapshot}
                  headlineVerdict={state.plan.headline_verdict}
                  totalReductionPct={state.plan.impact_summary.total_exposure_reduction_pct}
                  postPlanPm25={state.plan.impact_summary.post_plan_pm25_exposure_ugm3}
                  darkMode={state.darkMode}
                  severeMode={state.severeMode}
                />

                <HouseholdProfileForm
                  profile={state.profile}
                  onChangeProfile={state.setProfile}
                  onRecalculate={state.handleRecalculatePlan}
                  onSaveProfile={state.handleSaveProfile}
                  profileSavedNote={state.profileSavedNote}
                  darkMode={state.darkMode}
                  severeMode={state.severeMode}
                />

                <DailyPlanView
                  plan={state.plan}
                  darkMode={state.darkMode}
                  severeMode={state.severeMode}
                  simpleMode={state.simpleMode}
                />

                <AskSaansChat
                  location={state.location}
                  profile={state.profile}
                  language={state.language}
                  darkMode={state.darkMode}
                  severeMode={state.severeMode}
                />

                {state.communityBrief && (
                  <CommunityBriefView
                    brief={state.communityBrief}
                    householdsCount={state.householdsCount}
                    onChangeHouseholdsCount={state.handleChangeHouseholdsCount}
                    darkMode={state.darkMode}
                    severeMode={state.severeMode}
                  />
                )}
              </>
            )
          )}
        </main>

        <footer className={`border-t-2 py-6 px-4 text-xs font-mono ${themed(FOOTER_THEME, theme)}`}>
          <div className="max-w-6xl mx-auto flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div>
              <strong>Saans ("breath")</strong> — Breathe smarter through smog season. Citizen
              Air-Quality Field Almanac & Deterministic Impact Engine.
            </div>
            <div>WCAG 2.2 AA Accessible • Coordinates rounded to 2 decimals (~1.1 km)</div>
          </div>
        </footer>
      </div>
    </ErrorBoundary>
  );
};

export default App;
