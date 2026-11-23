/**
 * Bộ kiểm thử E2E smoke cho giao diện web Griductive trên Playwright.
 * Xác minh trang tải thành công, biểu tượng SVG tải hợp lệ và các tương tác cơ bản hoạt động.
 */
import { expect, test } from "@playwright/test";

test("trang chính tải đầy đủ lưới nghi phạm, tài nguyên SVG và sheet cài đặt", async ({
  page,
}) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (err) => pageErrors.push(err.message));

  await page.goto("/?seed=260420", { waitUntil: "networkidle" });

  // Đóng hộp thoại hướng dẫn lần đầu nếu xuất hiện.
  const tutorial = page.locator('[aria-label="Griductive Tutorial"]');
  if (await tutorial.isVisible().catch(() => false)) {
    await page.keyboard.press("Escape");
    await page.waitForTimeout(450);
  }

  // Xác nhận có đúng 9 thẻ mặc định (3x3) và ít nhất 1 thẻ đã lật ban đầu.
  await expect(page.locator('[data-testid^="suspect-card-"]')).toHaveCount(9);
  const revealedCount = await page
    .locator('[data-testid^="suspect-card-"][data-flipped="true"]')
    .count();
  expect(revealedCount).toBeGreaterThanOrEqual(1);

  // Kiểm tra tài nguyên SVG từ resources/assets trả về HTTP 200.
  const iconResp = await page.request.get("/assets/icon.svg");
  expect(iconResp.status()).toBe(200);
  const boltResp = await page.request.get("/assets/lightning.svg");
  expect(boltResp.status()).toBe(200);

  // Mở và đóng bottom sheet Settings.
  await page.locator('[data-testid="settings-btn"]').click();
  await expect(page.locator('[data-testid="settings-sheet"]')).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.locator('[data-testid="settings-sheet"]')).toHaveCount(0);

  expect(pageErrors).toEqual([]);
});
