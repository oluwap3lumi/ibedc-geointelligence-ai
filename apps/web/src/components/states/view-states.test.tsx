import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { EmptyState, ErrorState, LoadingState } from "./view-states";

describe("shared view states", () => {
  it("announces loading without exposing decorative skeletons", () => {
    render(<LoadingState label="Loading governed records" />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading governed records");
  });
  it("provides meaningful empty and retryable error states", () => {
    const retry = vi.fn();
    const { rerender } = render(<EmptyState title="No records" description="Adjust filters" />);
    expect(screen.getByRole("heading", { name: "No records" })).toBeInTheDocument();
    rerender(<ErrorState onRetry={retry} />);
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(retry).toHaveBeenCalledOnce();
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });
});
