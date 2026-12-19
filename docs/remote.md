# Remote sessions

Already using aibox? The same commands are available as `./boxprep remote`, and the `aibox` entry point remains available. Both use the existing server definitions in `~/.config/aibox/rc`. This is optional and separate from applying recipes.

Use Linux with a systemd user session, Python 3, sudo, curl and jq. Install Claude Code and/or the ChatGPT desktop app before using their respective commands. Standalone Codex sign-in uses `./boxprep auth`. Desktop pairing uses the Codex bundled with ChatGPT.

```sh
./boxprep remote                     # Versions, sessions and sign-in state
./boxprep remote auth claude         # Sign in from a terminal
./boxprep remote rc claude ~/work    # Trust and serve this directory
./boxprep remote rc rm work          # Stop serving it
./boxprep remote rc chatgpt --pair   # Enable remote access and print a pairing code
./boxprep remote update              # Update agents and restart stale sessions when idle
./boxprep remote restart claude      # Wait for busy sessions before restarting
```

**Optional boot setup.** `./boxprep remote setup` installs the user service, enables lingering, offers to take over manually started Claude servers and installs a sudoers rule for refreshing apt indexes and upgrading the ChatGPT and Claude desktop packages. It asks for sudo in the terminal. The YOLO desktop handles its own startup through `yolovm auth`.

The remote commands can restart applications and change directory trust. Use only directories you intend to share with agents. `restart --now` interrupts busy sessions. Pairing depends on the desktop app’s internal settings. If it cannot find those settings, start the app once or connect through its own settings.
