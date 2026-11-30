import { describe, expect, it } from "vitest";
import { readCopilotAnswer } from "./copilot-stream";

function chunks(...parts: string[]) {
  const encoder = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    start(controller) {
      for (const part of parts) controller.enqueue(encoder.encode(part));
      controller.close();
    },
  });
}

describe("Copilot SSE reader", () => {
  it("joins split frames and decodes the final event", async () => {
    const answer = { text: "Synthetic answer", envelopes: [], suggested_followups: [] };
    await expect(
      readCopilotAnswer(
        chunks(
          "event: ready\r\ndata: {}\r\n\r\n",
          "event: fin",
          `al\r\ndata: ${JSON.stringify(answer)}\r\n\r\n`,
        ),
      ),
    ).resolves.toEqual(answer);
  });

  it("reports server errors and incomplete streams", async () => {
    await expect(readCopilotAnswer(chunks("event: error\ndata: {}\n\n"))).rejects.toThrow(
      "could not complete",
    );
    await expect(readCopilotAnswer(chunks("event: ready\ndata: {}\n\n"))).rejects.toThrow(
      "ended before",
    );
  });
});
