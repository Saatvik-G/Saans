import { useState } from "react";
import { streamChatApi } from "../services/apiClient";
import type { CoarseLocation, HouseholdProfile, SupportedLanguage } from "../types/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
}

const STREAM_ERROR = "Unable to stream response right now. Please try again.";

/** Owns Ask Saans conversation state and the SSE streaming request lifecycle. */
export function useAskSaans(
  location: CoarseLocation,
  profile: HouseholdProfile,
  language: SupportedLanguage
) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const appendChunk = (assistantId: string, chunk: string) =>
    setMessages((prev) =>
      prev.map((m) => (m.id === assistantId ? { ...m, text: m.text + chunk } : m))
    );

  /** Send a question; ignored when empty or while a response is still streaming. */
  const ask = async (questionText: string): Promise<void> => {
    const trimmed = questionText.trim();
    if (!trimmed || streaming) return;
    setErrorMsg(null);
    const stamp = Date.now();
    const assistantId = `a-${stamp}`;
    setMessages((prev) => [
      ...prev,
      { id: `u-${stamp}`, role: "user", text: trimmed },
      { id: assistantId, role: "assistant", text: "" },
    ]);
    setStreaming(true);
    try {
      await streamChatApi(trimmed, location, profile, language, (chunk) =>
        appendChunk(assistantId, chunk)
      );
    } catch {
      setErrorMsg(STREAM_ERROR);
    } finally {
      setStreaming(false);
    }
  };

  return { messages, streaming, errorMsg, ask };
}
