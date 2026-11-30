export type CopilotEnvelope = {
  tool: string;
  summary: string;
  evidence: {
    query_spec: string;
    row_count: number;
    coverage: { used: number; total: number; note: string };
    record_ids?: (string | number)[] | null;
  };
  warnings: string[];
  data?: { rows?: unknown; aggregates?: unknown };
  ui?: { chart_spec?: unknown; map_action?: unknown; export?: unknown } | null;
};

export type CopilotAnswer = {
  text: string;
  envelopes: CopilotEnvelope[];
  suggested_followups: string[];
};

/** Decode final and error SSE events, including frames split across chunks. */
export async function readCopilotAnswer(
  stream: ReadableStream<Uint8Array>,
): Promise<CopilotAnswer> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) throw new Error("The Copilot stream ended before an answer arrived.");
      pending += decoder.decode(value, { stream: true });
      if (pending.length > 1_000_000) throw new Error("The Copilot response exceeded its limit.");
      const frames = pending.split(/\r?\n\r?\n/);
      pending = frames.pop() ?? "";
      for (const frame of frames) {
        const lines = frame.split(/\r?\n/);
        const event = lines
          .find((line) => line.startsWith("event:"))
          ?.slice(6)
          .trim();
        if (event === "error") throw new Error("The Copilot could not complete this turn.");
        if (event !== "final") continue;
        const data = lines
          .filter((line) => line.startsWith("data:"))
          .map((line) => line.slice(5).trimStart())
          .join("\n");
        const answer = JSON.parse(data) as CopilotAnswer;
        if (
          typeof answer.text !== "string" ||
          !Array.isArray(answer.envelopes) ||
          !Array.isArray(answer.suggested_followups)
        ) {
          throw new Error("The Copilot response was invalid.");
        }
        return answer;
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}
