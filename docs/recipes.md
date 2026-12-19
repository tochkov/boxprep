# Recipes

A **box** is a machine where your agents work. An **agent** takes on a task. A **tool** helps it do the work. A **recipe** records your choices.

## A complete example

Save this as `recipe.json`, then run `./boxprep setup recipe.json --dry-run` to review it. Remove `--dry-run` to apply it.

```json
{
  "name": "Web review",
  "agents": ["claude", "codex"],
  "tools": ["git", "gh", "node", "t3"],
  "skills": ["web-design-guidelines"],
  "instructions": "Use npm. Run the tests before committing."
}
```

The [catalog](../recipes/catalog.json) lists the available IDs. You can install tools without an agent. Skills and instructions need at least one agent. Recipes accept only the listed fields and choices. They contain no shell commands.

## Use the wizard from a laptop

Run `./boxprep setup` on the target machine. With SSH, open a second terminal on your laptop and run the printed forwarding command, replacing `user@your-server` with your SSH destination. Open the private link in the laptop browser. The form accepts one submission, then closes. An unused link expires after 15 minutes.

You can also run `./boxprep builder > boxprep.html` to make a self-contained HTML file. Open it on any device and download the JSON. Copy the recipe to the target, or use **Open recipe** in another wizard. **Save JSON** on the review screen saves your choices before the install.

## What changes

- System tools come from Ubuntu packages. Claude Code, Codex and T3 Code use their publishers’ installers under your account. If the commands are missing from your shell after installation, open a new login shell and check that `~/.local/bin` is on your PATH.
- Boxprep saves the last successful recipe in `~/.config/boxprep/recipe.json`. To repair it, run `./boxprep setup ~/.config/boxprep/recipe.json`. You can reuse the file on another machine. Versions can change between installs.
- Instructions go in a marked section of `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md` for selected agents. Clearing the field removes that section for the selected agents. Other text stays in place. Keep credentials out of instructions because they travel with the recipe.
- The [Vercel skill](https://github.com/vercel-labs/agent-skills/tree/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/web-design-guidelines) and its reference file are pinned and checked before installation in `~/.claude/skills` or `~/.agents/skills`. Boxprep leaves differing local copies alone and reports the conflict.
- Removing a selection leaves existing programs, skills and accounts in place. `doctor` checks the selected commands and files. You can sign in later with `./boxprep auth`.

Boxprep runs directly on the selected machine. Agents have the access you grant them there. To put the agent on a separate system, [create a VM](../vm/README.md).
