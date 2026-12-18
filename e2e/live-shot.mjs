// Takes a screenshot of the live deployment: node live-shot.mjs <url> <out.png>
import { chromium } from '@playwright/test';
const [url, out] = process.argv.slice(2);
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
await page.goto(url);
await page.getByTestId('result-row').first().waitFor();
await page.screenshot({ path: out, fullPage: false });
await browser.close();
