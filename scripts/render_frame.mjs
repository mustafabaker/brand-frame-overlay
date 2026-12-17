import { chromium } from "/home/mustafabaker/.config/opencode/skills/app-designer/node_modules/playwright-core/index.mjs";
import { pathToFileURL } from "node:url";
import fs from "node:fs";

const [svg, png, w = "1080", h = "1350"] = process.argv.slice(2);
if (!svg || !png) {
  console.error("usage: node render_frame.mjs FRAME.svg OUT.png [width height]");
  process.exit(1);
}
const browser = await chromium.launch({
  executablePath: process.env.APP_DESIGNER_CHROME || undefined,
  headless: true,
});
const page = await browser.newPage({
  viewport: { width: Number(w), height: Number(h) },
  deviceScaleFactor: 1,
});
await page.goto(pathToFileURL(svg).href, { waitUntil: "load" });
await page.evaluate(() => document.fonts.ready);
await page.screenshot({ path: png, omitBackground: true });
console.log("OK", png, fs.statSync(png).size, "bytes");
await browser.close();
