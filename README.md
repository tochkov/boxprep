# Boxprep

Set up a computer for AI agents. Choose the agents and tools, add instructions once, and save the choices as a recipe. Reuse it on a spare PC, a VPS or a new [YOLO VM](vm/README.md).

## Set up this machine

Use Ubuntu 26.04 on Intel or AMD (x86-64), Python 3 and a regular account with sudo access. If Git is missing, install it with `sudo apt install git`.

```sh
git clone https://github.com/tochkov/boxprep.git
cd boxprep
./boxprep setup
```

Choose a recipe in the browser, review it and click **Set up this box**. Return to the terminal for progress and any sudo prompts. Run `./boxprep auth` to sign in and `./boxprep doctor` to check the installation.

**On a server over SSH?** The wizard prints a port forwarding command. You can also skip the browser and run `./boxprep setup web` on the server.

<details>
<summary>See the recipe builder</summary>

![Boxprep with Web development selected and shared instructions for the agent](docs/builder.png)

</details>

## Start with a recipe

| Recipe | What you get |
| --- | --- |
| `coding` | Claude Code and Git |
| `web` | Codex, Git, GitHub CLI, Node.js, npm and Vercel’s Web Design Guidelines skill |
| `studio` | Codex, Git, Blender and Python with venv |

Pick either agent or both. Add T3 Code for managing sessions. [How recipes work](docs/recipes.md)

```sh
./boxprep setup web --dry-run       # Review without installing
./boxprep setup recipe.json         # Apply a recipe you saved
./boxprep update                    # Refresh the last successful setup
./boxprep builder > boxprep.html    # Create an offline builder for another device
```

Setup installs missing software. It keeps existing apps, leaves agent permissions alone and asks for sign-in separately. Run it again after an interrupted install. A recipe describes your choices, so review any shared instructions before applying it.

## Prefer a separate computer?

[YOLO VM](vm/README.md) creates Ubuntu VMs on an Incus host. After the one-time host setup, run `./yolovm create studio --wizard` or pass `--recipe web` to skip the wizard. Each VM gets its own files and logins. Boxprep works independently of Incus.

**Upgrading from aibox?** The original session controls are under [`boxprep remote`](docs/remote.md). Existing `aibox` links still work.

[Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
