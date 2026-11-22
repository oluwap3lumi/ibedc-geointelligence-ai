import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ThemeProvider } from "@/components/theme-provider";

import Home from "./page";

describe("Command Centre route", () => {
  it("identifies the workspace and governed scope", () => {
    render(
      <ThemeProvider>
        <Home />
      </ThemeProvider>,
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Command Centre");
    expect(screen.getByText(/Oyo, Ogun, and Kwara/i)).toBeInTheDocument();
    expect(screen.getByText(/workspace ready/i)).toBeInTheDocument();
  });
});
