import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const BASE = "http://127.0.0.1:5173";
const OUT = "../screenshots";
mkdirSync(OUT, { recursive: true });

const results = [];
const check = (name, cond, detail = "") => {
  results.push({ name, cond });
  console.log(`[${cond ? "PASS" : "FAIL"}] ${name} ${detail}`);
};

async function login(page, email) {
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', "Password1!");
  await page.getByRole("button", { name: "Sign In" }).click();
  await page.waitForURL("**/dashboard", { timeout: 10000 });
}

async function logout(page) {
  await page.getByRole("button", { name: "Logout" }).click();
  await page.waitForURL("**/login", { timeout: 10000 });
}

async function openEvent(page, eventNumber) {
  await page.getByText(eventNumber, { exact: true }).first().click();
  await page.waitForURL("**/events/**", { timeout: 10000 });
}

const run = async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });

  // 1. Login page
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.screenshot({ path: `${OUT}/01-login.png` });
  check("Login page renders branding", await page.getByText("HECO").first().isVisible());

  // 2. ECM dashboard
  await login(page, "ecm@hawaiianelectric.com");
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${OUT}/02-ecm-dashboard.png`, fullPage: true });
  check("Dashboard shows Oahu event", await page.getByText("IGP-2026-OAHU-001").first().isVisible());

  // 3. ECM → OPEN event → Submittals (sealed lock)
  await openEvent(page, "IGP-2026-OAHU-001");
  await page.getByRole("button", { name: "Submittals" }).click();
  await page.waitForTimeout(400);
  const sealedVisible = await page.getByText("Submittals are sealed").isVisible();
  check("Buyer sees sealed-bid lock on OPEN event", sealedVisible);
  await page.screenshot({ path: `${OUT}/03-ecm-submittals-sealed.png`, fullPage: true });

  // 4. ECM → Audit Trail
  await page.getByRole("button", { name: "Audit Trail" }).click();
  await page.waitForTimeout(400);
  check("Audit trail visible to ECM", await page.getByText("Sealed Bid Integrity").isVisible());
  await page.screenshot({ path: `${OUT}/04-ecm-audit.png`, fullPage: true });

  // 5. Proposer view of OPEN event → own submittals + upload form
  await logout(page);
  await login(page, "lana@sunpacific.com");
  await openEvent(page, "IGP-2026-OAHU-001");
  await page.getByRole("button", { name: "2. Upload Documents" }).click();
  await page.waitForTimeout(400);
  check(
    "Proposer sees own submittals",
    await page.getByText("SunPacific_P1_Proposal.pdf").isVisible()
  );
  check("Proposer sees upload form", await page.getByRole("button", { name: "Submit Document" }).isVisible());
  await page.screenshot({ path: `${OUT}/05-proposer-submittals.png`, fullPage: true });

  // 6. IO view of CLOSED event → unsealed submittals + late flag
  await logout(page);
  await login(page, "observer@puc.hawaii.gov");
  await openEvent(page, "IGP-2025-MAUI-007");
  await page.getByRole("button", { name: "Submittals" }).click();
  await page.waitForTimeout(400);
  check("IO sees unsealed bids after close", await page.getByText("unsealed and available").isVisible());
  check("Late submittal flagged", await page.getByText("LATE").first().isVisible());
  await page.screenshot({ path: `${OUT}/06-io-closed-unsealed.png`, fullPage: true });

  await browser.close();

  const passed = results.filter((r) => r.cond).length;
  console.log(`\n${passed}/${results.length} UI checks passed`);
  process.exit(passed === results.length ? 0 : 1);
};

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
