"""Checks for skills/single-root/scripts/rules_backup.py. No model calls. Run: python3 -m unittest discover tests"""

import contextlib
import importlib.util
import io
import json
import os
import stat
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "single-root", "scripts",
                      "rules_backup.py")
spec = importlib.util.spec_from_file_location("rules_backup", SCRIPT)
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = rb.main(list(argv))
    return code, out.getvalue()


def write(root, rel, text, mode=None):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(text if isinstance(text, bytes) else text.encode("utf-8"))
    if mode is not None:
        os.chmod(path, mode)
    return path


def snapshot(root, skip_prefix="rules-backup-"):
    """Every file under root (not the backup folder): bytes or link target, and mode."""
    snap = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(skip_prefix)]
        for f in filenames:
            path = os.path.join(dirpath, f)
            rel = os.path.relpath(path, root)
            if os.path.islink(path):
                snap[rel] = ("link", os.readlink(path))
            else:
                with open(path, "rb") as fh:
                    snap[rel] = (fh.read(), stat.S_IMODE(os.lstat(path).st_mode))
    return snap


class Tree(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        write(self.root, "AGENTS.md", "# root rules\n")
        write(self.root, "CLAUDE.md", "@AGENTS.md\n")
        write(self.root, "clients/AGENTS.md", "# clients\nfile invoices by month\n")
        write(self.root, "clients/acme/AGENTS.md", "same text\n")
        write(self.root, "clients/globex/AGENTS.md", "same text\n")
        write(self.root, "clients/globex/notes.md", "not a rules file\n")
        write(self.root, "social/AGENTS.md", "own tools here\r\nkeep me\r\n", mode=0o600)
        write(self.root, "social/.cursor/rules/style.mdc", "cursor rule\n")
        write(self.root, "legacy/claude.md", b"caf\xe9 not utf-8\n")
        os.symlink("AGENTS.md", os.path.join(self.root, "clients", "CLAUDE.md"))
        # things the scan must leave alone
        write(self.root, "code/app/.git/HEAD", "ref: refs/heads/main\n")
        write(self.root, "code/app/AGENTS.md", "repo rules\n")
        write(self.root, "node_modules/pkg/AGENTS.md", "vendored\n")
        write(self.root, "crew-backup-20260101-000000/AGENTS.md", "old backup\n")

    def tearDown(self):
        self.tmp.cleanup()

    def backup(self, *extra):
        out = os.path.join(self.root, "rules-backup-test")
        code, text = run("backup", self.root, "--out", out, *extra)
        self.assertEqual(code, 0, text)
        return os.path.join(out, "rules-backup.json")

    def paths(self, backup_file):
        with open(backup_file, encoding="utf-8") as fh:
            return [e["path"] for e in json.load(fh)["files"]]


class ScanTest(Tree):
    def test_finds_rules_files_and_groups_identical_text(self):
        code, text = run("scan", self.root, "--json")
        self.assertEqual(code, 0)
        result = json.loads(text)
        self.assertEqual(result["files"], 9)
        self.assertEqual(result["symlinks"], 1)
        top = result["groups"][0]
        self.assertEqual(top["count"], 2)
        self.assertEqual(top["paths"], ["clients/acme/AGENTS.md", "clients/globex/AGENTS.md"])
        self.assertEqual(result["unique_texts"], 8)
        self.assertEqual(result["by_top_folder"]["clients"], 4)

    def test_leaves_repos_vendored_folders_and_old_backups_alone(self):
        result = json.loads(run("scan", self.root, "--json")[1])
        found = [p for g in result["groups"] for p in g["paths"]]
        self.assertNotIn("code/app/AGENTS.md", found)
        self.assertEqual(result["nested_repos_not_scanned"], ["code/app"])
        self.assertFalse([p for p in found if p.startswith(("node_modules", "crew-backup"))])
        with_repos = json.loads(run("scan", self.root, "--json", "--include-repos")[1])
        self.assertEqual(with_repos["files"], 10)

    def test_file_names_match_without_case_and_extra_names_can_be_added(self):
        result = json.loads(run("scan", self.root, "--json")[1])
        self.assertIn("legacy/claude.md", [p for g in result["groups"] for p in g["paths"]])
        write(self.root, "clients/acme/INDEX.md", "index\n")
        result = json.loads(run("scan", self.root, "--json", "--name", "index.md")[1])
        self.assertIn("clients/acme/INDEX.md", [p for g in result["groups"] for p in g["paths"]])

    def test_plain_output_runs(self):
        code, text = run("scan", self.root)
        self.assertEqual(code, 0)
        self.assertIn("Rules files: 9", text)
        self.assertIn("Nested repositories left alone: 1", text)


class BackupTest(Tree):
    def test_backup_holds_every_file_and_a_restore_note(self):
        backup_file = self.backup()
        folder = os.path.dirname(backup_file)
        self.assertEqual(len(self.paths(backup_file)), 9)
        with open(os.path.join(folder, ".gitignore")) as fh:
            self.assertEqual(fh.read(), "*\n")
        with open(os.path.join(folder, "RESTORE.md")) as fh:
            self.assertIn("restore", fh.read())
        self.assertTrue(os.path.isfile(os.path.join(folder, "rules_backup.py")))
        self.assertEqual(run("verify", backup_file)[0], 0)

    def test_a_second_backup_does_not_swallow_the_first(self):
        self.backup()
        code, text = run("scan", self.root, "--json")
        self.assertEqual(json.loads(text)["files"], 9)

    def test_backup_refuses_an_existing_folder_and_an_empty_tree(self):
        self.backup()
        self.assertEqual(run("backup", self.root, "--out",
                             os.path.join(self.root, "rules-backup-test"))[0], 1)
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(run("backup", empty)[0], 1)
            self.assertEqual(os.listdir(empty), [])

    def test_verify_catches_an_edited_backup(self):
        backup_file = self.backup()
        with open(backup_file, encoding="utf-8") as fh:
            data = json.load(fh)
        data["files"][0]["content"] = "tampered\n"
        with open(backup_file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, text = run("verify", backup_file)
        self.assertEqual(code, 1)
        self.assertIn("checksum", text)
        self.assertEqual(run("retire", backup_file)[0], 1)
        self.assertTrue(os.path.exists(os.path.join(self.root, "clients", "AGENTS.md")))


class RetireRestoreTest(Tree):
    def test_retire_then_restore_gives_back_the_same_tree(self):
        before = snapshot(self.root)
        backup_file = self.backup()
        code, text = run("retire", backup_file, "--keep", "social")
        self.assertEqual(code, 0, text)
        after = snapshot(self.root)
        # the root's own files and the kept folder stay
        for rel in ("AGENTS.md", "CLAUDE.md", "social/AGENTS.md", "social/.cursor/rules/style.mdc"):
            self.assertIn(rel, after)
        # everything else below the root is gone, other files untouched
        for rel in ("clients/AGENTS.md", "clients/CLAUDE.md", "clients/acme/AGENTS.md",
                    "clients/globex/AGENTS.md", "legacy/claude.md"):
            self.assertNotIn(rel, after)
        self.assertIn("clients/globex/notes.md", after)
        self.assertIn("code/app/AGENTS.md", after)
        code, text = run("restore", backup_file)
        self.assertEqual(code, 0, text)
        self.assertEqual(snapshot(self.root), before)

    def test_the_roots_own_dot_folders_are_never_retired(self):
        write(self.root, ".claude/CLAUDE.md", "project memory\n")
        write(self.root, ".cursor/rules/root.mdc", "root cursor rule\n")
        write(self.root, ".github/copilot-instructions.md", "copilot\n")
        backup_file = self.backup()
        code, text = run("retire", backup_file)
        self.assertEqual(code, 0, text)
        after = snapshot(self.root)
        for rel in (".claude/CLAUDE.md", ".cursor/rules/root.mdc", ".github/copilot-instructions.md",
                    "AGENTS.md", "CLAUDE.md"):
            self.assertIn(rel, after)
        # a dot folder below the root level is not the root's own
        self.assertNotIn("social/.cursor/rules/style.mdc", after)
        self.assertNotIn("clients/AGENTS.md", after)

    def test_dry_run_removes_nothing(self):
        before = snapshot(self.root)
        backup_file = self.backup()
        code, text = run("retire", backup_file, "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("Would remove 7", text)
        self.assertEqual(snapshot(self.root), before)

    def test_retire_refuses_when_a_file_changed_after_the_backup(self):
        backup_file = self.backup()
        write(self.root, "clients/acme/AGENTS.md", "edited after the backup\n")
        before = snapshot(self.root)
        code, text = run("retire", backup_file)
        self.assertEqual(code, 1)
        self.assertIn("clients/acme/AGENTS.md", text)
        self.assertEqual(snapshot(self.root), before)

    def test_keep_takes_a_single_file_too(self):
        backup_file = self.backup()
        run("retire", backup_file, "--keep", "./clients/acme/AGENTS.md", "--keep", "social/")
        after = snapshot(self.root)
        self.assertIn("clients/acme/AGENTS.md", after)
        self.assertNotIn("clients/globex/AGENTS.md", after)

    def test_restore_leaves_a_changed_file_alone_unless_forced(self):
        backup_file = self.backup()
        run("retire", backup_file)
        write(self.root, "AGENTS.md", "# the new single root file\n")
        code, text = run("restore", backup_file)
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.md", text)
        with open(os.path.join(self.root, "AGENTS.md")) as fh:
            self.assertEqual(fh.read(), "# the new single root file\n")
        self.assertTrue(os.path.exists(os.path.join(self.root, "clients", "AGENTS.md")))
        code, text = run("restore", backup_file, "--force")
        self.assertEqual(code, 0, text)
        with open(os.path.join(self.root, "AGENTS.md")) as fh:
            self.assertEqual(fh.read(), "# root rules\n")
        folder = os.path.dirname(backup_file)
        saved = [d for d in os.listdir(folder) if d.startswith("replaced-")]
        self.assertEqual(len(saved), 1)
        with open(os.path.join(folder, saved[0], "AGENTS.md")) as fh:
            self.assertEqual(fh.read(), "# the new single root file\n")

    def test_restore_only_one_folder(self):
        backup_file = self.backup()
        run("retire", backup_file)
        code, _ = run("restore", backup_file, "--only", "legacy")
        self.assertEqual(code, 0)
        after = snapshot(self.root)
        self.assertIn("legacy/claude.md", after)
        self.assertNotIn("clients/AGENTS.md", after)

    def test_restore_into_a_moved_root(self):
        backup_file = self.backup()
        with tempfile.TemporaryDirectory() as other:
            code, text = run("restore", backup_file, "--root", other)
            self.assertEqual(code, 0, text)
            with open(os.path.join(other, "social", "AGENTS.md"), "rb") as fh:
                self.assertEqual(fh.read(), b"own tools here\r\nkeep me\r\n")
            self.assertEqual(stat.S_IMODE(os.lstat(os.path.join(other, "social", "AGENTS.md")).st_mode), 0o600)
            self.assertEqual(os.readlink(os.path.join(other, "clients", "CLAUDE.md")), "AGENTS.md")

    def test_restore_rejects_paths_that_leave_the_root(self):
        backup_file = self.backup()
        with open(backup_file, encoding="utf-8") as fh:
            data = json.load(fh)
        data["files"][0]["path"] = "../escaped.md"
        with open(backup_file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, text = run("restore", backup_file)
        self.assertEqual(code, 1)
        self.assertIn("unsafe path", text)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(self.root), "escaped.md")))

    def test_restore_does_not_write_through_a_link_that_leaves_the_root(self):
        backup_file = self.backup()
        run("retire", backup_file)
        with tempfile.TemporaryDirectory() as outside:
            os.rmdir(os.path.join(self.root, "legacy"))
            os.symlink(outside, os.path.join(self.root, "legacy"))
            code, text = run("restore", backup_file)
            self.assertEqual(code, 1)
            self.assertIn("outside the root", text)
            self.assertEqual(os.listdir(outside), [])


if __name__ == "__main__":
    unittest.main()
