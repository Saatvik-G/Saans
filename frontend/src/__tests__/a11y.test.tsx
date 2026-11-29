import { render, waitFor } from "@testing-library/react";
import { axe } from "jest-axe";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as apiClient from "../services/apiClient";
import { MOCK_COMMUNITY_BRIEF, MOCK_PLAN_RESPONSE } from "./mockData";

describe("WCAG 2.2 AA Automated jest-axe Accessibility Suite", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "generatePlanApi").mockResolvedValue(MOCK_PLAN_RESPONSE);
    vi.spyOn(apiClient, "generateCommunityBriefApi").mockResolvedValue(MOCK_COMMUNITY_BRIEF);
  });

  it("passes jest-axe with zero accessibility violations across all 5 main sections", async () => {
    const { container, getByTestId } = render(<App />);

    await waitFor(() => {
      expect(getByTestId("headline-verdict")).toBeInTheDocument();
    });

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
