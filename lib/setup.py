"""Install only catalog entries. Recipe values never become shell commands."""

import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import files
from .recipes import SAVED, describe

# Tool ID -> executable names, Debian packages.
APT = {
    "git": (["git"], ["git"]),
    "gh": (["gh"], ["gh"]),
    "node": (["node", "npm"], ["nodejs", "npm"]),
    "python": (["python3"], ["python3-venv"]),
    "blender": (["blender"], ["blender"]),
}
INSTALLERS = {
    "claude": ("https://claude.ai/install.sh", "bash", ["stable"]),
    "codex": ("https://chatgpt.com/codex/install.sh", "sh", []),
    "t3": ("https://t3.codes/install.sh", "sh", []),
}
LOGINS = {
    "claude": (["claude", "auth", "status"], ["claude", "auth", "login"]),
    "codex": (["codex", "login", "status"], ["codex", "login", "--device-auth"]),
    "gh": (["gh", "auth", "status"], ["gh", "auth", "login", "--web"]),
}


def present(item):
    if (
        item == "python"
        and subprocess.run(
            ["dpkg-query", "-W", "-f=${Status}", "python3-venv"], capture_output=True
        ).stdout
        != b"install ok installed"
    ):
        return False
    commands = APT[item][0] if item in APT else [item]
    return all(shutil.which(command) for command in commands)


def selected(recipe):
    return recipe["tools"] + recipe["agents"]


def missing(recipe, home):
    for item in selected(recipe):
        if not present(item):
            yield item
    for path, data in files.instruction_files(recipe, home):
        if not path.exists() or path.read_bytes() != data:
            yield str(path)
    for path, _, digest in files.skill_files(recipe, home):
        if not files.matches(path, digest):
            yield str(path)


def sign_ins(recipe, interactive=False):
    for item in selected(recipe):
        if item not in LOGINS or not present(item):
            continue
        check, login = LOGINS[item]
        try:
            if subprocess.run(check, capture_output=True, timeout=15).returncode == 0:
                print(f"Signed in · {item}")
                continue
        except subprocess.TimeoutExpired:
            print(f"Could not check {item} sign-in.")
        if interactive:
            subprocess.run(login, check=True)
        else:
            print("Sign in when ready · " + " ".join(login))


def doctor(recipe):
    print(describe(recipe))
    problems = list(missing(recipe, Path.home()))
    if problems:
        print("Missing or changed · " + ", ".join(problems))
        print("Run boxprep setup with this recipe to repair it.")
        return 1
    print("All selected software and files are present.")
    sign_ins(recipe)
    return 0


def install_app(item):
    url, shell, args = INSTALLERS[item]
    print(f"Installing {item} from {url}", flush=True)
    with tempfile.TemporaryDirectory() as temp:
        script = Path(temp) / "install.sh"
        subprocess.run(
            ["curl", "-fsSL", "--proto", "=https", "--max-time", "90", "-o", script, url],
            check=True,
        )
        subprocess.run(
            [shell, script, *args],
            env=dict(os.environ, CODEX_NON_INTERACTIVE="true"),
            stdin=subprocess.DEVNULL,
            check=True,
        )


def apply(recipe, *, update=False, dry_run=False):
    print(describe(recipe), flush=True)
    items = selected(recipe)
    packages = [
        pkg
        for item in items
        if item in APT and (update or not present(item))
        for pkg in APT[item][1]
    ]
    apps = [item for item in items if item in INSTALLERS and (update or not present(item))]
    if (
        update
        and "codex" in apps
        and Path(shutil.which("codex") or "").resolve() == Path("/usr/lib/chatgpt/resources/codex")
    ):
        apps.remove("codex")
        print("Codex is bundled with ChatGPT. Use boxprep remote update chatgpt to update it.")
    if apps and not shutil.which("curl"):
        packages.extend(["curl", "ca-certificates"])
    if packages:
        print("System packages · " + " ".join(packages), flush=True)
    for app in apps:
        print(f"User install · {INSTALLERS[app][0]}", flush=True)
    if dry_run:
        for path, _ in files.instruction_files(recipe, Path.home()):
            print(f"Instructions · {path}")
        for path, _, _ in files.skill_files(recipe, Path.home()):
            print(f"Skill · {path}")
        print("Preview only. No changes made.")
        return

    if os.geteuid() == 0:
        raise ValueError(
            "Run Boxprep as the user who will use the agents. It asks for sudo when needed."
        )
    if not shutil.which("apt-get") or platform.machine() != "x86_64":
        raise ValueError("Setup requires an x86-64 Ubuntu machine with apt.")
    changes = files.prepare(recipe, Path.home())
    if packages:
        apt = [
            "sudo",
            "env",
            "DEBIAN_FRONTEND=noninteractive",
            "apt-get",
            "-o",
            "DPkg::Lock::Timeout=300",
        ]
        for operation in (["update"], ["install", "-y", "--no-install-recommends", *packages]):
            print(f"Running apt-get {operation[0]}…", flush=True)
            # Keep sudo prompts on the terminal. Only replay apt's bulk output if it failed.
            result = subprocess.run(
                [*apt, *operation], stdout=subprocess.PIPE, text=True, check=False
            )
            if result.returncode:
                print(result.stdout[-2000:])
                result.check_returncode()
    for item in apps:
        install_app(item)
        if not present(item):
            raise ValueError(f"{item} is missing from PATH after installation.")
    for path, data in changes.items():
        files.save(path, data)
    problems = list(missing(recipe, Path.home()))
    if problems:
        raise ValueError("Setup incomplete. Missing " + ", ".join(problems))
    files.save_recipe(SAVED, recipe)
    print(f"Setup complete. Recipe saved to {SAVED}.")
    sign_ins(recipe)
