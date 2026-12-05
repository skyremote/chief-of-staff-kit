#!/usr/bin/env python3
"""rules_backup.py: find, back up, retire and restore per-folder rules files.

Standard library only. No model calls. Used by the single-root skill.

  scan    <root>         list every rules file under the root, grouped by identical text
  backup  <root>         write every rules file into one JSON file, with a restore note
  verify  <backup.json>  check the JSON against itself and against the files on disk
  retire  <backup.json>  remove the backed-up files in subfolders (never the root's own,
                         which are those at the root and in its dot folders such as .claude)
  restore <backup.json>  put the backed-up files back

Nothing is removed unless the backup proves it holds an identical copy. Nothing
that changed since the backup is overwritten unless you pass --force, and then
the current file is saved first.
"""

import argparse
import base64
import fnmatch
import hashlib
import json
import os
import shutil
import stat
import sys
import time

FORMAT = "single-root-rules-backup"
BACKUP_FILE = "rules-backup.json"

# Matched against the file name only, without regard to case. Add more with --name.
DEFAULT_NAMES = [
    "AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md",
    ".cursorrules", ".windsurfrules", ".clinerules", "copilot-instructions.md", "*.mdc",
]
SKIP_DIRS = [
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__",
    "#recycle", "@eaDir", ".Trash", ".Trashes", "$RECYCLE.BIN",
    "crew-backup-*", "rules-backup-*",
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def matches(name, patterns):
    low = name.lower()
    return any(fnmatch.fnmatchcase(low, p.lower()) for p in patterns)


def full_path(root, rel):
    return os.path.join(root, *rel.split("/"))


def safe_rel(rel):
    """A backup path must stay inside the root: relative, no '..', no empty parts."""
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
        return False
    parts = rel.split("/")
    return all(p not in ("", ".", "..") for p in parts) and not os.path.isabs(rel)


def inside(root, path):
    """True when the folder that will hold `path` really is inside the root (no link leads out)."""
    real_root = os.path.realpath(root)
    parent = os.path.realpath(os.path.dirname(path))
    return parent == real_root or parent.startswith(real_root + os.sep)


def walk(root, names, include_repos=False):
    """Return (rules files, nested repositories), both as sorted paths relative to the root."""
    found, repos = [], []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        rel_dir = "" if rel_dir == "." else rel_dir.replace(os.sep, "/")
        keep = []
        for d in sorted(dirnames):
            if matches(d, SKIP_DIRS):
                continue
            sub = os.path.join(dirpath, d)
            if os.path.islink(sub):
                continue
            if not include_repos and os.path.lexists(os.path.join(sub, ".git")):
                repos.append(f"{rel_dir}/{d}" if rel_dir else d)
                continue
            keep.append(d)
        dirnames[:] = keep
        for f in sorted(filenames):
            if matches(f, names):
                found.append(f"{rel_dir}/{f}" if rel_dir else f)
    return sorted(found), sorted(repos)


def read_entry(root, rel):
    """Describe one file as it is on disk now. Returns (entry, bytes or None for a link)."""
    path = full_path(root, rel)
    st = os.lstat(path)
    entry = {"path": rel, "mode": stat.S_IMODE(st.st_mode), "mtime": st.st_mtime}
    if stat.S_ISLNK(st.st_mode):
        target = os.readlink(path)
        entry.update(kind="symlink", target=target, sha256=sha(("symlink:" + target).encode()),
                     size=0, lines=0)
        return entry, None
    with open(path, "rb") as fh:
        data = fh.read()
    lines = data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
    entry.update(kind="file", sha256=sha(data), size=len(data), lines=lines)
    return entry, data


def entry_bytes(entry):
    if entry.get("encoding") == "base64":
        return base64.b64decode(entry["content"])
    return entry["content"].encode("utf-8")


def state(root, entry):
    """match, missing, changed or blocked (a folder sits where the file was)."""
    path = full_path(root, entry["path"])
    if not os.path.lexists(path):
        return "missing"
    if os.path.isdir(path) and not os.path.islink(path):
        return "blocked"
    now, _ = read_entry(root, entry["path"])
    same = now["kind"] == entry["kind"] and now["sha256"] == entry["sha256"]
    return "match" if same else "changed"


def integrity(backup):
    """Problems inside the JSON itself: wrong format, unsafe paths, text that does not match its hash."""
    problems = []
    if backup.get("format") != FORMAT or not isinstance(backup.get("files"), list):
        return ["not a rules backup file"]
    seen = set()
    for e in backup["files"]:
        rel = e.get("path")
        if not safe_rel(rel):
            problems.append(f"unsafe path: {rel!r}")
            continue
        if rel in seen:
            problems.append(f"listed twice: {rel}")
        seen.add(rel)
        try:
            if e.get("kind") == "symlink":
                ok = sha(("symlink:" + e["target"]).encode()) == e["sha256"]
            elif e.get("kind") == "file":
                ok = sha(entry_bytes(e)) == e["sha256"]
            else:
                ok = False
        except (KeyError, ValueError, TypeError):
            ok = False
        if not ok:
            problems.append(f"copy does not match its checksum: {rel}")
    return problems


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def root_of(args, backup):
    return os.path.abspath(args.root) if getattr(args, "root", None) else backup["root"]


def norm_keep(items):
    out = []
    for k in items or []:
        k = k.replace(os.sep, "/").strip()
        while k.startswith("./"):
            k = k[2:]
        k = k.rstrip("/")
        if k:
            out.append(k)
    return out


def root_own(rel):
    """The root's own rules files: at the root itself, or in one of its dot folders
    (.claude, .cursor, .github and the like). These are never retired."""
    return "/" not in rel or rel.startswith(".")


def kept(rel, keep):
    return any(rel == k or rel.startswith(k + "/") for k in keep)


def stamp():
    return time.strftime("%Y%m%d-%H%M%S")


# ---------------------------------------------------------------- commands


def cmd_scan(args):
    root = os.path.abspath(args.root)
    names = DEFAULT_NAMES + (args.name or [])
    files, repos = walk(root, names, args.include_repos)
    entries = [read_entry(root, rel)[0] for rel in files]
    groups = {}
    for e in entries:
        groups.setdefault(e["sha256"], []).append(e)
    by_top = {}
    for e in entries:
        top = e["path"].split("/")[0] if "/" in e["path"] else "(root)"
        by_top[top] = by_top.get(top, 0) + 1
    ordered = sorted(groups.values(), key=lambda g: (-len(g), g[0]["path"]))
    result = {
        "root": root,
        "names": names,
        "files": len(entries),
        "unique_texts": len(groups),
        "lines": sum(e["lines"] for e in entries),
        "symlinks": sum(1 for e in entries if e["kind"] == "symlink"),
        "by_top_folder": dict(sorted(by_top.items(), key=lambda kv: (-kv[1], kv[0]))),
        "groups": [{"sha256": g[0]["sha256"], "kind": g[0]["kind"], "lines": g[0]["lines"],
                    "count": len(g), "paths": [e["path"] for e in g]} for g in ordered],
        "nested_repos_not_scanned": repos,
    }
    if args.json:
        json.dump(result, sys.stdout, indent=2)
        print()
        return 0
    print(f"Root: {root}")
    print(f"Rules files: {result['files']} (different texts: {result['unique_texts']}, "
          f"lines: {result['lines']}, links: {result['symlinks']})")
    for top, n in result["by_top_folder"].items():
        print(f"  {n:5d}  {top}")
    shared = [g for g in result["groups"] if g["count"] > 1]
    if shared:
        print(f"Texts used by more than one file: {len(shared)}")
        for g in shared[:20]:
            print(f"  {g['count']:5d} files, {g['lines']} lines each, for example {g['paths'][0]}")
        if len(shared) > 20:
            print(f"  ... and {len(shared) - 20} more (use --json for all)")
    if repos:
        print(f"Nested repositories left alone: {len(repos)} (their rules belong to the repository)")
        for r in repos[:20]:
            print(f"  {r}")
    return 0


RESTORE_NOTE = """# Restore the rules files

This folder holds every rules file that was under
`{root}` on {created}: {count} files in `{backup_file}`.

Run these from any folder. They need only `python3`.

See what a restore would do, without writing:

    python3 "{script}" restore "{backup}" --dry-run

Put back every file that is missing (files that still match are left alone):

    python3 "{script}" restore "{backup}"

Also replace files that changed since the backup, such as the root rules file.
Each replaced file is saved in a `replaced-<date>` folder here first:

    python3 "{script}" restore "{backup}" --force

Put back one folder or one file only:

    python3 "{script}" restore "{backup}" --only "path/inside/the/root"

If the root folder has moved, add `--root "/new/place"`.

Keep this folder until you are sure. Nothing deletes it for you.
"""


def cmd_backup(args):
    root = os.path.abspath(args.root)
    names = DEFAULT_NAMES + (args.name or [])
    files, repos = walk(root, names, args.include_repos)
    if not files:
        print("No rules files found. Nothing written.")
        return 1
    out_dir = os.path.abspath(args.out) if args.out else os.path.join(root, "rules-backup-" + stamp())
    if os.path.exists(out_dir):
        print(f"{out_dir} already exists. Nothing written.")
        return 1
    entries = []
    for rel in files:
        entry, data = read_entry(root, rel)
        if data is not None:
            try:
                entry.update(encoding="utf-8", content=data.decode("utf-8"))
            except UnicodeDecodeError:
                entry.update(encoding="base64", content=base64.b64encode(data).decode("ascii"))
        entries.append(entry)
    backup = {
        "format": FORMAT, "version": 1, "root": root,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "names": names, "nested_repos_not_scanned": repos, "files": entries,
    }
    os.makedirs(out_dir)
    path = os.path.join(out_dir, BACKUP_FILE)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(backup, fh, indent=1, ensure_ascii=False)
    # The backup holds private rule text: keep it out of any repository.
    with open(os.path.join(out_dir, ".gitignore"), "w", encoding="utf-8") as fh:
        fh.write("*\n")
    script = os.path.join(out_dir, "rules_backup.py")
    shutil.copyfile(os.path.abspath(__file__), script)
    with open(os.path.join(out_dir, "RESTORE.md"), "w", encoding="utf-8") as fh:
        fh.write(RESTORE_NOTE.format(root=root, created=backup["created"], count=len(entries),
                                     backup_file=BACKUP_FILE, script=script, backup=path))
    # Read it back from disk: the copy that counts is the one that was written.
    written = load(path)
    problems = integrity(written)
    wrong = [e["path"] for e in written["files"] if state(root, e) != "match"]
    if problems or wrong:
        for p in problems + [f"does not match the file on disk: {w}" for w in wrong]:
            print("PROBLEM " + p)
        print(f"The backup at {out_dir} is not safe to rely on. Do not retire anything.")
        return 1
    print(f"Backed up {len(entries)} rules files to {path}")
    print("Checked: every copy matches the file on disk.")
    print(f"Restore note: {os.path.join(out_dir, 'RESTORE.md')}")
    return 0


def cmd_verify(args):
    backup = load(args.backup)
    problems = integrity(backup)
    for p in problems:
        print("PROBLEM " + p)
    if problems:
        print("The backup file is damaged or was edited. Do not retire anything.")
        return 1
    root = root_of(args, backup)
    counts = {"match": 0, "missing": 0, "changed": 0, "blocked": 0}
    for e in backup["files"]:
        s = state(root, e)
        counts[s] += 1
        if s in ("changed", "blocked"):
            print(f"{s.upper()} {e['path']}")
    print(f"{len(backup['files'])} files in the backup: {counts['match']} identical on disk, "
          f"{counts['missing']} not on disk, {counts['changed']} changed since the backup, "
          f"{counts['blocked']} blocked by a folder")
    return 1 if counts["changed"] or counts["blocked"] else 0


def cmd_retire(args):
    backup = load(args.backup)
    problems = integrity(backup)
    if problems:
        for p in problems:
            print("PROBLEM " + p)
        print("The backup file is damaged or was edited. Nothing removed.")
        return 1
    root = root_of(args, backup)
    keep = norm_keep(args.keep)
    todo, kept_list = [], []
    for e in backup["files"]:
        if root_own(e["path"]):
            kept_list.append(e["path"])  # the root's own files are never retired
        elif kept(e["path"], keep):
            kept_list.append(e["path"])
        else:
            todo.append(e)
    states = {e["path"]: state(root, e) for e in todo}
    stale = sorted(p for p, s in states.items() if s in ("changed", "blocked"))
    if stale:
        for p in stale:
            print(f"CHANGED since the backup: {p}")
        print("The backup does not hold these files as they are now. Nothing removed. "
              "Take a new backup, then retire from that one.")
        return 1
    removed = []
    for e in todo:
        if states[e["path"]] != "match":
            continue
        path = full_path(root, e["path"])
        if not inside(root, path):
            print(f"SKIPPED, outside the root: {e['path']}")
            continue
        if not args.dry_run:
            os.remove(path)
        removed.append(e["path"])
    word = "Would remove" if args.dry_run else "Removed"
    print(f"{word} {len(removed)} rules files. Left in place: {len(kept_list)} "
          f"(the root's own files and the folders you kept).")
    if args.dry_run:
        for p in removed:
            print("  " + p)
        return 0
    log = os.path.join(os.path.dirname(os.path.abspath(args.backup)), f"retired-{stamp()}.json")
    with open(log, "w", encoding="utf-8") as fh:
        json.dump({"root": root, "removed": removed, "kept": kept_list}, fh, indent=1)
    print(f"List of what was removed: {log}")
    return 0


def save_current(root, rel, into):
    """Keep a copy of the file that is about to be replaced."""
    src = full_path(root, rel)
    dst = full_path(into, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.islink(src):
        with open(dst + ".symlink", "w", encoding="utf-8") as fh:
            fh.write(os.readlink(src) + "\n")
    else:
        shutil.copyfile(src, dst)


def cmd_restore(args):
    backup = load(args.backup)
    problems = integrity(backup)
    if problems:
        for p in problems:
            print("PROBLEM " + p)
        print("The backup file is damaged or was edited. Nothing restored.")
        return 1
    root = root_of(args, backup)
    only = norm_keep(args.only)
    replaced_dir = os.path.join(os.path.dirname(os.path.abspath(args.backup)), "replaced-" + stamp())
    written, same, conflicts, replaced = [], 0, [], []
    for e in backup["files"]:
        rel = e["path"]
        if only and not kept(rel, only):
            continue
        s = state(root, e)
        if s == "match":
            same += 1
            continue
        path = full_path(root, rel)
        if s == "blocked":
            conflicts.append(rel + " (a folder is in the way)")
            continue
        if s == "changed" and not args.force:
            conflicts.append(rel)
            continue
        if not inside(root, path):
            conflicts.append(rel + " (a link leads outside the root)")
            continue
        if args.dry_run:
            (replaced if s == "changed" else written).append(rel)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if s == "changed":
            save_current(root, rel, replaced_dir)
            os.remove(path)
            replaced.append(rel)
        else:
            written.append(rel)
        if e["kind"] == "symlink":
            os.symlink(e["target"], path)
        else:
            with open(path, "wb") as fh:
                fh.write(entry_bytes(e))
            os.chmod(path, e["mode"])
            os.utime(path, (e["mtime"], e["mtime"]))
    if args.dry_run:
        print(f"Would restore {len(written)} missing files and replace {len(replaced)} changed "
              f"files. {same} already match.")
    else:
        print(f"Restored {len(written)} missing files and replaced {len(replaced)} changed "
              f"files. {same} already matched.")
    if replaced and not args.dry_run:
        print(f"The files that were replaced are saved in {replaced_dir}")
    if conflicts:
        print(f"Changed since the backup and left alone: {len(conflicts)}")
        for c in conflicts:
            print("  " + c)
        print("Run again with --force to replace them. Each one is saved first.")
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def finder(p):
        p.add_argument("root")
        p.add_argument("--name", action="append", metavar="PATTERN",
                       help="another rules file name to look for, such as INDEX.md (repeatable)")
        p.add_argument("--include-repos", action="store_true",
                       help="also look inside nested git repositories (left alone by default)")

    p = sub.add_parser("scan", help="list rules files, grouped by identical text")
    finder(p)
    p.add_argument("--json", action="store_true", help="print every group and path as JSON")
    p.set_defaults(fn=cmd_scan)

    p = sub.add_parser("backup", help="write every rules file into one JSON file")
    finder(p)
    p.add_argument("--out", metavar="DIR", help="backup folder (default: <root>/rules-backup-<date>)")
    p.set_defaults(fn=cmd_backup)

    p = sub.add_parser("verify", help="check the backup against itself and the disk")
    p.add_argument("backup")
    p.add_argument("--root", help="the root folder, if it has moved")
    p.set_defaults(fn=cmd_verify)

    p = sub.add_parser("retire", help="remove backed-up rules files below the root level")
    p.add_argument("backup")
    p.add_argument("--keep", action="append", metavar="PATH",
                   help="a folder or file that keeps its own rules (repeatable)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--root", help="the root folder, if it has moved")
    p.set_defaults(fn=cmd_retire)

    p = sub.add_parser("restore", help="put backed-up rules files back")
    p.add_argument("backup")
    p.add_argument("--only", action="append", metavar="PATH",
                   help="restore only this folder or file (repeatable)")
    p.add_argument("--force", action="store_true",
                   help="also replace files that changed since the backup (each is saved first)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--root", help="the root folder, if it has moved")
    p.set_defaults(fn=cmd_restore)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
