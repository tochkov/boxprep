// Optional integration test. Run with Node and Playwright's Chromium installed.
const { chromium } = require("playwright");
const { execFileSync, spawn } = require("node:child_process");
const assert = require("node:assert/strict");
const { once } = require("node:events");
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");

async function test() {
  const browser = await chromium.launch();
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "boxprep-"));
  const recipe = path.join(temp, "recipe.json");
  let child;
  try {
    const page = await browser.newPage({ viewport: {width: 375, height: 750} });
    page.setDefaultTimeout(6000);
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.setContent(execFileSync("./boxprep", ["builder"], {encoding:"utf8"}));
    assert.equal(await page.evaluate(()=>document.body.scrollWidth),375);
    await page.getByText("3D studio",{exact:true}).click();
    assert.equal(await page.locator("#presets [aria-pressed=true]").innerText(),"3D studio");
    await page.locator("#next").click();
    await page.locator("#name").fill("");
    await page.locator("#back").click();
    assert.equal(await page.locator("#next").isEnabled(),true);
    await page.getByText("Web development",{exact:true}).click();
    await page.locator('[value="gh"]').uncheck();
    await page.locator("#instructions").fill("Keep changes focused.\n<script>fail()</script>");
    await page.locator("#next").click();
    const [download] = await Promise.all([page.waitForEvent("download"),page.locator("#next").click()]);
    await download.saveAs(recipe);
    const saved = JSON.parse(fs.readFileSync(recipe));
    assert.deepEqual(saved.tools,["git","node"]);
    assert.deepEqual(saved.agents,["codex"]);
    assert.deepEqual(saved.skills,["web-design-guidelines"]);
    await page.locator("#back").click();
    await page.locator('[value="codex"]').uncheck();
    assert.equal(await page.locator("#next").isDisabled(),true);

    child = spawn("./boxprep", ["setup","--dry-run"],{env:{...process.env,DISPLAY:"",WAYLAND_DISPLAY:""}});
    const exit = once(child, "exit");
    let output = "";
    child.stdout.on("data",chunk => {output+=chunk;});
    await once(child.stdout, "data");
    const link = output.match(/http:\/\/127\.0\.0\.1:\d+\/\S+/)[0];
    const forbidden = await page.request.post(link,{data:saved,headers:{Origin:"https://example.com"}});
    assert.equal(forbidden.status(),403);
    await page.goto(link);
    await page.setInputFiles("#file",recipe);
    await page.locator('[value="codex"]:checked').waitFor();
    await page.locator("#next").click();
    assert.deepEqual(JSON.parse(await page.locator("#json").textContent()),saved);
    await page.locator("#next").click();
    await page.getByText("Preview sent").waitFor();
    assert.equal((await exit)[0],0);
    assert.match(output,/Preview only/);
    assert.doesNotMatch(output,/GitHub CLI/);
    assert.deepEqual(errors,[]);
    console.log("Wizard export, import, origin protection and terminal handoff passed.");
  } finally {
    child?.kill();
    fs.rmSync(temp,{force:true,recursive:true});
    await browser.close();
  }
}
test().catch(error=>{console.error(error);process.exitCode=1;});
