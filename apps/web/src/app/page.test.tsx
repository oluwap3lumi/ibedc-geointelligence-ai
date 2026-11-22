import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ThemeProvider } from "@/components/theme-provider";

import Home from "./page";

describe("Phase 2 design-system showcase", () => {
  it("identifies the command centre and governance posture", () => {
    render(
      <ThemeProvider>
        <Home />
      </ThemeProvider>,
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "See the network. Know the evidence.",
    );
    expect(screen.getByText(/data foundation verified/i)).toBeInTheDocument();
    expect(screen.getByText(/no write paths/i)).toBeInTheDocument();
  });
});
