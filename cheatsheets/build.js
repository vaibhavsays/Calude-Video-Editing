// Render a cheat-sheet page (HTML) to PDF with the bundled Chromium.
//   node cheatsheets/build.js cheatsheets/<topic>/index.html cheatsheets/<topic>/<Name>.pdf
// Pages are laid out 1080 px wide and 1527 px tall (A4's ratio, large type that reads on a phone without zooming) and
// printed onto true A4 sheets by scaling 1080 px to 210 mm. The page sets window.__ready once its fonts and content are in.
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const [html, pdf] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto("file://" + path.resolve(html));
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 20000 });
  const overflow = await page.evaluate(() => [...document.querySelectorAll(".page")]
    .map((p, i) => [i + 1, p.scrollHeight - p.clientHeight]).filter(([, d]) => d > 0));
  if (overflow.length) console.log("WARNING: content taller than the page on", JSON.stringify(overflow));
  await page.pdf({ path: pdf, format: "A4", scale: (210 / 25.4 * 96) / 1080, margin: { top: 0, right: 0, bottom: 0, left: 0 },
                  printBackground: true });
  await browser.close();
  console.log("Wrote", path.resolve(pdf));
})();
