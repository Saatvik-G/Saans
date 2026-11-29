import React from "react";
import type { ChatMessage } from "../hooks/useAskSaans";
import { themed, type ThemeFlags, type ThemeVariants } from "../utils/theme";

interface ChatLogProps extends ThemeFlags {
  messages: ChatMessage[];
  city: string;
}

const LOG_SURFACE: ThemeVariants = {
  severe: "bg-slate-950 border-slate-700",
  dark: "bg-night border-night-border",
  light: "bg-paper border-ink/40",
};

const ROLE_LABEL: Record<ChatMessage["role"], string> = {
  user: "HOUSEHOLD INQUIRY",
  assistant: "SAANS FIELD DESK",
};

/** Polite live region rendering the Ask Saans conversation transcript. */
export const ChatLog: React.FC<ChatLogProps> = ({ messages, city, darkMode, severeMode }) => (
  <div
    role="log"
    aria-live="polite"
    aria-label="Ask Saans conversation"
    data-testid="chat-messages-log"
    className={`p-4 border min-h-[120px] space-y-3 ${themed(LOG_SURFACE, { darkMode, severeMode })}`}
  >
    {messages.length === 0 ? (
      <p className="text-xs font-mono opacity-80">
        Select a prompt above or write a question below to consult the field desk for {city}.
      </p>
    ) : (
      messages.map((m) => (
        <div
          key={m.id}
          data-testid={`chat-msg-${m.role}`}
          className="p-3.5 text-sm border-l-4 border-current"
        >
          <div className="text-[11px] font-mono font-bold uppercase opacity-75 mb-1">
            {ROLE_LABEL[m.role]}
          </div>
          <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
        </div>
      ))
    )}
  </div>
);
