"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import type { components } from "@/lib/api-types";

const actions = {
  login: "Sign-in",
  query: "Query",
  tool: "Copilot tool",
  export_create: "Export created",
  export_download: "Export download",
  audit_read: "Audit view",
};

export default function AuditPage() {
  const [action, setAction] = useState("");
  const [role, setRole] = useState("");
  const [before, setBefore] = useState<number | null>(null);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const events = useQuery({
    queryKey: ["admin-audit", action, role, before],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (action) params.set("action", action);
      if (role) params.set("actor_role", role);
      if (before) params.set("before", String(before));
      const response = await fetch(`${apiBase}/admin/audit?${params}`, {
        credentials: "include",
      });
      if (response.status === 401) throw new Error("Sign in to view audit events.");
      if (response.status === 403) throw new Error("Administrator access is required.");
      if (!response.ok) throw new Error("Audit storage is unavailable.");
      return (await response.json()) as components["schemas"]["AuditPage"];
    },
    enabled: Boolean(apiBase),
    retry: false,
  });

  return (
    <section className="space-y-5">
      <h1 className="text-3xl font-semibold">Audit log</h1>
      <div className="flex flex-wrap gap-4">
        <label className="space-y-1">
          <span className="block text-sm">Event</span>
          <select
            className="rounded border border-input bg-card p-2"
            value={action}
            onChange={(event) => {
              setAction(event.target.value);
              setBefore(null);
            }}
          >
            <option value="">All events</option>
            {Object.entries(actions).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1">
          <span className="block text-sm">Role</span>
          <select
            className="rounded border border-input bg-card p-2"
            value={role}
            onChange={(event) => {
              setRole(event.target.value);
              setBefore(null);
            }}
          >
            <option value="">All roles</option>
            <option value="viewer">Viewer</option>
            <option value="analyst">Analyst</option>
            <option value="admin">Admin</option>
          </select>
        </label>
      </div>
      {!apiBase ? (
        <p role="alert">The API is unavailable.</p>
      ) : events.isPending ? (
        <p role="status">Loading audit events…</p>
      ) : events.isError ? (
        <div className="space-y-2">
          <p role="alert">{events.error.message}</p>
          <Button variant="outline" onClick={() => void events.refetch()}>
            Retry
          </Button>
        </div>
      ) : events.data.events.length === 0 ? (
        <p role="status">No audit events match these filters.</p>
      ) : (
        <div className="overflow-x-auto rounded border border-border">
          <table className="w-full min-w-3xl text-left text-sm">
            <thead className="bg-muted">
              <tr>
                {[
                  "Recorded (UTC)",
                  "Role",
                  "Event",
                  "Endpoint",
                  "Status",
                  "Rows",
                  "Filters",
                  "Request",
                  "Session",
                ].map((label) => (
                  <th key={label} scope="col" className="p-2">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {events.data.events.map((entry) => (
                <tr key={entry.id} className="border-t border-border">
                  <td className="p-2">
                    {new Date(entry.occurred_at).toISOString().replace("T", " ").slice(0, 19)}
                  </td>
                  <td className="p-2">{entry.actor_role ?? "Anonymous"}</td>
                  <td className="p-2">
                    {actions[entry.action as keyof typeof actions] ?? entry.action}
                    {entry.tool ? ` · ${entry.tool}` : ""}
                  </td>
                  <td className="p-2">{entry.endpoint}</td>
                  <td className="p-2">{entry.status_code}</td>
                  <td className="p-2">{entry.row_count ?? "—"}</td>
                  <td className="p-2">{entry.filters.join(", ") || "—"}</td>
                  <td className="p-2 font-mono text-xs">{entry.request_ref}</td>
                  <td className="p-2 font-mono text-xs">{entry.session_ref ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="flex gap-2">
        <Button variant="outline" disabled={!before} onClick={() => setBefore(null)}>
          Newest events
        </Button>
        <Button
          variant="outline"
          disabled={!events.data?.next_before}
          onClick={() => setBefore(events.data?.next_before ?? null)}
        >
          Older events
        </Button>
      </div>
    </section>
  );
}
