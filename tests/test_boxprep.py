import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib import files, recipes, setup


class Recipes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.saved = self.home / "last.json"
        for target, value in (("pathlib.Path.home", self.home), ("os.geteuid", 1000)):
            mock = patch(target, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)
        override = patch.object(setup, "SAVED", self.saved)
        override.start()
        self.addCleanup(override.stop)

    def test_bad_recipes_never_reach_installer(self):
        for data in (
            {},
            {"agents": "claude"},
            {"tools": ["git", "--help"]},
            {"tools": ["git"], "skills": ["web-design-guidelines"]},
            {"agents": ["claude"], "instructions": files.BEGIN},
            {"agents": ["claude"], "commands": ["ignored?"]},
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                recipes.validate(data)

    def test_presets_are_accepted_by_cli_without_writes_or_network(self):
        for name in recipes.PRESETS:
            result = subprocess.run(
                ["./boxprep", "setup", name, "--dry-run"],
                env=dict(os.environ, HOME=str(self.home)),
                capture_output=True,
                check=True,
                text=True,
            )
            self.assertIn("Preview only", result.stdout)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_instructions_preserve_local_content_and_do_not_duplicate(self):
        path = self.home / ".claude/CLAUDE.md"
        path.parent.mkdir()
        path.write_text("Personal note.\n")
        with patch.object(setup, "present", return_value=True), patch.object(setup, "sign_ins"):
            for text in ["Write tests", "Write tests", "Use Git"]:
                setup.apply(recipes.validate({"agents": ["claude"], "instructions": text}))
        self.assertEqual(path.read_text().count(files.BEGIN), 1)
        self.assertTrue(path.read_text().startswith("Personal note.\n"))
        self.assertIn("Use Git", path.read_text())
        self.assertNotIn("Write tests", path.read_text())
        self.assertFalse((self.home / ".codex").exists())
        self.assertEqual(recipes.load(self.saved)["instructions"], "Use Git")
        self.assertEqual(self.saved.stat().st_mode & 0o777, 0o600)

    def test_refuse_to_overwrite_a_damaged_block_or_an_unrelated_file(self):
        dst = self.home / "other"
        dst.write_text(files.BEGIN)
        with self.assertRaises(ValueError):
            files.instructions(dst, "new")
        link = self.home / "alias"
        link.symlink_to(dst)
        with self.assertRaises(ValueError):
            files.save(link, b"overwrite")
        self.assertEqual(dst.read_text(), files.BEGIN)

    def test_clearing_instructions_removes_only_the_boxprep_section(self):
        path = self.home / ".codex/AGENTS.md"
        path.parent.mkdir()
        original = "A personal rule.\n"
        path.write_text(original)
        files.save(path, files.instructions(path, "A temporary rule"))
        changes = files.prepare(recipes.validate({"agents": ["codex"]}), self.home)
        self.assertEqual(changes[path].decode(), original)

    def test_update_does_not_replace_the_desktop_codex_launcher(self):
        with (
            patch("shutil.which", return_value="/usr/lib/chatgpt/resources/codex"),
            patch.object(setup, "sign_ins"),
            patch.object(setup, "install_app") as install,
        ):
            setup.apply(recipes.validate({"agents": ["codex"]}), update=True)
            install.assert_not_called()

    def test_failed_install_keeps_previous_recipe_and_retries_only_missing(self):
        files.save_recipe(self.saved, recipes.load("coding"))
        recipe = recipes.validate({"agents": ["claude", "codex"], "tools": ["git"]})
        installed = {"git", "claude"}
        with (
            patch.object(setup, "present", side_effect=installed.__contains__),
            patch.object(setup, "sign_ins"),
            patch.object(setup, "install_app") as install,
        ):
            install.side_effect = OSError("no network")
            with self.assertRaises(OSError):
                setup.apply(recipe)
            self.assertEqual(recipes.load(self.saved)["name"], "Coding basics")
            install.assert_called_once_with("codex")
            install.side_effect = installed.add
            setup.apply(recipe)
            setup.apply(recipe)
            self.assertEqual(install.call_count, 2)
            self.assertEqual(recipes.load(self.saved), recipe)

    def test_failed_skill_integrity_check_leaves_no_files(self):
        with patch.object(files, "urlopen") as download:
            download.return_value.__enter__.return_value.read.return_value = b"wrong bytes"
            with self.assertRaisesRegex(ValueError, "Unexpected download"):
                setup.apply(recipes.load("web"))
        self.assertEqual(list(self.home.iterdir()), [])

    def test_doctor_checks_only_selected_items_and_detects_drift(self):
        recipe = recipes.validate({"agents": ["codex"], "instructions": "Write tests"})
        with patch.object(setup, "present", return_value=True), patch.object(setup, "sign_ins"):
            setup.apply(recipe)
            self.assertEqual(setup.doctor(recipe), 0)
            (self.home / ".codex/AGENTS.md").write_text("local")
            self.assertEqual(setup.doctor(recipe), 1)
            setup.apply(recipe)
            self.assertEqual(setup.doctor(recipe), 0)

    def test_auth_only_visits_selected_providers(self):
        with patch.object(setup, "present", return_value=True), patch("subprocess.run") as run:
            run.return_value.returncode = 1
            setup.sign_ins(recipes.load("coding"), interactive=True)
            self.assertEqual(
                [c.args[0] for c in run.call_args_list],
                [["claude", "auth", "status"], ["claude", "auth", "login"]],
            )
