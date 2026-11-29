import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { streamChatApi } from "../services/apiClient";
import type { CoarseLocation, HouseholdProfile, SupportedLanguage } from "../types/api";

interface AskSaansChatProps {
  location: CoarseLocation;
  profile: HouseholdProfile;
  language: SupportedLanguage;
  darkMode: boolean;
  severeMode: boolean;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
}

export const AskSaansChat: React.FC<AskSaansChatProps> = ({
  location,
  profile,
  language,
  darkMode,
  severeMode,
}) => {
  const { t } = useTranslation();
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const suggestedChips = t("chat.suggestedChips", { returnObjects: true }) as string[];

  const submitQuestion = async (qText: string) => {
    const trimmed = qText.trim();
    if (!trimmed || streaming) return;

    setErrorMsg(null);
    const userMsgId = `u-${Date.now()}`;
    const assistantMsgId = `a-${Date.now()}`;

    setMessages((prev) => [
      ...prev,
      { id: userMsgId, role: "user", text: trimmed },
      { id: assistantMsgId, role: "assistant", text: "" },
    ]);
    setQuestion("");
    setStreaming(true);

    try {
      await streamChatApi(trimmed, location, profile, language, (chunk) => {
        setMessages((prev) =>
          prev.map((m) => (m.id === assistantMsgId ? { ...m, text: m.text + chunk } : m))
        );
      });
    } catch {
      setErrorMsg("Unable to stream response right now. Please try again.");
    } finally {
      setStreaming(false);
    }
  };

  return (
    <section
      id="section-chat"
      aria-labelledby="chat-heading"
      className={`p-6 border-2 space-y-4 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : darkMode
            ? "bg-night-surface border-night-border text-night-text"
            : "bg-paper-card border-ink text-ink"
      }`}
    >
      <div className="border-b pb-3 border-current/20">
        <h2 id="chat-heading" className="font-serif text-xl md:text-2xl font-bold">
          {t("chat.heading")}
        </h2>
        <p className="text-xs mt-1 opacity-85">{t("chat.subheading")}</p>
      </div>

      {/* Suggested Question Prompts */}
      <div className="flex flex-wrap gap-2" role="group" aria-label="Suggested questions">
        {Array.isArray(suggestedChips) &&
          suggestedChips.map((chip, idx) => (
            <button
              key={idx}
              type="button"
              disabled={streaming}
              onClick={() => void submitQuestion(chip)}
              data-testid={`chat-chip-${idx}`}
              className={`min-h-[44px] px-3.5 py-2 text-xs font-mono font-bold border text-left transition ${
                severeMode
                  ? "border-slate-600 bg-slate-800 text-yellow-300 hover:bg-slate-700"
                  : darkMode
                    ? "border-night-border bg-night text-teal-300 hover:bg-slate-800"
                    : "border-ink/60 bg-paper text-ink hover:bg-paper-warm"
              }`}
            >
              [Q{idx + 1}] {chip}
            </button>
          ))}
      </div>

      {/* Conversation Live Region (Rendered strictly as safe text, never innerHTML) */}
      <div
        role="log"
        aria-live="polite"
        aria-label="Ask Saans conversation"
        data-testid="chat-messages-log"
        className={`p-4 border min-h-[120px] space-y-3 ${
          severeMode
            ? "bg-slate-950 border-slate-700"
            : darkMode
              ? "bg-night border-night-border"
              : "bg-paper border-ink/40"
        }`}
      >
        {messages.length === 0 ? (
          <p className="text-xs font-mono opacity-80">
            Select a prompt above or write a question below to consult the field desk for{" "}
            {location.city}.
          </p>
        ) : (
          messages.map((m) => (
            <div
              key={m.id}
              data-testid={`chat-msg-${m.role}`}
              className={`p-3.5 text-sm border-l-4 ${
                m.role === "user"
                  ? severeMode
                    ? "bg-slate-800 border-yellow-400 text-yellow-300 font-semibold"
                    : darkMode
                      ? "bg-night-surface border-teal-400 text-night-text font-medium"
                      : "bg-paper-warm border-ink text-ink font-medium"
                  : severeMode
                    ? "bg-slate-900 border-emerald-400 text-white"
                    : darkMode
                      ? "bg-night-surface border-emerald-400 text-night-text"
                      : "bg-paper-card border-verdigris text-ink"
              }`}
            >
              <div className="text-[11px] font-mono font-bold uppercase opacity-75 mb-1">
                {m.role === "user" ? "HOUSEHOLD INQUIRY" : "SAANS FIELD DESK"}
              </div>
              <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
            </div>
          ))
        )}
      </div>

      {errorMsg && (
        <p role="alert" className="text-xs font-mono font-bold text-rose-700">
          {errorMsg}
        </p>
      )}

      {/* Question Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submitQuestion(question);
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
            className={`w-full min-h-[44px] px-4 py-2.5 border text-sm ${
              severeMode
                ? "bg-slate-950 border-slate-500 text-white"
                : darkMode
                  ? "bg-night border-night-border text-night-text"
                  : "bg-paper border-ink text-ink"
            }`}
          />
        </div>
        <button
          type="submit"
          disabled={streaming || !question.trim()}
          data-testid="chat-submit-btn"
          className={`min-h-[44px] px-5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider border-2 transition disabled:opacity-50 ${
            severeMode
              ? "bg-yellow-400 text-slate-950 border-yellow-400 hover:bg-yellow-300"
              : darkMode
                ? "bg-teal-400 text-slate-950 border-teal-400 hover:bg-teal-300"
                : "bg-ink text-paper border-ink hover:bg-ink-muted"
          }`}
        >
          {streaming ? t("chat.sending") : t("chat.sendBtn")}
        </button>
      </form>
    </section>
  );
};
