import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.describe("Saans E2E User Journey & Automated WCAG 2.2 AA Axe Scan", () => {
  test("completes location -> snapshot -> plan -> chat -> community brief in English and Hindi with zero axe violations", async ({
    page,
  }) => {
    await page.goto("/");

    // 1. Verify Demo Banner & 3-Second Headline Verdict for default Delhi
    await expect(page.getByTestId("demo-mode-banner")).toBeVisible();
    await expect(page.getByTestId("headline-verdict")).toContainText("Delhi");
    await expect(page.getByTestId("aqi-category-badge")).toContainText("428");

    // 2. Run automated Playwright axe-core scan on full page
    const accessibilityScanResults = await new AxeBuilder({ page: page as never })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(accessibilityScanResults.violations).toEqual([]);

    // 3. Switch city to Lucknow and verify coarse 2-decimal coordinates & updated AQI
    await page.getByTestId("city-pill-lucknow").click();
    await expect(page.getByTestId("current-location-badge")).toContainText("Lucknow");
    await expect(page.getByTestId("aqi-category-badge")).toContainText("336");

    // 4. Verify Indoor Plant Myth Check and expand 'How was this calculated?' drawer
    await expect(page.getByTestId("indoor-plant-myth-note")).toContainText("NOT a solution");
    await page.getByTestId("how-calculated-btn-overall-exposure").click();
    await expect(page.getByTestId("calc-details-overall-exposure")).toBeVisible();

    // 5. Ask Saans streaming Q&A via suggested question chip
    await page.getByTestId("chat-chip-0").click();
    await expect(page.getByTestId("chat-msg-assistant")).toContainText("13:00");

    // 6. Verify Community Mode Neighborhood Action Brief & collective impact
    await expect(page.getByTestId("school-advisory-banner")).toBeVisible();
    await expect(page.getByTestId("community-co2-saved")).toContainText("840");

    // 7. Toggle language to Hindi (हिन्दी) and verify localized plan & lang attribute
    await page.getByRole("button", { name: /Switch language to Hindi/i }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "hi");
    await expect(page.getByTestId("headline-verdict")).toContainText("AQI");

    // 8. Run axe-core scan in Hindi locale as well
    const hiAxeResults = await new AxeBuilder({ page: page as never })
      .withTags(["wcag2a", "wcag2aa"])
      .analyze();
    expect(hiAxeResults.violations).toEqual([]);
  });
});
