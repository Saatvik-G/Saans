import React from "react";
import { useTranslation } from "react-i18next";
import type { BudgetBand, CommuteMode, CookingFuel, HouseholdProfile } from "../types/api";

interface HouseholdProfileFormProps {
  profile: HouseholdProfile;
  onChangeProfile: (updated: HouseholdProfile) => void;
  onRecalculate: () => void;
  onSaveProfile: () => void;
  profileSavedNote: string | null;
  severeMode: boolean;
}

export const HouseholdProfileForm: React.FC<HouseholdProfileFormProps> = ({
  profile,
  onChangeProfile,
  onRecalculate,
  onSaveProfile,
  profileSavedNote,
  severeMode,
}) => {
  const { t } = useTranslation();

  const updateField = <K extends keyof HouseholdProfile>(key: K, value: HouseholdProfile[K]) => {
    onChangeProfile({
      ...profile,
      [key]: value,
    });
  };

  return (
    <section
      aria-labelledby="profile-form-heading"
      className={`p-6 rounded-2xl border shadow-sm ${
        severeMode
          ? "bg-slate-900 border-slate-700 text-white"
          : "bg-white border-slate-200 text-slate-900"
      }`}
    >
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-2">
        <div>
          <h2 id="profile-form-heading" className="text-lg font-bold">
            🏠 {t("profile.heading")}
          </h2>
          <p className={`text-xs mt-0.5 ${severeMode ? "text-slate-300" : "text-slate-600"}`}>
            {t("profile.subheading")}
          </p>
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          onRecalculate();
        }}
        className="mt-4 space-y-4"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label htmlFor="input-household-size" className="block text-xs font-bold mb-1">
              {t("profile.householdSize")}
            </label>
            <input
              id="input-household-size"
              type="number"
              min={1}
              max={25}
              value={profile.household_size}
              onChange={(e) =>
                updateField(
                  "household_size",
                  Math.max(1, Math.min(25, Number(e.target.value) || 1))
                )
              }
              className={`w-full min-h-[44px] px-3 py-2 rounded-lg border text-sm ${
                severeMode
                  ? "bg-slate-950 border-slate-600 text-white"
                  : "bg-white border-slate-300"
              }`}
            />
          </div>

          <div>
            <label htmlFor="select-commute-mode" className="block text-xs font-bold mb-1">
              {t("profile.commuteMode")}
            </label>
            <select
              id="select-commute-mode"
              value={profile.commute_mode}
              onChange={(e) => updateField("commute_mode", e.target.value as CommuteMode)}
              className={`w-full min-h-[44px] px-3 py-2 rounded-lg border text-sm ${
                severeMode
                  ? "bg-slate-950 border-slate-600 text-white"
                  : "bg-white border-slate-300"
              }`}
            >
              <option value="two_wheeler">{t("profile.modes.two_wheeler")}</option>
              <option value="car">{t("profile.modes.car")}</option>
              <option value="bus">{t("profile.modes.bus")}</option>
              <option value="metro">{t("profile.modes.metro")}</option>
              <option value="walk">{t("profile.modes.walk")}</option>
            </select>
          </div>

          <div>
            <label htmlFor="input-room-area" className="block text-xs font-bold mb-1">
              {t("profile.roomArea")}
            </label>
            <input
              id="input-room-area"
              type="number"
              min={50}
              max={2000}
              step={10}
              value={profile.room_area_sqft}
              onChange={(e) =>
                updateField(
                  "room_area_sqft",
                  Math.max(50, Math.min(2000, Number(e.target.value) || 150))
                )
              }
              className={`w-full min-h-[44px] px-3 py-2 rounded-lg border text-sm ${
                severeMode
                  ? "bg-slate-950 border-slate-600 text-white"
                  : "bg-white border-slate-300"
              }`}
            />
          </div>

          <div>
            <label htmlFor="select-budget-band" className="block text-xs font-bold mb-1">
              {t("profile.budgetBand")}
            </label>
            <select
              id="select-budget-band"
              value={profile.budget_band}
              onChange={(e) => updateField("budget_band", e.target.value as BudgetBand)}
              className={`w-full min-h-[44px] px-3 py-2 rounded-lg border text-sm ${
                severeMode
                  ? "bg-slate-950 border-slate-600 text-white"
                  : "bg-white border-slate-300"
              }`}
            >
              <option value="zero">{t("profile.budgets.zero")}</option>
              <option value="low">{t("profile.budgets.low")}</option>
              <option value="moderate">{t("profile.budgets.moderate")}</option>
            </select>
          </div>

          <div>
            <label htmlFor="select-cooking-fuel" className="block text-xs font-bold mb-1">
              {t("profile.cookingFuel")}
            </label>
            <select
              id="select-cooking-fuel"
              value={profile.cooking_fuel}
              onChange={(e) => updateField("cooking_fuel", e.target.value as CookingFuel)}
              className={`w-full min-h-[44px] px-3 py-2 rounded-lg border text-sm ${
                severeMode
                  ? "bg-slate-950 border-slate-600 text-white"
                  : "bg-white border-slate-300"
              }`}
            >
              <option value="lpg">{t("profile.fuels.lpg")}</option>
              <option value="induction">{t("profile.fuels.induction")}</option>
              <option value="biomass">{t("profile.fuels.biomass")}</option>
            </select>
          </div>

          <div>
            <label htmlFor="input-commute-km" className="block text-xs font-bold mb-1">
              {t("profile.commuteKm")}
            </label>
            <input
              id="input-commute-km"
              type="number"
              min={0}
              max={200}
              value={profile.daily_commute_km}
              onChange={(e) =>
                updateField(
                  "daily_commute_km",
                  Math.max(0, Math.min(200, Number(e.target.value) || 0))
                )
              }
              className={`w-full min-h-[44px] px-3 py-2 rounded-lg border text-sm ${
                severeMode
                  ? "bg-slate-950 border-slate-600 text-white"
                  : "bg-white border-slate-300"
              }`}
            />
          </div>
        </div>

        {/* Accessible Coarse Checkboxes (min 44px touch targets) */}
        <fieldset className="pt-2">
          <legend className="text-xs font-bold uppercase tracking-wider opacity-80 mb-2">
            Household Context Flags
          </legend>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            <label className="flex items-center gap-2.5 min-h-[44px] px-3 py-2 rounded-lg border border-slate-300 cursor-pointer text-sm">
              <input
                type="checkbox"
                checked={profile.has_children_under_5}
                onChange={(e) => updateField("has_children_under_5", e.target.checked)}
                className="w-5 h-5 accent-teal-700"
              />
              <span>{t("profile.childrenUnder5")}</span>
            </label>

            <label className="flex items-center gap-2.5 min-h-[44px] px-3 py-2 rounded-lg border border-slate-300 cursor-pointer text-sm">
              <input
                type="checkbox"
                checked={profile.has_elderly}
                onChange={(e) => updateField("has_elderly", e.target.checked)}
                className="w-5 h-5 accent-teal-700"
              />
              <span>{t("profile.elderly")}</span>
            </label>

            <label className="flex items-center gap-2.5 min-h-[44px] px-3 py-2 rounded-lg border border-slate-300 cursor-pointer text-sm">
              <input
                type="checkbox"
                checked={profile.has_sensitive_member}
                onChange={(e) => updateField("has_sensitive_member", e.target.checked)}
                data-testid="checkbox-sensitive-group"
                className="w-5 h-5 accent-teal-700"
              />
              <span>{t("profile.sensitiveGroup")}</span>
            </label>

            <label className="flex items-center gap-2.5 min-h-[44px] px-3 py-2 rounded-lg border border-slate-300 cursor-pointer text-sm">
              <input
                type="checkbox"
                checked={profile.has_purifier}
                onChange={(e) => updateField("has_purifier", e.target.checked)}
                className="w-5 h-5 accent-teal-700"
              />
              <span>{t("profile.hasPurifier")}</span>
            </label>

            <label className="flex items-center gap-2.5 min-h-[44px] px-3 py-2 rounded-lg border border-slate-300 cursor-pointer text-sm">
              <input
                type="checkbox"
                checked={profile.windows_sealed}
                onChange={(e) => updateField("windows_sealed", e.target.checked)}
                className="w-5 h-5 accent-teal-700"
              />
              <span>{t("profile.windowsSealed")}</span>
            </label>

            <label className="flex items-center gap-2.5 min-h-[44px] px-3 py-2 rounded-lg border border-slate-300 cursor-pointer text-sm">
              <input
                type="checkbox"
                checked={profile.can_work_from_home}
                onChange={(e) => updateField("can_work_from_home", e.target.checked)}
                className="w-5 h-5 accent-teal-700"
              />
              <span>{t("profile.canWfh")}</span>
            </label>
          </div>
        </fieldset>

        <div className="flex flex-wrap items-center gap-3 pt-2">
          <button
            type="submit"
            data-testid="recalculate-plan-btn"
            className={`min-h-[44px] px-5 py-2.5 rounded-xl text-sm font-bold transition ${
              severeMode
                ? "bg-yellow-400 text-slate-950 hover:bg-yellow-300"
                : "bg-teal-800 text-white hover:bg-teal-900"
            }`}
          >
            ⚡ {t("profile.updatePlanBtn")}
          </button>

          <button
            type="button"
            onClick={onSaveProfile}
            className={`min-h-[44px] px-4 py-2.5 rounded-xl text-sm font-semibold border transition ${
              severeMode
                ? "border-slate-500 bg-slate-800 text-white hover:bg-slate-700"
                : "border-slate-300 bg-slate-100 text-slate-900 hover:bg-slate-200"
            }`}
          >
            💾 {t("profile.saveProfileBtn")}
          </button>

          {profileSavedNote && (
            <span role="status" className="text-xs font-semibold text-emerald-700">
              {profileSavedNote}
            </span>
          )}
        </div>
      </form>
    </section>
  );
};
