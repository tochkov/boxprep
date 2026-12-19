"""Only edit the section we own in personal instruction files."""

import hashlib
import json
import os
import tempfile
from pathlib import Path
from urllib.request import urlopen

from .recipes import BEGIN, END

INSTRUCTIONS = {"claude": ".claude/CLAUDE.md", "codex": ".codex/AGENTS.md"}
SKILL_DIR = {"claude": ".claude/skills", "codex": ".agents/skills"}
REV = "18e8440f8e9eebe072fe1617bf19af957e942a97"
SKILL_URL = f"https://raw.githubusercontent.com/vercel-labs/agent-skills/{REV}/skills"
GUIDELINES = {
    "SKILL.md": "360b1240acfffa95e76373db9f837a1f28aba8f6d4c361e3d588be0eaefaa070",
    "references/command.md": "d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234",
}


def save(path, data):
    if path.is_symlink():
        raise ValueError(f"Won't replace a symbolic link: {path}")
    if path.exists() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(data)
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def save_recipe(path, recipe):
    save(path, (json.dumps(recipe, indent=2, ensure_ascii=False) + "\n").encode())


def instructions(path, text):
    if path.is_symlink():
        raise ValueError(f"Refusing to edit a symbolic link: {path}")
    before = path.read_bytes().decode() if path.exists() else ""
    section = f"{BEGIN}\n{text.strip()}\n{END}"
    if BEGIN not in before and END not in before:
        return (before + ("\n\n" if before else "") + section + "\n").encode()
    if (
        before.count(BEGIN) != 1
        or before.count(END) != 1
        or before.index(BEGIN) > before.index(END)
    ):
        raise ValueError(f"Check the Boxprep section in {path} before retrying.")
    start, stop = before.index(BEGIN), before.index(END) + len(END)
    if not text.strip():
        return (before[:start].removesuffix("\n\n") + before[stop:].removeprefix("\n")).encode()
    return (before[:start] + section + before[stop:]).encode()


def instruction_files(recipe, home):
    for agent in recipe["agents"]:
        path = home / INSTRUCTIONS[agent]
        if recipe["instructions"].strip() or (
            path.is_file() and BEGIN.encode() in path.read_bytes()
        ):
            yield path, instructions(path, recipe["instructions"])


def skill_files(recipe, home):
    for skill in recipe["skills"]:
        for agent in recipe["agents"]:
            directory = home / SKILL_DIR[agent] / skill
            for name, digest in GUIDELINES.items():
                yield directory / name, f"{SKILL_URL}/{skill}/{name}", digest


def matches(path, digest):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest


def prepare(recipe, home):
    changes = dict(instruction_files(recipe, home))
    downloads = {}
    for path, url, digest in skill_files(recipe, home):
        if matches(path, digest):
            continue
        if path.exists() or path.is_symlink():
            raise ValueError(
                f"Existing skill differs. Move {path} aside to install the pinned copy."
            )
        if url not in downloads:
            with urlopen(url, timeout=30) as response:
                data = response.read(1024 * 1024)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Unexpected download for {url}. No skill files were written.")
            downloads[url] = data
        changes[path] = downloads[url]
    return changes
