import type { CopilotEnvelope } from "./copilot-stream";

function row(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function cell(value: unknown): string {
  let text =
    typeof value === "string" || typeof value === "number" || typeof value === "boolean"
      ? String(value)
      : "";
  if (typeof value === "string" && /^[\s\u0000-\u001f]*[=+\-@]/.test(text)) text = "'" + text;
  return '"' + text.replaceAll('"', '""') + '"';
}

/** Serialize only the bounded query data already returned to the browser. */
export function copilotResultCsv(envelope: CopilotEnvelope): string | null {
  const aggregates = envelope.data?.aggregates;
  const candidate =
    envelope.data?.rows ??
    (row(aggregates) ? (Array.isArray(aggregates.groups) ? aggregates.groups : [aggregates]) : []);
  if (!Array.isArray(candidate)) return null;
  const rows = (candidate as unknown[]).slice(0, 50).filter(row);
  const columns = [...new Set(rows.flatMap((item) => Object.keys(item)))].filter((key) =>
    rows.some((item) => item[key] == null || typeof item[key] !== "object"),
  );
  if (!columns.length) return null;
  const headers = [...columns, "query_spec", "coverage_note"];
  return (
    [
      headers.map(cell).join(","),
      ...rows.map((item) =>
        [
          ...columns.map((key) => item[key]),
          envelope.evidence.query_spec,
          envelope.evidence.coverage.note,
        ]
          .map(cell)
          .join(","),
      ),
    ].join("\r\n") + "\r\n"
  );
}
