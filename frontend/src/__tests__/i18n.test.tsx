import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as apiClient from "../services/apiClient";
import { MOCK_COMMUNITY_BRIEF, MOCK_PLAN_RESPONSE } from "./mockData";

describe("Multilingual (English & Hindi) i18n Suite", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "generatePlanApi").mockResolvedValue(MOCK_PLAN_RESPONSE);
    vi.spyOn(apiClient, "generateCommunityBriefApi").mockResolvedValue(MOCK_COMMUNITY_BRIEF);
  });

  it("toggles between English and Hindi and updates lang attributes and labels", async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByTestId("headline-verdict")).toBeInTheDocument();
    });

    const langBtn = screen.getByRole("button", { name: /Switch language to Hindi/i });
    fireEvent.click(langBtn);

    await waitFor(() => {
      expect(document.documentElement.lang).toBe("hi");
      expect(screen.getByText(/स्मॉग के मौसम में समझदारी से सांस लें/i)).toBeInTheDocument();
    });
  });
});
