import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as apiClient from "../services/apiClient";
import { cacheOfflineState } from "../services/storage";
import { MOCK_PLAN_RESPONSE } from "./mockData";

describe("Offline PWA Fallback Behavior", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it("renders last cached snapshot and plan with offline banner when network calls fail", async () => {
    cacheOfflineState(MOCK_PLAN_RESPONSE.snapshot, MOCK_PLAN_RESPONSE, MOCK_PLAN_RESPONSE.profile);

    vi.spyOn(apiClient, "generatePlanApi").mockRejectedValue(new Error("Network offline"));
    vi.spyOn(apiClient, "generateCommunityBriefApi").mockRejectedValue(
      new Error("Network offline")
    );

    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Offline Mode/i);
      expect(screen.getByTestId("headline-verdict")).toHaveTextContent(
        "Today's AQI in Delhi is 428"
      );
    });
  });
});
