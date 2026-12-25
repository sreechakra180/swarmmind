import { useState } from "react";
import { useQuery } from "@/hooks/useQuery";
import { useQueryStore } from "@/stores/queryStore";
import { useToast } from "@/stores/toastStore";
import { Send, Loader2 } from "lucide-react";

import type { QueryMode } from "../types";

const modes: { value: QueryMode | ""; label: string; icon: string; desc: string }[] = [
  { value: "",       label: "Auto",   icon: "✦", desc: "Best mode selected automatically" },
  { value: "rag",    label: "RAG",    icon: "◉", desc: "Retrieval-augmented generation" },
  { value: "swarm",  label: "Swarm",  icon: "⬡", desc: "Multi-agent consensus" },
  { value: "hybrid", label: "Hybrid", icon: "◈", desc: "RAG + Swarm combined" },
  { value: "direct", label: "Direct", icon: "→", desc: "Direct LLM response" },
];

export default function QueryInput() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<QueryMode | "">("");
  const { submitQuery } = useQuery();
  const { isLoading } = useQueryStore();
  const toast = useToast();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || isLoading) return;
    toast.info("Processing query…", `Mode: ${mode || "auto"}`);
    try {
      await submitQuery({
        query: query.trim(),
        mode: (mode || undefined) as QueryMode | undefined,
      });
      toast.success("Response received");
    } catch {
      toast.error("Query failed", "Check if the backend is running.");
    }
  };

  const selectedMode = modes.find(m => m.value === mode)!;

  return (
    <form onSubmit={handleSubmit}>
      {/* Mode selector */}
      <div style={{ display: 'flex', gap: '5px', marginBottom: '10px', flexWrap: 'wrap' }}>
        {modes.map((m) => (
          <button
            key={m.value}
            type="button"
            onClick={() => setMode(m.value)}
            className={`mode-pill${mode === m.value ? ' active' : ''}`}
            title={m.desc}
          >
            <span style={{ marginRight: '4px', fontSize: '9px' }}>{m.icon}</span>
            {m.label}
          </button>
        ))}
      </div>

      {/* Input row */}
      <div style={{ display: 'flex', gap: '8px', alignItems: 'stretch' }}>
        <div style={{ flex: 1, position: 'relative' }}>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask anything… factual, analytical, creative, procedural"
            className="input"
            disabled={isLoading}
            style={{ paddingLeft: '14px', paddingRight: '14px', height: '40px', fontSize: '13px' }}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSubmit(e as any);
              }
            }}
          />
          {/* Mode indicator inside input */}
          {mode && (
            <span style={{
              position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)',
              fontFamily: 'Inter', fontSize: '9px', fontWeight: 400,
              color: 'var(--accent-text)', opacity: 0.6,
              letterSpacing: '0.08em', textTransform: 'uppercase',
              pointerEvents: 'none',
            }}>
              {selectedMode.label}
            </span>
          )}
        </div>

        <button
          type="submit"
          disabled={isLoading || !query.trim()}
          className="btn-accent"
          style={{ height: '40px', padding: '0 18px', display: 'flex', alignItems: 'center', gap: '6px' }}
        >
          {isLoading ? (
            <Loader2 style={{ width: 14, height: 14, animation: 'spin-slow 1s linear infinite' }} />
          ) : (
            <Send style={{ width: 13, height: 13 }} />
          )}
          {isLoading ? "Processing" : "Send"}
        </button>
      </div>

      {/* Mode description hint */}
      <p style={{
        marginTop: '6px',
        fontFamily: 'Inter', fontWeight: 300, fontSize: '10px',
        color: 'var(--aura-text-secondary)', opacity: 0.45,
      }}>
        {selectedMode.desc} · Press Enter to submit
      </p>
    </form>
  );
}
