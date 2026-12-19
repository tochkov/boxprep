# YOLO VM

Give an agent its own Ubuntu computer on your hardware. YOLO VM handles disks, networking and power. [Boxprep](../README.md) installs a recipe inside each VM.

Run these commands from the repository root. The host needs Ubuntu 26.04 on Intel or AMD, hardware virtualization enabled, and access to `/dev/kvm`.

## Prepare the host once

```sh
./yolovm host init
```

This uses sudo to install Incus and the desktop viewer if Incus is missing, enable startup services and grant your account Incus administrator access. It prepares a storage pool, the `yolovmbr0` bridge, network rules, a VM profile and a cached Ubuntu desktop image. It reuses these names on subsequent runs. Review [the profile](host/incus-preseed.yaml) and [network rules](host/network-acl.json) first if you already use Incus.

Log out and back in after joining `incus-admin`. On GNOME, optional flags `--keep-awake --lock-after 10` prevent automatic suspend on AC power and lock the screen after ten idle minutes.

## Create a box

```sh
./yolovm doctor
./yolovm create studio --wizard
./yolovm auth studio
./yolovm sh studio
```

Pick your software in the browser or replace `--wizard` with `--recipe web` or `--recipe recipe.json` to apply a [preset or JSON file](../docs/recipes.md). The default is `coding`. Each machine starts with 4 CPUs, 8 GiB of RAM and a 50 GiB disk. Override these with `--cpu`, `--mem` and `--disk` at creation.

The guest boots a desktop and signs in as `ubuntu` with passwordless sudo. Agents use their standard permissions with a normal recipe. The VM starts with the host and stays running when you close the shell or viewer.

| Task | Command |
| --- | --- |
| List VMs | `./yolovm ls` |
| Open the local console | `./yolovm desktop studio` |
| Check installed software | `./yolovm doctor studio` |
| Retry a failed install | `./yolovm provision studio` |
| Apply a different recipe | `./yolovm provision studio --recipe recipe.json` |
| Power control | `./yolovm stop studio`, `start studio`, `restart studio` |
| Remove the VM and its snapshots | `./yolovm delete studio` |

If setup stopped before copying the recipe, pass `--recipe` again. Use `--force` on stop or restart only when a clean shutdown fails.

## Try a change and roll it back

```sh
./yolovm stop studio
./yolovm snapshot studio clean
./yolovm start studio
# Try the change, then save any work you want to keep elsewhere.
./yolovm stop studio
./yolovm snapshots studio
./yolovm restore studio clean
./yolovm start studio
```

Restore replaces the VM disk with the snapshot, including saved logins. Actions on external services stay in effect. Restore and delete require confirmation. Use `--yes` for unattended operation.

## Full desktop option

`./yolovm create studio --desktop` opts into the original YOLO workflow with a fixed recipe, Chrome, ChatGPT, Claude Remote Control, RDP and Tailscale. It enables broad agent permissions, automatic desktop login and an unencrypted guest keyring. Use accounts intended for the agent. Anything signed in on this desktop is within its reach.

1. Before connecting Tailscale, review [the sample policy](host/tailscale-policy.json). It trusts all tailnet members. Merge only the rules appropriate for your network and check that other grants do not let tagged VMs initiate connections.
2. Run `./yolovm auth studio` and follow each sign-in prompt. Use `--no-tailscale`, `--no-gh`, `--no-claude` or `--no-chatgpt` to skip accounts. Confirm the VM has `tag:yolovm` if connected. Authentication restarts the guest.
3. Run `./yolovm desktop studio` for the local viewer and private RDP login. Finish browser extension sign-ins there. A permitted Mac can connect over RDP using the VM name. Treat the displayed password and any pairing codes as private.
4. After changing desktop settings, run `./yolovm provision studio` and restart. Remove stale devices from Tailscale after deletion.

## Network and compatibility

The bridge rejects traffic to the listed private, shared, link-local and special ranges and disables IPv6. Port isolation separates guest NICs. The bridge provides DNS and DHCP. Internet access remains available. Check additional networks, tunnels and application permissions separately. A failed ping alone cannot prove isolation.

VMs using the `yolovm-dev` profile without a Boxprep marker appear as legacy. Keep the [original CLI](https://github.com/tochkov/yolovm/tree/bf96b35f29afb97dbd9a38010adb1f7760a0390d) for provisioning them. Try a new VM before moving work over.
