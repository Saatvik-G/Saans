import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { useAskSaans } from "../hooks/useAskSaans";
import type { CoarseLocation, HouseholdProfile, SupportedLanguage } from "../types/api";
import {
  INPUT_SURFACE,
  PANEL_SURFACE,
  PRIMARY_FILL,
  themed,
  type ThemeFlags,
  type ThemeVariants,
} from "../utils/theme";
import { ChatLog } from "./ChatLog";

interface AskSaansChatProps {
  location: CoarseLocation;
  profile: HouseholdProfile;
  language: SupportedLanguage;
  darkMode: boolean;
  severeMode: boolean;
}

const CHIP: ThemeVariants = {
  severe: "border-slate-600 bg-slate-800 text-yellow-300",
  dark: "border-night-border bg-night text-teal-300",
  light: "border-ink/60 bg-paper text-ink",
};

export const AskSaansChat: React.FC<AskSaansChatProps> = ({
  location,
  profile,
  language,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const theme: ThemeFlags = { darkMode, severeMode };
  const [question, setQuestion] = useState("");
  const { messages, streaming, errorMsg, ask } = useAskSaans(location, profile, language);

  const chipsValue: unknown = t("chat.suggestedChips", { returnObjects: true });
  const suggestedChips = Array.isArray(chipsValue) ? chipsValue.map(String) : [];

  const submit = (text: string) => {
    if (!text.trim() || streaming) return;
    setQuestion("");
    void ask(text);
  };

  return (
    <section
      id="section-chat"
      aria-labelledby="chat-heading"
      className={`p-6 border-2 space-y-4 ${themed(PANEL_SURFACE, theme)}`}
    >
      <div className="border-b pb-3 border-current/20">
        <h2 id="chat-heading" className="font-serif text-xl md:text-2xl font-bold">
          {t("chat.heading")}
        </h2>
        <p className="text-xs mt-1 opacity-85">{t("chat.subheading")}</p>
      </div>

      <div className="flex flex-wrap gap-2" role="group" aria-label="Suggested questions">
        {suggestedChips.map((chip, idx) => (
          <button
            key={chip}
            type="button"
            disabled={streaming}
            onClick={() => submit(chip)}
            data-testid={`chat-chip-${idx}`}
            className={`min-h-[44px] px-3.5 py-2 text-xs font-mono font-bold border text-left ${themed(CHIP, theme)}`}
          >
            [Q{idx + 1}] {chip}
          </button>
        ))}
      </div>

      <ChatLog
        messages={messages}
        city={location.city}
        darkMode={darkMode}
        severeMode={severeMode}
      />

      {errorMsg && (
        <p role="alert" className="text-xs font-mono font-bold text-rose-700">
          {errorMsg}
        </p>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(question);
        }}
        className="flex flex-col sm:flex-row gap-2.5"
      >
        <div className="flex-1">
          <label htmlFor="ask-saans-input" className="sr-only">
            {t("chat.inputLabel")}
          </label>
          <input
            id="ask-saans-input"
            type="text"
            maxLength={600}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={t("chat.inputPlaceholder")}
            className={`w-full min-h-[44px] px-4 py-2.5 border text-sm ${themed(INPUT_SURFACE, theme)}`}
          />
        </div>
        <button
          type="submit"
          disabled={streaming || !question.trim()}
          data-testid="chat-submit-btn"
          className={`min-h-[44px] px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-2 disabled:opacity-50 ${themed(PRIMARY_FILL, theme)}`}
        >
          {streaming ? t("chat.sending") : t("chat.sendBtn")}
        </button>
      </form>
    </section>
  );
};
