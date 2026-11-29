import React from "react";
import { useTranslation } from "react-i18next";
import type { BudgetBand, CommuteMode, CookingFuel, HouseholdProfile } from "../types/api";
import {
  BUTTON_BASE,
  INPUT_SURFACE,
  PANEL_SURFACE,
  themed,
  type ThemeFlags,
  type ThemeVariants,
} from "../utils/theme";
import { ProfileFlagsFieldset } from "./ProfileFlagsFieldset";
import { NumberField, SelectField } from "./ProfileFormFields";

interface HouseholdProfileFormProps {
  profile: HouseholdProfile;
  onChangeProfile: (updated: HouseholdProfile) => void;
  onRecalculate: () => void;
  onSaveProfile: () => void;
  profileSavedNote: string | null;
  darkMode: boolean;
  severeMode: boolean;
}

const COMMUTE_MODES: readonly CommuteMode[] = ["two_wheeler", "car", "bus", "metro", "walk"];
const BUDGET_BANDS: readonly BudgetBand[] = ["zero", "low", "moderate"];
const COOKING_FUELS: readonly CookingFuel[] = ["lpg", "induction", "biomass"];

const SUBMIT_BUTTON: ThemeVariants = {
  severe: "bg-yellow-400 text-slate-950 border-yellow-400 hover:bg-yellow-300",
  dark: "bg-teal-400 text-slate-950 border-teal-400 hover:bg-teal-300",
  light: "bg-ink text-paper border-ink hover:bg-ink-muted",
};

const SAVE_BUTTON: ThemeVariants = {
  severe: "border-slate-500 bg-slate-800 text-white hover:bg-slate-700",
  dark: "border-night-border bg-night text-night-text hover:bg-slate-800",
  light: "border-ink bg-paper text-ink hover:bg-paper-warm",
};

export const HouseholdProfileForm: React.FC<HouseholdProfileFormProps> = ({
  profile,
  onChangeProfile,
  onRecalculate,
  onSaveProfile,
  profileSavedNote,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const theme: ThemeFlags = { darkMode, severeMode };

  const updateField = <K extends keyof HouseholdProfile>(key: K, value: HouseholdProfile[K]) => {
    onChangeProfile({ ...profile, [key]: value });
  };

  const inputClass = `w-full min-h-[44px] px-3 py-2 border text-sm font-mono ${themed(INPUT_SURFACE, theme)}`;
  const toOptions = <T extends string>(values: readonly T[], prefix: string) =>
    values.map((value) => ({ value, label: t(`${prefix}.${value}`) }));

  return (
    <section
      aria-labelledby="profile-form-heading"
      className={`p-6 border-2 ${themed(PANEL_SURFACE, theme)}`}
    >
      <div className="border-b pb-3 border-current/20">
        <h2 id="profile-form-heading" className="font-serif text-lg md:text-xl font-bold">
          {t("profile.heading")}
        </h2>
        <p className="text-xs mt-0.5 opacity-85">{t("profile.subheading")}</p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          onRecalculate();
        }}
        className="mt-4 space-y-4"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <NumberField
            id="input-household-size"
            label={t("profile.householdSize")}
            value={profile.household_size}
            min={1}
            max={25}
            fallback={1}
            inputClass={inputClass}
            onChange={(v) => updateField("household_size", v)}
          />
          <SelectField
            id="select-commute-mode"
            label={t("profile.commuteMode")}
            value={profile.commute_mode}
            options={toOptions(COMMUTE_MODES, "profile.modes")}
            inputClass={inputClass}
            onChange={(v) => updateField("commute_mode", v)}
          />
          <NumberField
            id="input-room-area"
            label={t("profile.roomArea")}
            value={profile.room_area_sqft}
            min={50}
            max={2000}
            step={10}
            fallback={150}
            inputClass={inputClass}
            onChange={(v) => updateField("room_area_sqft", v)}
          />
          <SelectField
            id="select-budget-band"
            label={t("profile.budgetBand")}
            value={profile.budget_band}
            options={toOptions(BUDGET_BANDS, "profile.budgets")}
            inputClass={inputClass}
            onChange={(v) => updateField("budget_band", v)}
          />
          <SelectField
            id="select-cooking-fuel"
            label={t("profile.cookingFuel")}
            value={profile.cooking_fuel}
            options={toOptions(COOKING_FUELS, "profile.fuels")}
            inputClass={inputClass}
            onChange={(v) => updateField("cooking_fuel", v)}
          />
          <NumberField
            id="input-commute-km"
            label={t("profile.commuteKm")}
            value={profile.daily_commute_km}
            min={0}
            max={200}
            fallback={0}
            inputClass={inputClass}
            onChange={(v) => updateField("daily_commute_km", v)}
          />
        </div>

        <ProfileFlagsFieldset
          profile={profile}
          onToggleFlag={(k, checked) => updateField(k, checked)}
        />

        <div className="flex flex-wrap items-center gap-3 pt-2">
          <button
            type="submit"
            data-testid="recalculate-plan-btn"
            className={`${BUTTON_BASE} px-5 py-2.5 border-2 ${themed(SUBMIT_BUTTON, theme)}`}
          >
            {t("profile.updatePlanBtn")}
          </button>
          <button
            type="button"
            onClick={onSaveProfile}
            className={`${BUTTON_BASE} px-4 py-2.5 border ${themed(SAVE_BUTTON, theme)}`}
          >
            {t("profile.saveProfileBtn")}
          </button>
          {profileSavedNote && (
            <span role="status" className="text-xs font-mono font-bold">
              {profileSavedNote}
            </span>
          )}
        </div>
      </form>
    </section>
  );
};
