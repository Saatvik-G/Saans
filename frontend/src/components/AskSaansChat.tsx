import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { streamChatApi } from "../services/apiClient";
import type { CoarseLocation, HouseholdProfile, SupportedLanguage } from "../types/api";

interface AskSaansChatProps {
  location: CoarseLocation;
  profile: HouseholdProfile;
  language: SupportedLanguage;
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
      className={`p-6 rounded-2xl border shadow-sm space-y-4 ${
        severeMode
          ? "bg-slate-900 border-yellow-400 text-white"
          : "bg-white border-slate-200 text-slate-900"
      }`}
    >
      <div>
        <h2 id="chat-heading" className="text-xl font-extrabold">
          💬 {t("chat.heading")}
        </h2>
        <p className={`text-xs mt-1 ${severeMode ? "text-slate-300" : "text-slate-600"}`}>
          {t("chat.subheading")}
        </p>
      </div>

      {/* Suggested Question Chips */}
      <div className="flex flex-wrap gap-2" role="group" aria-label="Suggested questions">
        {Array.isArray(suggestedChips) &&
          suggestedChips.map((chip, idx) => (
            <button
              key={idx}
              type="button"
              disabled={streaming}
              onClick={() => void submitQuestion(chip)}
              data-testid={`chat-chip-${idx}`}
              className={`min-h-[44px] px-3.5 py-2 rounded-xl text-xs font-semibold border text-left transition ${
                severeMode
                  ? "border-slate-600 bg-slate-800 text-yellow-300 hover:bg-slate-700"
                  : "border-teal-700/40 bg-teal-50 text-teal-950 hover:bg-teal-100"
              }`}
            >
              💡 {chip}
            </button>
          ))}
      </div>

      {/* Conversation Live Region (Rendered strictly as safe text, never innerHTML) */}
      <div
        role="log"
        aria-live="polite"
        aria-label="Ask Saans conversation"
        data-testid="chat-messages-log"
        className={`p-4 rounded-xl border min-h-[120px] space-y-3 ${
          severeMode ? "bg-slate-950 border-slate-700" : "bg-slate-50 border-slate-200"
        }`}
      >
        {messages.length === 0 ? (
          <p className="text-xs opacity-75">
            Select a question chip above or type a question below to get grounded guidance for{" "}
            {location.city}.
          </p>
        ) : (
          messages.map((m) => (
            <div
              key={m.id}
              data-testid={`chat-msg-${m.role}`}
              className={`p-3.5 rounded-xl text-sm ${
                m.role === "user"
                  ? severeMode
                    ? "bg-slate-800 text-yellow-300 font-semibold ml-6"
                    : "bg-teal-900 text-white font-medium ml-6"
                  : severeMode
                    ? "bg-slate-900 border border-yellow-400 text-white mr-6"
                    : "bg-white border border-slate-300 text-slate-900 mr-6"
              }`}
            >
              <div className="text-[11px] font-bold uppercase opacity-75 mb-1">
                {m.role === "user" ? "You" : "Saans Assistant"}
              </div>
              <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
            </div>
          ))
        )}
      </div>

      {errorMsg && (
        <p role="alert" className="text-xs font-bold text-rose-700">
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
            className={`w-full min-h-[44px] px-4 py-2.5 rounded-xl border text-sm ${
              severeMode
                ? "bg-slate-950 border-slate-600 text-white"
                : "bg-white border-slate-300 text-slate-900"
            }`}
          />
        </div>
        <button
          type="submit"
          disabled={streaming || !question.trim()}
          data-testid="chat-submit-btn"
          className={`min-h-[44px] px-5 py-2.5 rounded-xl text-sm font-bold transition disabled:opacity-50 ${
            severeMode
              ? "bg-yellow-400 text-slate-950 hover:bg-yellow-300"
              : "bg-teal-800 text-white hover:bg-teal-900"
          }`}
        >
          {streaming ? t("chat.sending") : t("chat.sendBtn")}
        </button>
      </form>
    </section>
  );
};
