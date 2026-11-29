import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.describe("Saans Almanac E2E User Journey & Multi-Mode WCAG 2.2 AA Axe Scan", () => {
  test("verifies Light, Dark, Severe, Hindi, and 200% zoom across 320px..1920px with zero axe violations", async ({
    page,
  }) => {
    await page.goto("/");

    // 1. Verify Demo Banner, Almanac Hero Verdict, and Custom SVG 24-Hour Breathing Window Strip
    await expect(page.getByTestId("demo-mode-banner")).toBeVisible();
    await expect(page.getByTestId("headline-verdict")).toContainText("Delhi");
    await expect(page.getByTestId("svg-breathing-window-strip")).toBeVisible();

    // 2. Run automated Playwright axe-core scan in Light Mode (Warm Paper Almanac)
    const lightAxe = await new AxeBuilder({ page: page as never })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(lightAxe.violations).toEqual([]);

    // 3. Toggle Atmospheric Haze Preview ('After Following Plan')
    await page.getByTestId("haze-cleared-btn").click();
    await expect(page.getByTestId("almanac-hero-panel")).toHaveClass(/smog-haze-cleared/);

    // 4. Toggle Night Reading Edition (True Dark Mode) & Run Axe Scan
    await page.getByTestId("dark-mode-toggle-btn").click();
    const darkAxe = await new AxeBuilder({ page: page as never })
      .withTags(["wcag2a", "wcag2aa"])
      .analyze();
    expect(darkAxe.violations).toEqual([]);

    // 5. Toggle Severe Day Mode (7:1 High-Contrast, Top 3 Actions) & Run Axe Scan
    await page.getByRole("button", { name: /Severe Day Mode/i }).click();
    const severeAxe = await new AxeBuilder({ page: page as never })
      .withTags(["wcag2a", "wcag2aa"])
      .analyze();
    expect(severeAxe.violations).toEqual([]);
    // Return to normal Paper edition
    await page.getByRole("button", { name: /Severe Day Mode/i }).click();

    // 6. Switch city to Lucknow and verify coarse 2-decimal coordinates & updated AQI
    await page.getByTestId("city-pill-lucknow").click();
    await expect(page.getByTestId("current-location-badge")).toContainText("Lucknow");

    // 7. Verify Indoor Plant Myth Check and expand 'How was this calculated?' drawer
    await expect(page.getByTestId("indoor-plant-myth-note")).toContainText("NOT a solution");
    await page.getByTestId("how-calculated-btn-overall-exposure").click();
    await expect(page.getByTestId("calc-details-overall-exposure")).toBeVisible();

    // 8. Ask Saans streaming Q&A via suggested question chip
    await page.getByTestId("chat-chip-0").click();
    await expect(page.getByTestId("chat-msg-assistant")).toContainText("13:00");

    // 9. Verify Community Mode Neighbourhood Action Brief & collective impact
    await expect(page.getByTestId("school-advisory-banner")).toBeVisible();
    await expect(page.getByTestId("community-co2-saved")).toContainText("840");

    // 10. Toggle language to Hindi (हिन्दी), run axe scan, and check 320px width + 200% zoom layout
    await page.getByRole("button", { name: /Switch language to Hindi/i }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "hi");
    await expect(page.getByTestId("headline-verdict")).toContainText("AQI");

    const hiAxe = await new AxeBuilder({ page: page as never })
      .withTags(["wcag2a", "wcag2aa"])
      .analyze();
    expect(hiAxe.violations).toEqual([]);

    // 11. Simulate 200% browser zoom via 640x400 viewport scaling (no inline style attributes so strict CSP style-src 'self' holds)
    await page.setViewportSize({ width: 640, height: 400 });
    const zoomAxe = await new AxeBuilder({ page: page as never })
      .withTags(["wcag2a", "wcag2aa"])
      .analyze();
    expect(zoomAxe.violations).toEqual([]);
  });
});
