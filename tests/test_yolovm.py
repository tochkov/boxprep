"""Exercise the CLI against an isolated, recording Incus executable."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class VirtualMachines(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.log = folder / "calls"
        client = folder / "incus"
        client.write_text("""#!/usr/bin/env python3
import json, os, sys
with open(os.environ["CALLS"], "a") as out:
    print(json.dumps(sys.argv[1:]), file=out)
if sys.argv[1] == "list":
    print(json.dumps([
        dict(name="studio", type="virtual-machine", status=os.environ["STATE"],
             profiles=["yolovm-dev"], config={"user.boxprep.mode": "recipe"}),
        dict(name="other", type="virtual-machine", profiles=["default"]),
        dict(name="container", type="container", profiles=["yolovm-dev"]),
    ]))
elif sys.argv[1] == "exec":
    sys.exit(12)
""")
        client.chmod(0o755)
        self.env = dict(
            os.environ, PATH=f"{folder}:/usr/bin:/bin", CALLS=str(self.log), STATE="Stopped"
        )

    def command(self, *args):
        self.log.write_text("")
        result = subprocess.run(
            ["./yolovm", *args],
            env=self.env,
            stdin=subprocess.DEVNULL,
            text=True,
            capture_output=True,
            check=False,
        )
        self.calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        return result

    def test_unrelated_instances_cannot_be_deleted(self):
        for target in ["other", "container", "remote:studio", "--all", "missing"]:
            result = self.command("delete", target, "--yes")
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(all(call[0] == "list" for call in self.calls))

    def test_invalid_recipe_does_not_launch_a_machine(self):
        self.assertNotEqual(self.command("create", "work", "--recipe", "oops").returncode, 0)
        self.assertEqual(self.calls, [])

    def test_restore_needs_confirmation_and_stopped_vm(self):
        self.assertNotEqual(self.command("restore", "studio", "clean").returncode, 0)
        self.assertEqual(len(self.calls), 1)
        self.env["STATE"] = "Running"
        self.assertNotEqual(self.command("restore", "studio", "clean", "--yes").returncode, 0)
        self.assertEqual(len(self.calls), 1)
        self.env["STATE"] = "Stopped"
        self.assertEqual(self.command("restore", "studio", "clean", "--yes").returncode, 0)
        self.assertEqual(self.calls[-1], ["snapshot", "restore", "studio", "clean"])

    def test_preserve_shell_exit_code_and_argument_boundaries(self):
        result = self.command("sh", "studio", "--", "echo", "two words")
        self.assertEqual(result.returncode, 12)
        self.assertEqual(self.calls[-1][-1], "echo 'two words'")
        self.assertNotIn("Traceback", result.stderr)
