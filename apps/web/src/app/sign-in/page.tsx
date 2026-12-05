"use client";

import { type FormEvent, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function SignInPage() {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
    if (!apiBase) {
      setError("The API is unavailable.");
      return;
    }
    const fields = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      const response = await fetch(`${apiBase}/auth/login`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: fields.get("username"),
          password: fields.get("password"),
        }),
      });
      if (!response.ok) {
        setError(
          response.status === 401 ? "Invalid sign-in credentials." : "Sign-in is unavailable.",
        );
        return;
      }
      // A full navigation clears application state from the previous identity.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/");
    } catch {
      setError("Could not reach the sign-in service.");
    } finally {
      setPending(false);
    }
  }

  if (process.env.NEXT_PUBLIC_PAGES_PREVIEW === "1") {
    return (
      <section className="mx-auto max-w-md space-y-4 rounded-xl border border-border bg-card p-6">
        <h1 className="text-3xl font-semibold">Sign-in</h1>
        <p className="text-sm text-muted-foreground">
          Sign-in is available on the private deployment.
        </p>
        <Link href="/" className="text-sm font-semibold text-primary underline">
          Return to Command Centre
        </Link>
      </section>
    );
  }

  return (
    <section className="mx-auto max-w-md space-y-5 rounded-xl border border-border bg-card p-6">
      <h1 className="text-3xl font-semibold">Development sign-in</h1>
      <form method="post" className="space-y-4" onSubmit={signIn}>
        <label className="block space-y-1">
          <span>Account</span>
          <select
            name="username"
            className="block w-full rounded-md border border-input bg-background p-2"
          >
            <option value="viewer">Viewer</option>
            <option value="analyst">Analyst</option>
            <option value="admin">Admin</option>
          </select>
        </label>
        <label className="block space-y-1">
          <span>Password</span>
          <input
            name="password"
            type="password"
            autoComplete="current-password"
            required
            maxLength={256}
            className="block w-full rounded-md border border-input bg-background p-2"
          />
        </label>
        {error ? <p role="alert">{error}</p> : null}
        <Button type="submit" disabled={pending}>
          {pending ? "Signing in…" : "Sign in"}
        </Button>
      </form>
      <Link href="/admin/audit" className="block text-sm text-primary underline">
        Administrator audit log
      </Link>
    </section>
  );
}
