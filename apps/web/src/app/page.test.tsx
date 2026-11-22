import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { vi } from "vitest";

import { ThemeProvider } from "@/components/theme-provider";

import Home from "./page";

vi.mock("@/components/filters/filter-bar", () => ({
  FilterBar: () => <div aria-label="Shared data filters" />,
}));
vi.mock("@/components/dashboard/command-centre", () => ({
  CommandCentre: () => <div>Documented dashboard metrics</div>,
}));

describe("Command Centre route", () => {
  it("identifies the workspace and governed scope", () => {
    render(
      <ThemeProvider>
        <Home />
      </ThemeProvider>,
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Command Centre");
    expect(screen.getByText(/Oyo, Ogun, and Kwara/i)).toBeInTheDocument();
    expect(screen.getByText(/documented dashboard metrics/i)).toBeInTheDocument();
  });
});
