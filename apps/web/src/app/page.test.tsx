import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import Home from "./page";

describe("Phase 0 home page", () => {
  it("identifies the application without exposing asset data", () => {
    render(<Home />);

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Trusted utility intelligence starts with governed data.",
    );
    expect(screen.getByText(/real asset data remains private/i)).toBeInTheDocument();
  });
});
