import React from "react";
import { useTranslation } from "react-i18next";
import type { HouseholdProfile } from "../types/api";

interface ProfileFlagsFieldsetProps {
  profile: HouseholdProfile;
  onToggleFlag: (key: keyof HouseholdProfile, checked: boolean) => void;
}

const FLAG_KEYS: Array<{
  key:
    | "has_children_under_5"
    | "has_elderly"
    | "has_sensitive_member"
    | "has_purifier"
    | "windows_sealed"
    | "can_work_from_home";
  i18nKey: string;
  testId?: string;
}> = [
  { key: "has_children_under_5", i18nKey: "profile.childrenUnder5" },
  { key: "has_elderly", i18nKey: "profile.elderly" },
  {
    key: "has_sensitive_member",
    i18nKey: "profile.sensitiveGroup",
    testId: "checkbox-sensitive-group",
  },
  { key: "has_purifier", i18nKey: "profile.hasPurifier" },
  { key: "windows_sealed", i18nKey: "profile.windowsSealed" },
  { key: "can_work_from_home", i18nKey: "profile.canWfh" },
];

export const ProfileFlagsFieldset: React.FC<ProfileFlagsFieldsetProps> = ({
  profile,
  onToggleFlag,
}) => {
  const { t } = useTranslation();

  return (
    <fieldset className="pt-2">
      <legend className="text-xs font-mono font-bold uppercase tracking-wider opacity-80 mb-2">
        Household Context Flags
      </legend>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
        {FLAG_KEYS.map((item) => (
          <label
            key={item.key}
            className="flex items-center gap-2.5 min-h-[44px] px-3 py-2 border border-current/40 cursor-pointer text-sm"
          >
            <input
              type="checkbox"
              checked={Boolean(profile[item.key])}
              onChange={(e) => onToggleFlag(item.key, e.target.checked)}
              data-testid={item.testId}
              className="w-5 h-5 accent-verdigris shrink-0"
            />
            <span>{t(item.i18nKey)}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
};
