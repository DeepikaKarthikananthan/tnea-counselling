"use client";

import { useCallback, useState } from "react";

import type { ChatMessage } from "@/types";

export function useChat(initialSessionId: string) {
  const [sessionId] = useState(initialSessionId);
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  const appendMessage = useCallback(
    (
      message: Omit<ChatMessage, "id" | "created_at"> & Partial<Pick<ChatMessage, "id" | "created_at">>,
    ) => {
      const record: ChatMessage = {
        id: message.id ?? crypto.randomUUID(),
        session_id: message.session_id,
        role: message.role,
        content: message.content,
        created_at: message.created_at ?? new Date().toISOString(),
      };
      setMessages((prev) => [...prev, record]);
      return record;
    },
    [],
  );

  const reset = useCallback(() => setMessages([]), []);

  return {
    sessionId,
    messages,
    appendMessage,
    reset,
  };
}
