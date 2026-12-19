"""Recipe data is shared by the wizard, standalone installer and VM manager."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "recipes/catalog.json").read_text())
PRESETS = CATALOG["presets"]
SAVED = Path.home() / ".config/boxprep/recipe.json"
GROUPS = ("agents", "tools", "skills")
MAX_BYTES = 128 * 1024
BEGIN = "<!-- boxprep:start -->"
END = "<!-- boxprep:end -->"


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON recipe object.")
    unknown = set(data) - {"name", "instructions", *GROUPS}
    if unknown:
        raise ValueError(f"Unknown recipe fields: {', '.join(sorted(unknown))}")
    recipe = {"name": data.get("name", "Custom")}
    for key in GROUPS:
        values = data.get(key, [])
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ValueError(f"{key} must be a list of names.")
        for item in values:
            if item not in CATALOG[key]:
                raise ValueError(
                    f"Unknown entry in {key}: {item!r}. Choose from {', '.join(CATALOG[key])}."
                )
        recipe[key] = list(dict.fromkeys(values))

    recipe["instructions"] = data.get("instructions", "")
    for key, limit in (("name", 80), ("instructions", 16000)):
        value = recipe[key]
        if not isinstance(value, str) or len(value) > limit or "\0" in value:
            raise ValueError(f"Expected {key} as text up to {limit} characters.")
        value.encode("utf-8")
    if not recipe["name"].strip() or not recipe["name"].isprintable():
        raise ValueError("Use a short, single-line recipe name.")
    if any(marker in recipe["instructions"] for marker in (BEGIN, END)):
        raise ValueError("Remove the Boxprep markers from your instructions.")
    if not recipe["agents"]:
        if recipe["instructions"].strip() or recipe["skills"]:
            raise ValueError("Select an agent to use instructions or skills.")
        if not recipe["tools"]:
            raise ValueError("Select at least one agent or tool.")
    return recipe


def load(source):
    if source in PRESETS:
        return validate(PRESETS[source])
    path = Path(source).expanduser()
    if not path.is_file():
        raise ValueError(
            f"Recipe {source!r} not found. Choose {', '.join(PRESETS)} or a JSON file."
        )
    with path.open("rb") as f:
        content = f.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ValueError("Recipe is too large.")
    return validate(json.loads(content.decode("utf-8")))


def describe(recipe):
    lines = [recipe["name"]]
    for key in GROUPS:
        if recipe[key]:
            lines.append(f"  {key.title()}: " + ", ".join(CATALOG[key][v][0] for v in recipe[key]))
    if recipe["instructions"].strip():
        lines.append("  Shared instructions for " + ", ".join(recipe["agents"]))
    return "\n".join(lines)
