# Contributing

Try a recipe from a clean checkout before changing the installer. To add an option, keep the [catalog](recipes/catalog.json), installation and checks in sync. Presets should work without requiring an unselected account. Keep VM-specific changes in the VM manager or its desktop files.

## Local checks

```sh
python3 -m unittest discover -s tests -b
shellcheck -S warning remote/manage vm/init vm/desktop/yolovm-guest
```

The Python tests use temporary homes and a recording Incus substitute. They do not install software or create machines.

For the browser test, use Node.js with Playwright and its Chromium build. It checks export, import, editing, request origin and the terminal handoff in preview mode.

```sh
npm install --prefix .test-browser --no-save playwright@1.65.1
.test-browser/node_modules/.bin/playwright install chromium
NODE_PATH="$PWD/.test-browser/node_modules" node tests/wizard.cjs
```

## Manual release checks

Use disposable boxes with no personal accounts. Record the OS, result and skipped checks.

1. Apply a recipe on a fresh Ubuntu server, run doctor and apply it again. The second pass should skip the installed software and preserve local notes.
2. On a prepared Incus host, run the [VM quickstart](vm/README.md). Write a file, stop, snapshot, restart, change the file, stop, restore, start and check the original contents.
3. On a separate VM, try `--desktop`. Verify boot, browser, remote desktop and the sign-ins you selected. Never publish credentials, pairing codes or local profiles.
4. Check network rules with a temporary listener you control. Confirm the host can reach it before checking that a peer VM cannot.
