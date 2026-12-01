"use client";

import { Bot, Send, Square, X } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { EChart } from "@/components/charts/echart";
import {
  copilotChartOption,
  copilotDownloadHref,
  readCopilotChart,
  readCopilotMapAction,
  storeCopilotMapAction,
} from "@/lib/copilot-actions";
import { type CopilotAnswer, readCopilotAnswer } from "@/lib/copilot-stream";
import { copilotResultCsv } from "@/lib/copilot-csv";

type Turn = { id: number; question: string; answer: CopilotAnswer };
const starters = [
  "Show inactive DSS records in Ogun.",
  "Chart DSS records by condition in Oyo.",
  "Check invalid coordinates in Kwara.",
];

export function CopilotPanel({ embedded }: { embedded: boolean }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState<string>();
  const [error, setError] = useState<string>();
  const [notice, setNotice] = useState<string>();
  const [expanded, setExpanded] = useState(false);
  const [resetting, setResetting] = useState(false);
  const controllerRef = useRef<AbortController | null>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  const editor = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const nextId = useRef(0);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const visible = embedded || open;

  useEffect(() => () => controllerRef.current?.abort(), []);
  useEffect(() => {
    if (visible && !embedded) editor.current?.focus();
  }, [visible, embedded]);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [turns, pending]);

  function close() {
    setOpen(false);
    launcher.current?.focus();
  }

  async function send(message: string, regenerate = false) {
    const question = message.trim();
    if (!apiBase || !question || question.length > 2000 || controllerRef.current || resetting)
      return;
    const controller = new AbortController();
    controllerRef.current = controller;
    setPending(question);
    setError(undefined);
    setNotice(undefined);
    setDraft("");
    try {
      const response = await fetch(`${apiBase}/copilot/chat`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify({ message: question, ...(regenerate ? { regenerate: true } : {}) }),
        signal: controller.signal,
      });
      if (response.status === 503) {
        throw new Error("Copilot is unavailable in this environment.");
      }
      if (response.status === 401) throw new Error("Sign in to use Copilot.");
      if (response.status === 409 && regenerate) {
        throw new Error("This turn can no longer be regenerated. Send it again as a new question.");
      }
      if (!response.ok || !response.body) throw new Error("The Copilot request failed.");
      const answer = await readCopilotAnswer(response.body);
      if (controller.signal.aborted) return;
      const id = nextId.current++;
      setTurns((current) =>
        [...(regenerate ? current.slice(0, -1) : current), { id, question, answer }].slice(-20),
      );
    } catch (reason) {
      if (controller.signal.aborted) setError("Response stopped.");
      else setError(reason instanceof Error ? reason.message : "The Copilot request failed.");
      setDraft((current) => current || question);
    } finally {
      controllerRef.current = null;
      setPending(undefined);
    }
  }

  async function reset() {
    if (!apiBase || controllerRef.current || resetting) return;
    setResetting(true);
    setError(undefined);
    setNotice(undefined);
    try {
      const response = await fetch(`${apiBase}/copilot/reset`, {
        method: "POST",
        credentials: "include",
      });
      if (!response.ok) throw new Error("Reset failed");
      setTurns([]);
      setDraft("");
      setNotice("Conversation cleared.");
      editor.current?.focus();
    } catch {
      setError("The conversation could not be reset. Try again.");
    } finally {
      setResetting(false);
    }
  }

  async function copyAnswer(text: string) {
    setError(undefined);
    try {
      await navigator.clipboard.writeText(text);
      setNotice("Answer copied.");
    } catch {
      setError("Clipboard is unavailable. Select the answer text to copy it.");
    }
  }

  function downloadCsv(csv: string) {
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "ibedc-copilot-results.csv";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  const lastTurn = turns.at(-1);
  const shortcuts = lastTurn?.answer.suggested_followups.length
    ? lastTurn.answer.suggested_followups
        .filter((prompt) => typeof prompt === "string" && prompt.length <= 2000)
        .slice(0, 3)
    : turns.length === 0
      ? starters
      : [];

  return (
    <>
      {!embedded ? (
        <Button
          ref={launcher}
          className="fixed right-5 bottom-5 z-30 shadow-lg"
          aria-expanded={visible}
          aria-controls={visible ? "copilot-panel" : undefined}
          onClick={() => (open ? close() : setOpen(true))}
        >
          <Bot aria-hidden="true" /> Copilot
        </Button>
      ) : null}
      {visible ? (
        <section
          id="copilot-panel"
          aria-labelledby="copilot-panel-title"
          className={
            embedded
              ? "mt-6 flex h-[min(75svh,48rem)] min-h-96 flex-col rounded-2xl border bg-card"
              : `fixed right-3 bottom-19 left-3 z-30 flex flex-col rounded-2xl border bg-popover shadow-2xl sm:right-5 sm:left-auto ${expanded ? "h-[min(78svh,52rem)] sm:w-[min(42rem,90vw)]" : "h-[min(70svh,40rem)] sm:w-[28rem]"}`
          }
          onKeyDown={(event) => {
            if (event.key === "Escape" && !embedded) close();
          }}
        >
          <header className="flex items-center justify-between gap-3 border-b p-4">
            <h2 id="copilot-panel-title" className="text-xl font-semibold">
              Copilot chat
            </h2>
            <div className="flex items-center gap-1">
              <Button
                type="button"
                variant="ghost"
                disabled={!apiBase || Boolean(pending) || resetting}
                onClick={() => void reset()}
              >
                Reset chat
              </Button>
              {!embedded ? (
                <>
                  <Button
                    type="button"
                    variant="ghost"
                    aria-pressed={expanded}
                    onClick={() => setExpanded(!expanded)}
                  >
                    {expanded ? "Compact panel" : "Expand panel"}
                  </Button>
                  <Button variant="ghost" size="icon" aria-label="Close Copilot" onClick={close}>
                    <X aria-hidden="true" />
                  </Button>
                </>
              ) : null}
            </div>
          </header>
          <div
            className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4"
            role="log"
            aria-label="Conversation"
          >
            {turns.length === 0 && !pending ? (
              <p className="text-sm text-muted-foreground">
                Ask about DSS records in Oyo, Ogun, or Kwara.
              </p>
            ) : null}
            {turns.map(({ id, question, answer }) => (
              <article key={id} className="space-y-2 text-sm">
                <p className="ml-4 rounded-xl bg-secondary p-3 whitespace-pre-wrap">{question}</p>
                <p className="rounded-xl border p-3 whitespace-pre-wrap">{answer.text}</p>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={() => void copyAnswer(answer.text)}
                  >
                    Copy answer
                  </Button>
                  {id === lastTurn?.id ? (
                    <Button
                      type="button"
                      variant="ghost"
                      disabled={Boolean(pending) || resetting}
                      onClick={() => void send(question, true)}
                    >
                      Regenerate
                    </Button>
                  ) : null}
                </div>
                {answer.envelopes.map((envelope, index) => {
                  const chart = readCopilotChart(envelope.ui?.chart_spec);
                  const mapAction = readCopilotMapAction(envelope.ui?.map_action);
                  const download = apiBase
                    ? copilotDownloadHref(envelope.ui?.export, apiBase)
                    : null;
                  if (!chart && !mapAction && !download) return null;
                  return (
                    <div key={index} className="space-y-2 rounded-lg border p-3">
                      {download ? (
                        <a
                          href={download}
                          className="text-primary underline"
                          referrerPolicy="no-referrer"
                        >
                          Download report
                        </a>
                      ) : null}
                      {chart ? (
                        <figure>
                          <EChart option={copilotChartOption(chart)} label={chart.series} />
                          <figcaption className="text-muted-foreground">
                            {chart.unit} · {chart.note}
                            {chart.partial ? " Only the returned groups are shown." : ""}
                          </figcaption>
                          <details>
                            <summary>Chart values</summary>
                            <ul>
                              {chart.points.map(({ label, value }, pointIndex) => (
                                <li key={pointIndex}>
                                  {label} · {value ?? "Unavailable"}
                                </li>
                              ))}
                            </ul>
                          </details>
                        </figure>
                      ) : null}
                      {mapAction ? (
                        <Button
                          type="button"
                          variant="outline"
                          onClick={() => {
                            try {
                              storeCopilotMapAction(envelope.ui?.map_action);
                              setOpen(false);
                              router.push("/map");
                            } catch {
                              setError("The map action could not be opened.");
                            }
                          }}
                        >
                          Show on map
                        </Button>
                      ) : null}
                    </div>
                  );
                })}
                {answer.envelopes.length > 0 ? (
                  <details className="rounded-lg border px-3 py-2">
                    <summary>How was this calculated?</summary>
                    {answer.envelopes.map((envelope, index) => {
                      const csv = copilotResultCsv(envelope);
                      return (
                        <div
                          key={`${envelope.tool}-${index}`}
                          className="mt-2 space-y-1 border-t pt-2"
                        >
                          <p className="font-medium">{envelope.summary}</p>
                          <p>{envelope.evidence.query_spec}</p>
                          <p>{envelope.evidence.coverage.note}</p>
                          <p>
                            {envelope.evidence.row_count.toLocaleString("en-NG")} supporting rows
                            returned
                          </p>
                          <ul className="flex flex-wrap gap-2" aria-label="Supporting records">
                            {envelope.evidence.record_ids?.map((id) => (
                              <li key={id}>
                                {typeof id === "number" ? (
                                  <Link
                                    className="text-primary underline"
                                    href={`/assets?row=${id}`}
                                  >
                                    Record {id}
                                  </Link>
                                ) : (
                                  id
                                )}
                              </li>
                            ))}
                          </ul>
                          {envelope.warnings.map((warning) => (
                            <p key={warning}>{warning}</p>
                          ))}
                          {csv ? (
                            <Button
                              type="button"
                              variant="outline"
                              onClick={() => downloadCsv(csv)}
                            >
                              Download results CSV
                            </Button>
                          ) : null}
                        </div>
                      );
                    })}
                  </details>
                ) : null}
              </article>
            ))}
            {pending ? (
              <>
                <p className="rounded-xl bg-secondary p-3 text-sm">{pending}</p>
                <p className="text-sm text-muted-foreground">Waiting for Copilot…</p>
              </>
            ) : null}
            <div ref={end} />
          </div>
          <form
            className="space-y-2 border-t p-4"
            onSubmit={(event) => {
              event.preventDefault();
              void send(draft);
            }}
          >
            {error ? (
              <p role="alert" className="text-sm">
                {error}
              </p>
            ) : null}
            {notice ? (
              <p role="status" className="text-sm">
                {notice}
              </p>
            ) : null}
            {shortcuts.length && !pending ? (
              <div
                className="flex max-h-20 flex-wrap gap-1 overflow-auto"
                aria-label="Suggested prompts"
              >
                {shortcuts.map((prompt, index) => (
                  <Button
                    type="button"
                    key={index}
                    variant="outline"
                    className="h-auto whitespace-normal text-left"
                    onClick={() => {
                      setDraft(prompt);
                      editor.current?.focus();
                    }}
                  >
                    {prompt}
                  </Button>
                ))}
              </div>
            ) : null}
            {!apiBase ? (
              <p className="text-sm text-muted-foreground">Copilot API is not configured.</p>
            ) : null}
            <label htmlFor="copilot-question" className="text-sm font-medium">
              Your question
            </label>
            <textarea
              ref={editor}
              id="copilot-question"
              rows={2}
              maxLength={2000}
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              className="block w-full resize-y rounded-lg border bg-background p-2 text-sm"
            />
            <div className="flex justify-end">
              {pending ? (
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => controllerRef.current?.abort()}
                >
                  <Square aria-hidden="true" /> Stop
                </Button>
              ) : (
                <Button type="submit" disabled={!apiBase || !draft.trim() || resetting}>
                  <Send aria-hidden="true" /> Send
                </Button>
              )}
            </div>
          </form>
        </section>
      ) : null}
    </>
  );
}
