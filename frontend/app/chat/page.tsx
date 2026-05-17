"use client";

import { PageShell } from "@/components/layout/PageShell";
import { useChat } from "@/hooks/useChat";

export default function ChatPage() {
  const chat = useChat("day-one-session");

  return (
    <PageShell
      title="AI counselling chat"
      description="Streaming Gemini responses will land here. For now this route wires layout + client-side session state only."
    >
      <div className="rounded-md border bg-card p-4 text-sm text-muted-foreground">
        Session id <span className="font-mono text-xs">{chat.sessionId}</span> · buffered messages{" "}
        {chat.messages.length}
      </div>
    </PageShell>
  );
}
