import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as apiClient from "../services/apiClient";
import { MOCK_COMMUNITY_BRIEF, MOCK_PLAN_RESPONSE } from "./mockData";

describe("Saans App Component Flow", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "generatePlanApi").mockResolvedValue(MOCK_PLAN_RESPONSE);
    vi.spyOn(apiClient, "generateCommunityBriefApi").mockResolvedValue(MOCK_COMMUNITY_BRIEF);
    vi.spyOn(apiClient, "deleteProfileApi").mockResolvedValue({
      uid: "anon_test",
      deleted: true,
      message: "Deleted",
    });
  });

  it("renders live air snapshot, 3-second headline verdict, indoor plant myth check, and impact numbers", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId("headline-verdict")).toHaveTextContent(
        "Today's AQI in Delhi is 428 (Severe)"
      );
    });

    expect(screen.getByTestId("aqi-category-badge")).toHaveTextContent("Severe");
    expect(screen.getByTestId("svg-breathing-window-strip")).toBeInTheDocument();
    expect(screen.getByTestId("indoor-plant-myth-note")).toHaveTextContent(
      "Houseplants are NOT a solution"
    );
    expect(screen.getByTestId("total-reduction-pct")).toHaveTextContent("83%");

    // Toggle atmospheric haze preview
    fireEvent.click(screen.getByTestId("haze-cleared-btn"));
    expect(screen.getByTestId("almanac-hero-panel").className).toContain("smog-haze-cleared");

    // Toggle Night Reading Edition (true dark mode)
    fireEvent.click(screen.getByTestId("dark-mode-toggle-btn"));
    expect(screen.getByTestId("dark-mode-toggle-btn")).toHaveAttribute("aria-pressed", "true");
  });

  it("expands 'How was this calculated?' drawer and toggles accessible forecast data table", async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId("how-calculated-btn-overall-exposure")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByTestId("how-calculated-btn-overall-exposure"));
    expect(screen.getByTestId("calc-details-overall-exposure")).toHaveTextContent(
      "E_24h = (1/24) * Sum(t_i * C_i)"
    );

    fireEvent.click(screen.getByTestId("toggle-forecast-table-btn"));
    expect(screen.getByTestId("forecast-data-table")).toBeInTheDocument();
  });

  it("switches to Severe Day Mode (top 3 actions) and deletes user data on click", async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId("plan-actions-grid").children.length).toBe(6);
    });

    const severeBtn = screen.getByRole("button", { name: /Severe Day Mode/i });
    fireEvent.click(severeBtn);
    expect(screen.getByTestId("plan-actions-grid").children.length).toBe(3);

    const deleteBtn = screen.getByRole("button", { name: /Delete my data/i });
    fireEvent.click(deleteBtn);
    await waitFor(() => {
      expect(screen.getByTestId("data-deleted-banner")).toBeInTheDocument();
    });
  });

  it("handles browser geolocation permission denied gracefully without crashing", async () => {
    const mockGeolocation = {
      getCurrentPosition: vi.fn().mockImplementation((_success, error) => {
        if (error) {
          error(new Error("User denied Geolocation"));
        }
      }),
    };
    Object.defineProperty(globalThis.navigator, "geolocation", {
      value: mockGeolocation,
      configurable: true,
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId("headline-verdict")).toBeInTheDocument();
    });

    const geoBtn = screen.getByRole("button", { name: /Use my location/i });
    fireEvent.click(geoBtn);

    await waitFor(() => {
      expect(
        screen.getByText(/Location permission declined\. Using selected city preset\./i)
      ).toBeInTheDocument();
    });
  });
});
