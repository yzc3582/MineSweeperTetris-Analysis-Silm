#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MineSweeperTetris 上游同步脚本（commit 为单位）。

设计要点：
- 只依赖 Python 3 标准库与系统全局 git/ssh（不读取或设置任何临时 SSH key，
  也不设置 GIT_SSH_COMMAND；默认远端为 SSH 地址，拒绝 HTTPS）。
- 只依据上游 commit 的 diff/tree 内容应用变更，不扫描本地工作区推断差异。
- 读取目标仓库根目录 `.gitignore` 的两段规则：
  * `# 全清理（文件夹内已无残留）`：跳过并记录丢弃路径；
  * `# 半清理`：默认映射到 `.trash/<原路径>`，不覆盖已有作者文件；可用
    `--no-half-clean-map` 关闭映射（此时丢弃），或用
    `--allow-trash-overwrite` 显式允许覆盖/删除 `.trash` 中已存在文件。
- 按上游第一父链（`--first-parent`）逐 commit 应用，保留提交说明，并在提交
  信息中附加 `Upstream-Commit` / `Upstream-Repo` 对应关系；状态记录在
  `AI/sync_state.json`，重复运行幂等。
- 支持 `--dry-run`、`--push`；任何冲突都会在提交前安全回滚并中止，绝不强推。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_UPSTREAM = "git@github.com:axpokl/MineSweeperTetris.git"
DEFAULT_UPSTREAM_BRANCH = "main"
DEFAULT_TARGET_BRANCH = "main"
DEFAULT_STATE_FILE = "AI/sync_state.json"
FULL_CLEAN_HEADER = "# 全清理（文件夹内已无残留）"
HALF_CLEAN_HEADER = "# 半清理"
TRASH_DIR = ".trash"
TRASH_README = ".trash/README.md"

# 与当前内层仓库 .gitignore 保持一致的兜底清理规则（避免 .gitignore 被误改后
# 把已清理的外部 Valve/Steamworks 文件或中间产物重新带回来）。
BUILTIN_FULL_CLEAN = (
    "/storeimage/", "/sdk/", "/steam/", "/steam_api.dll", "/steam_api.lib",
    "/steam_api64.dll", "/steam_api64.lib", "/minizip/release32/steam_api.dll",
    "/Pngyu/", "/minizip/include/", "/minizip/lib/", "/.vs/", "/Temp/",
    "/icon_.rc", "/icon32.res", "/icon64.res", "/block.res", "/icon.aps",
    "/icon_vs.aps", "/test/",
    "/mingw32","/mingw64",
)
BUILTIN_HALF_CLEAN = ("/video/", "/bugtest*/")


class SyncError(RuntimeError):
    """可预期的同步中止/冲突。"""


def git(repo: Path, args: list[str], *, check: bool = True,
        input_bytes: Optional[bytes] = None) -> subprocess.CompletedProcess:
    """调用系统全局 git（不注入任何 SSH 参数/密钥）。"""
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if check and proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", "replace").strip()
        stdout = proc.stdout.decode("utf-8", "replace").strip()
        detail = stderr or stdout or f"exit code {proc.returncode}"
        raise SyncError(f"git {' '.join(args)} 失败：{detail}")
    return proc


def decode_path(raw: bytes) -> str:
    return raw.decode("utf-8", "surrogateescape")


def validate_remote_url(url: str, label: str) -> None:
    """拒绝 HTTPS/其它明文协议；允许 SSH 地址及本地路径（用于测试）。"""
    if not url:
        raise SyncError(f"{label} 为空")
    if re.match(r"^https?://", url, re.IGNORECASE):
        raise SyncError(f"{label} 禁止使用 HTTP(S) 地址，必须使用 SSH：{url}")
    if "://" in url and not url.lower().startswith("ssh://"):
        raise SyncError(f"{label} 必须使用 SSH 地址（ssh:// 或 git@host:path）：{url}")


def validate_repo_path(path: str) -> str:
    """确保 git 中的仓库相对路径不会逃出仓库目录。"""
    if not path or path.startswith("/") or path.startswith("\\"):
        raise SyncError(f"非法路径：{path!r}")
    if "\\" in path or "\x00" in path:
        raise SyncError(f"非法路径：{path!r}")
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise SyncError(f"非法路径：{path!r}")
    return path
def _translate_glob(pattern: str) -> str:
    """把 .gitignore 风格通配符转成正则片段（* 不跨目录，** 跨目录）。"""
    out: list[str] = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "*":
            if i + 1 < len(pattern) and pattern[i + 1] == "*":
                if i + 2 < len(pattern) and pattern[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                    continue
                out.append(".*")
                i += 2
                continue
            out.append("[^/]*")
            i += 1
            continue
        if ch == "?":
            out.append("[^/]")
            i += 1
            continue
        if ch == "[":
            j = pattern.find("]", i + 1)
            if j != -1:
                cls = pattern[i + 1:j]
                if cls.startswith("!"):
                    cls = "^" + cls[1:]
                out.append("[" + cls + "]")
                i = j + 1
                continue
        out.append(re.escape(ch))
        i += 1
    return "".join(out)


def match_gitignore(pattern: str, path: str) -> bool:
    """匹配仓库根目录 .gitignore 中常用的路径/目录通配模式。"""
    raw = pattern.strip()
    if not raw or raw.startswith("#") or raw.startswith("!"):
        return False
    dir_only = raw.endswith("/")
    pat = raw.rstrip("/")
    if not pat:
        return False
    anchored = pat.startswith("/") or "/" in pat
    pat = pat.lstrip("/")
    try:
        rx = re.compile("^" + _translate_glob(pat) + "$")
    except re.error:
        return False
    if dir_only:
        # git 跟踪的是文件；目录规则匹配 path 的任意祖先目录。
        parts = path.split("/")[:-1]
        for n in range(1, len(parts) + 1):
            prefix = "/".join(parts[:n])
            candidate = prefix if anchored else parts[n - 1]
            if rx.match(candidate):
                return True
        return False
    if anchored:
        return bool(rx.match(path))
    return bool(rx.match(path.split("/")[-1]))


class IgnoreRules:
    """解析目标仓库 .gitignore 的两段规则及普通忽略规则。"""

    def __init__(self, repo: Path) -> None:
        self.from_file_full: list[str] = []
        self.from_file_half: list[str] = []
        self.full: list[str] = list(BUILTIN_FULL_CLEAN)
        self.half: list[str] = list(BUILTIN_HALF_CLEAN)
        self.other: list[str] = []
        gitignore = repo / ".gitignore"
        if not gitignore.exists():
            return
        section = "other"
        for raw_line in gitignore.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if line == FULL_CLEAN_HEADER:
                section = "full"
                continue
            if line == HALF_CLEAN_HEADER:
                section = "half"
                continue
            if not line or line.startswith("#"):
                continue
            if section == "full":
                self.from_file_full.append(line)
                self.full.append(line)
            elif section == "half":
                self.from_file_half.append(line)
                self.half.append(line)
            else:
                self.other.append(line)

    def classify(self, path: str, *, map_half: bool) -> str:
        """返回 full / half / half-disabled / ignored / normal。"""
        if any(match_gitignore(p, path) for p in self.full):
            return "full"
        if any(match_gitignore(p, path) for p in self.half):
            return "half" if map_half else "half-disabled"
        if any(match_gitignore(p, path) for p in self.other):
            return "ignored"
        return "normal"


@dataclass
class Change:
    status: str
    old_mode: str
    new_mode: str
    old_blob: str
    new_blob: str
    old_path: Optional[str]
    new_path: Optional[str]


def get_changes(repo: Path, sha: str) -> list[Change]:
    """读取单个上游 commit 相对第一父提交（或空树）的变更。"""
    parents_line = git(repo, ["rev-list", "--parents", "-n", "1", sha]).stdout.decode().split()
    parents = parents_line[1:]
    if not parents:
        proc = git(repo, ["diff-tree", "--root", "--no-commit-id", "--raw",
                          "-r", "-M", "-z", sha])
    else:
        proc = git(repo, ["diff-tree", "--no-commit-id", "--raw", "-r", "-M",
                          "-z", parents[0], sha])
    return parse_raw_diff(proc.stdout)


def parse_raw_diff(data: bytes) -> list[Change]:
    tokens = data.split(b"\0")
    changes: list[Change] = []
    i = 0
    while i < len(tokens):
        meta_raw = tokens[i]
        i += 1
        if not meta_raw:
            continue
        meta = meta_raw.decode("utf-8", "replace")
        if not meta.startswith(":"):
            raise SyncError(f"无法解析 git diff-tree 输出：{meta!r}")
        fields = meta[1:].split()
        if len(fields) < 5:
            raise SyncError(f"无法解析 git diff-tree 条目：{meta!r}")
        old_mode, new_mode, old_blob, new_blob, status = fields[:5]
        if status[:1] in ("R", "C"):
            if i + 1 >= len(tokens):
                raise SyncError("git diff-tree 重命名条目缺少路径")
            old_path = decode_path(tokens[i])
            new_path = decode_path(tokens[i + 1])
            i += 2
        else:
            if i >= len(tokens):
                raise SyncError("git diff-tree 条目缺少路径")
            path = decode_path(tokens[i])
            i += 1
            old_path = None if status == "A" else path
            new_path = None if status == "D" else path
        changes.append(Change(
            status=status, old_mode=old_mode, new_mode=new_mode,
            old_blob=old_blob, new_blob=new_blob,
            old_path=old_path, new_path=new_path,
        ))
    return changes
def _is_zero_sha(sha: str) -> bool:
    return not sha or set(sha) == {"0"}


def _blob_bytes(repo: Path, sha: str) -> Optional[bytes]:
    if _is_zero_sha(sha):
        return None
    proc = git(repo, ["cat-file", "blob", sha])
    return proc.stdout


def _target_path(repo: Path, rel_path: str) -> Path:
    validate_repo_path(rel_path)
    target = repo.joinpath(*rel_path.split("/"))
    root = repo.resolve()
    resolved = target.resolve()
    if not resolved.is_relative_to(root):
        raise SyncError(f"目标路径逃出仓库：{rel_path!r}")
    return target


def _cleanup_empty_parents(repo: Path, file_path: Path, stop_at: Path) -> None:
    parent = file_path.parent
    stop = stop_at.resolve()
    root = repo.resolve()
    while True:
        try:
            resolved = parent.resolve()
        except OSError:
            break
        if resolved == stop or resolved == root or not parent.is_dir():
            break
        try:
            parent.rmdir()
        except OSError:
            break
        parent = parent.parent


def _record_dropped(dropped: list[dict], path: str, reason: str) -> None:
    dropped.append({"path": path, "reason": reason})


def _apply_delete(repo: Path, path: str, old_blob: str, rules: IgnoreRules, *,
                  map_half: bool, allow_trash_overwrite: bool,
                  staged: set[str], dropped: list[dict],
                  trash_entries: list[dict]) -> None:
    rel = validate_repo_path(path)
    cls = rules.classify(rel, map_half=map_half)
    if cls in ("full", "ignored", "half-disabled"):
        _record_dropped(dropped, rel, cls)
        return
    target_rel = f"{TRASH_DIR}/{rel}" if cls == "half" else rel
    target = _target_path(repo, target_rel)
    if not target.exists():
        if cls == "half":
            return
        raise SyncError(f"删除冲突：目标不存在 {rel}（上游旧 blob {old_blob[:10]}）")
    if target.is_dir():
        raise SyncError(f"删除冲突：目标为目录而非文件 {target_rel}")
    current = target.read_bytes()
    if cls == "half":
        if not allow_trash_overwrite:
            raise SyncError(
                f"半清理目标已存在，拒绝静默删除 {target_rel}；"
                f"确认后请加 --allow-trash-overwrite"
            )
    else:
        expected = _blob_bytes(repo, old_blob)
        if expected is None or current != expected:
            raise SyncError(
                f"删除冲突：{rel} 的当前内容与上游旧版本不一致，无法安全删除"
            )
    target.unlink()
    stop = repo / TRASH_DIR if cls == "half" else repo
    _cleanup_empty_parents(repo, target, stop)
    staged.add(target_rel)
    if cls == "half":
        trash_entries.append({"orig": rel, "trash": target_rel,
                              "action": "删除（上游删除半清理文件）"})
def _apply_write(repo: Path, path: str, new_blob: str, old_blob: Optional[str],
                 mode: str, rules: IgnoreRules, *, map_half: bool,
                 allow_trash_overwrite: bool, staged: set[str],
                 dropped: list[dict], trash_entries: list[dict]) -> None:
    rel = validate_repo_path(path)
    cls = rules.classify(rel, map_half=map_half)
    if cls in ("full", "ignored", "half-disabled"):
        _record_dropped(dropped, rel, cls)
        return
    target_rel = f"{TRASH_DIR}/{rel}" if cls == "half" else rel
    target = _target_path(repo, target_rel)
    data = _blob_bytes(repo, new_blob)
    if data is None:
        raise SyncError(f"上游 blob 缺失：{rel} ({new_blob})")
    existed = target.exists()
    if existed:
        if target.is_dir():
            raise SyncError(f"写入冲突：目标为目录而非文件 {target_rel}")
        current = target.read_bytes()
        if current == data:
            return
        if cls == "normal":
            if mode == "A" or _is_zero_sha(old_blob or ""):
                raise SyncError(f"新增冲突：目标路径已存在且内容不同 {rel}")
            expected = _blob_bytes(repo, old_blob or "")
            if expected is None or current != expected:
                raise SyncError(f"修改冲突：{rel} 的当前内容与上游旧版本不一致")
        elif not allow_trash_overwrite:
            raise SyncError(
                f"半清理目标已存在且内容不同，拒绝静默覆盖 {target_rel}；"
                f"确认后请加 --allow-trash-overwrite"
            )
    elif cls == "normal" and mode in ("M", "T"):
        raise SyncError(f"修改冲突：目标文件不存在 {rel}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    staged.add(target_rel)
    if cls == "half":
        action = "更新" if existed else "新增"
        trash_entries.append({"orig": rel, "trash": target_rel, "action": action})
def apply_commit_changes(repo: Path, changes: list[Change], rules: IgnoreRules, *,
                         map_half: bool, allow_trash_overwrite: bool,
                         staged: set[str]) -> tuple[list[dict], list[dict]]:
    """把单个上游 commit 的变更应用到目标工作区（仅写文件，不提交）。"""
    dropped: list[dict] = []
    trash_entries: list[dict] = []
    for ch in changes:
        kind = ch.status[:1]
        if kind == "R":
            if not ch.old_path or not ch.new_path:
                raise SyncError(f"重命名条目缺少路径：{ch.status}")
            _apply_delete(repo, ch.old_path, ch.old_blob, rules,
                          map_half=map_half, allow_trash_overwrite=allow_trash_overwrite,
                          staged=staged, dropped=dropped, trash_entries=trash_entries)
            _apply_write(repo, ch.new_path, ch.new_blob, ch.old_blob, "A", rules,
                         map_half=map_half, allow_trash_overwrite=allow_trash_overwrite,
                         staged=staged, dropped=dropped, trash_entries=trash_entries)
        elif kind == "C":
            if not ch.new_path:
                raise SyncError("复制条目缺少新路径")
            _apply_write(repo, ch.new_path, ch.new_blob, None, "A", rules,
                         map_half=map_half, allow_trash_overwrite=allow_trash_overwrite,
                         staged=staged, dropped=dropped, trash_entries=trash_entries)
        elif kind == "A":
            if not ch.new_path:
                raise SyncError("新增条目缺少路径")
            _apply_write(repo, ch.new_path, ch.new_blob, None, "A", rules,
                         map_half=map_half, allow_trash_overwrite=allow_trash_overwrite,
                         staged=staged, dropped=dropped, trash_entries=trash_entries)
        elif kind == "D":
            if not ch.old_path:
                raise SyncError("删除条目缺少路径")
            _apply_delete(repo, ch.old_path, ch.old_blob, rules,
                          map_half=map_half, allow_trash_overwrite=allow_trash_overwrite,
                          staged=staged, dropped=dropped, trash_entries=trash_entries)
        elif kind in ("M", "T"):
            if not ch.new_path:
                raise SyncError("修改条目缺少路径")
            _apply_write(repo, ch.new_path, ch.new_blob, ch.old_blob, kind, rules,
                         map_half=map_half, allow_trash_overwrite=allow_trash_overwrite,
                         staged=staged, dropped=dropped, trash_entries=trash_entries)
        else:
            raise SyncError(f"不支持的上游 diff 状态：{ch.status}")
    return dropped, trash_entries
def check_gitignore_consistency(repo: Path, rules: IgnoreRules) -> list[str]:
    """检查内置清理规则与仓库 .gitignore 两段规则是否一致；返回警告列表。"""
    warnings: list[str] = []
    if not (repo / ".gitignore").exists():
        warnings.append("目标仓库缺少 .gitignore，当前仅使用脚本内置清理规则。")
    missing_full = [p for p in BUILTIN_FULL_CLEAN if p not in rules.from_file_full]
    missing_half = [p for p in BUILTIN_HALF_CLEAN if p not in rules.from_file_half]
    extra_full = [p for p in rules.from_file_full if p not in BUILTIN_FULL_CLEAN]
    extra_half = [p for p in rules.from_file_half if p not in BUILTIN_HALF_CLEAN]
    if missing_full:
        warnings.append(
            "内置【全清理】规则未出现在 .gitignore 的 `# 全清理（文件夹内已无残留）` 段："
            + ", ".join(missing_full)
        )
    if missing_half:
        warnings.append(
            "内置【半清理】规则未出现在 .gitignore 的 `# 半清理` 段："
            + ", ".join(missing_half)
        )
    if extra_full:
        warnings.append(
            ".gitignore【全清理】段包含内置规则之外的条目（这些条目同样会生效）："
            + ", ".join(extra_full)
        )
    if extra_half:
        warnings.append(
            ".gitignore【半清理】段包含内置规则之外的条目（这些条目同样会映射/丢弃）："
            + ", ".join(extra_half)
        )
    return warnings


def update_trash_readme(repo: Path, entries: list[dict], sha: str, subject: str, *,
                        dry_run: bool = False) -> tuple[Optional[str], str]:
    """维护 `.trash/README.md` 的上游同步记录；返回 (是否修改的相对路径, 提示)。"""
    if not entries:
        return None, ""
    display_subject = " ".join(subject.split()) or sha[:12]
    if dry_run:
        return TRASH_README, f"dry-run：将向 {TRASH_README} 追加 {len(entries)} 条半清理同步记录"
    path = repo.joinpath(*TRASH_README.split("/"))
    if path.exists():
        text = path.read_text(encoding="utf-8", errors="replace")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "# `.trash` 半清理保留区\n"
    if "## 上游同步记录" not in text:
        text = text.rstrip() + "\n\n## 上游同步记录\n\n"
    new_lines: list[str] = []
    for entry in entries:
        line = (
            f"- `{sha[:12]}` {entry['action']}：原路径 `{entry['orig']}` "
            f"→ `{entry['trash']}`（上游提交：{display_subject}）"
        )
        if line not in text:
            new_lines.append(line)
    if not new_lines:
        return None, f"{TRASH_README} 已有相同记录"
    if not text.endswith("\n"):
        text += "\n"
    text += "\n".join(new_lines) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return TRASH_README, f"已向 {TRASH_README} 追加 {len(new_lines)} 条半清理同步记录"


def stage_paths(repo: Path, paths: set[str]) -> None:
    rels = sorted(p for p in paths if p)
    for start in range(0, len(rels), 100):
        batch = rels[start:start + 100]
        git(repo, ["add", "-A", "--", *batch])


def get_commit_info(repo: Path, sha: str) -> tuple[str, str, str, str, str]:
    raw = git(repo, ["show", "-s", "--format=%an%x00%ae%x00%aI%x00%B", sha]).stdout
    parts = raw.split(b"\0", 3)
    if len(parts) < 4:
        raise SyncError(f"无法读取上游提交信息：{sha}")
    author_name = parts[0].decode("utf-8", "replace").strip()
    author_email = parts[1].decode("utf-8", "replace").strip()
    author_date = parts[2].decode("utf-8", "replace").strip()
    message = parts[3].decode("utf-8", "replace").rstrip("\n")
    subject = message.splitlines()[0].strip() if message.strip() else sha[:12]
    return author_name, author_email, author_date, message, subject


def make_sync_message(message: str, sha: str, upstream_url: str) -> str:
    body = message.rstrip()
    repo_line = " ".join(upstream_url.split())
    trailer = f"Upstream-Commit: {sha}\nUpstream-Repo: {repo_line}"
    return f"{body}\n\n{trailer}\n" if body else f"{trailer}\n"


def commit_staged(repo: Path, message: str, author_name: str,
                  author_email: str, author_date: str) -> str:
    fd, tmp_name = tempfile.mkstemp(prefix="sync-commit-", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(message)
        env = os.environ.copy()
        if author_name:
            env["GIT_AUTHOR_NAME"] = author_name
        if author_email:
            env["GIT_AUTHOR_EMAIL"] = author_email
        if author_date:
            env["GIT_AUTHOR_DATE"] = author_date
        proc = subprocess.run(
            ["git", "commit", "--quiet", "-F", tmp_name],
            cwd=str(repo), stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        )
        if proc.returncode != 0:
            stderr = proc.stderr.decode("utf-8", "replace").strip()
            stdout = proc.stdout.decode("utf-8", "replace").strip()
            raise SyncError(f"git commit 失败：{stderr or stdout}")
    finally:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
    return git(repo, ["rev-parse", "HEAD"]).stdout.decode().strip()
def _preview_one(change: Change, repo: Path, rules: IgnoreRules, *, map_half: bool,
                 dropped_all: list[str], trash_all: list[str]) -> None:
    kind = change.status[:1]
    if kind == "R":
        ops = [(change.old_path, "删除"), (change.new_path, "新增")]
    elif kind == "C":
        ops = [(change.new_path, "新增")]
    elif kind == "A":
        ops = [(change.new_path, "新增")]
    elif kind == "D":
        ops = [(change.old_path, "删除")]
    else:
        ops = [(change.new_path, "修改")]
    for path, op in ops:
        if not path:
            continue
        cls = rules.classify(path, map_half=map_half)
        if cls in ("full", "ignored", "half-disabled"):
            dropped_all.append(path)
            print(f"    {op} 丢弃[{cls}] {path}")
        elif cls == "half":
            target_rel = f"{TRASH_DIR}/{path}"
            trash_all.append(path)
            print(f"    {op} 半清理映射 {path} -> {target_rel}")
            target = repo.joinpath(*target_rel.split("/"))
            if target.exists() and op in ("新增", "修改"):
                data = _blob_bytes(repo, change.new_blob)
                if target.is_file() and data is not None and target.read_bytes() != data:
                    print(f"      [警告] {target_rel} 已存在且内容不同，实际同步默认会中止")
        else:
            print(f"    {op} 保留 {path}")


def preview_plan(repo: Path, commits: list[str], rules: IgnoreRules, *,
                 map_half: bool) -> None:
    dropped_all: list[str] = []
    trash_all: list[str] = []
    total_files = 0
    print(f"dry-run：将按顺序同步 {len(commits)} 个上游提交（不修改文件/不提交/不推送）")
    for idx, sha in enumerate(commits, 1):
        _, _, _, _, subject = get_commit_info(repo, sha)
        changes = get_changes(repo, sha)
        total_files += len(changes)
        print(f"[{idx}/{len(commits)}] {sha[:10]} {subject}（{len(changes)} 个文件变更）")
        for change in changes:
            _preview_one(change, repo, rules, map_half=map_half,
                         dropped_all=dropped_all, trash_all=trash_all)
    print(
        f"dry-run 汇总：{len(commits)} 个提交，{total_files} 个文件变更；"
        f"丢弃 {len(dropped_all)} 项，半清理映射 {len(trash_all)} 项。"
    )
    if dropped_all:
        print("将被丢弃的路径：")
        for path in dropped_all:
            print(f"  - {path}")
    if trash_all:
        print(f"提示：实际同步会更新 {TRASH_README} 以记录半清理映射。")
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="按 commit 同步上游 MineSweeperTetris 到清理后的仓库（使用系统全局 git/ssh）。",
    )
    parser.add_argument("--upstream", "--upstream-repo", dest="upstream",
                        default=DEFAULT_UPSTREAM,
                        help=f"上游仓库 SSH 地址或本地测试路径（默认 {DEFAULT_UPSTREAM}）")
    parser.add_argument("--upstream-branch", default=DEFAULT_UPSTREAM_BRANCH,
                        help=f"上游分支（默认 {DEFAULT_UPSTREAM_BRANCH}）")
    parser.add_argument("--target-dir", default=str(Path(__file__).resolve().parent.parent),
                        help="目标仓库本地路径（默认脚本所在仓库根目录）")
    parser.add_argument("--target-branch", default=DEFAULT_TARGET_BRANCH,
                        help=f"目标分支，需为当前已检出分支（默认 {DEFAULT_TARGET_BRANCH}）")
    parser.add_argument("--target-remote", "--target-repo", dest="target_remote",
                        default=None,
                        help="推送目标远端 URL（默认取目标仓库 origin；仅 --push 时使用）")
    parser.add_argument("--last-synced", "--start-commit", dest="last_synced",
                        default=None,
                        help="上次已同步的上游 commit（exclusive；默认读取状态文件）")
    parser.add_argument("--until-commit", default=None,
                        help="只同步到该上游 commit（含）为止，便于分批验证")
    parser.add_argument("--state-file", default=DEFAULT_STATE_FILE,
                        help=f"状态文件相对目标仓库根的路径（默认 {DEFAULT_STATE_FILE}）")
    half_group = parser.add_mutually_exclusive_group()
    half_group.add_argument("--map-half-clean", dest="map_half", action="store_true",
                            default=True,
                            help="把命中 # 半清理 规则的路径映射到 .trash/<原路径>（默认开启）")
    half_group.add_argument("--no-half-clean-map", dest="map_half", action="store_false",
                            help="不映射半清理路径，直接丢弃并记录")
    parser.add_argument("--allow-trash-overwrite", action="store_true",
                        help="显式允许覆盖/删除 .trash 中已存在的同名文件（默认遇冲突中止）")
    parser.add_argument("--dry-run", action="store_true",
                        help="仅预览将同步的 commit/文件，不修改文件、不提交、不推送")
    parser.add_argument("--push", action="store_true",
                        help="应用完成后通过 SSH 正常推送目标分支（非强推，默认不推送）")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    repo = Path(args.target_dir).resolve()
    validate_remote_url(args.upstream, "上游仓库")
    try:
        top = git(repo, ["rev-parse", "--show-toplevel"]).stdout.decode().strip()
        repo = Path(top).resolve()
    except SyncError:
        raise SyncError(f"目标路径不是 Git 仓库：{args.target_dir}")
    status = git(repo, ["status", "--porcelain"]).stdout.decode("utf-8", "replace").strip()
    if status:
        raise SyncError("目标仓库工作区不干净，请先提交/清理后重试：\n" + status)
    branch = git(repo, ["rev-parse", "--abbrev-ref", "HEAD"]).stdout.decode().strip()
    if branch != args.target_branch:
        raise SyncError(
            f"目标当前分支为 {branch!r}，与 --target-branch {args.target_branch!r} 不一致；"
            f"请先切换到目标分支"
        )
    rules = IgnoreRules(repo)
    for warning in check_gitignore_consistency(repo, rules):
        print(f"警告：{warning}", file=sys.stderr)

    state_path = (repo / args.state_file).resolve()
    if not state_path.is_relative_to(repo):
        raise SyncError(f"--state-file 必须位于目标仓库内：{args.state_file}")
    state_rel = state_path.relative_to(repo).as_posix()
    state: Optional[dict] = None
    if state_path.exists():
        try:
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise SyncError(f"无法读取状态文件 {state_rel}：{exc}")
        if not isinstance(loaded, dict):
            raise SyncError(f"状态文件 {state_rel} 格式错误（应为 JSON 对象）")
        state = loaded
    last_synced = args.last_synced
    if not last_synced and state:
        last_synced = state.get("last_synced_upstream")
    if not last_synced:
        raise SyncError(
            "未找到上次同步的上游 commit；请先创建/提交 AI/sync_state.json，"
            "或使用 --last-synced <commit> 指定起点"
        )
    temp_ref = "refs/upstream-sync/current"
    try:
        git(repo, ["fetch", "--no-tags", args.upstream,
                   f"+refs/heads/{args.upstream_branch}:{temp_ref}"])
        head = git(repo, ["rev-parse", temp_ref]).stdout.decode().strip()
        last_full = git(repo, ["rev-parse", f"{last_synced}^{{commit}}"]).stdout.decode().strip()
        ancestor = git(repo, ["merge-base", "--is-ancestor", last_full, head], check=False)
        if ancestor.returncode == 1:
            raise SyncError(
                f"上次同步 commit {last_full[:10]} 不是上游 {args.upstream_branch} 的祖先，"
                f"上游可能被强推/改写；已中止，未做任何修改"
            )
        if ancestor.returncode != 0:
            detail = ancestor.stderr.decode("utf-8", "replace").strip()
            raise SyncError(f"无法检查上游提交关系：{detail}")
        commits = git(repo, ["rev-list", "--reverse", "--first-parent",
                             f"{last_full}..{head}"]).stdout.decode().split()
        if args.until_commit:
            until_full = git(repo, ["rev-parse",
                                    f"{args.until_commit}^{{commit}}"]).stdout.decode().strip()
            if until_full not in commits:
                raise SyncError("--until-commit 不在本次上游待同步范围内")
            commits = commits[:commits.index(until_full) + 1]
        if not commits:
            print(f"已是最新：上游 {args.upstream_branch} 没有新提交（{head[:10]}）")
            return 0
        if args.dry_run:
            preview_plan(repo, commits, rules, map_half=args.map_half)
            return 0
        return apply_sync(repo, args, commits, rules, state, state_path, state_rel,
                          last_full)
    finally:
        git(repo, ["update-ref", "-d", temp_ref], check=False)
def apply_sync(repo: Path, args: argparse.Namespace, commits: list[str],
               rules: IgnoreRules, state: Optional[dict], state_path: Path,
               state_rel: str, last_full: str) -> int:
    origin = git(repo, ["remote", "get-url", "origin"], check=False)
    origin_url = origin.stdout.decode().strip() if origin.returncode == 0 else ""
    if state is None:
        state = {
            "schema": 1,
            "upstream": args.upstream,
            "upstream_branch": args.upstream_branch,
            "target_branch": args.target_branch,
            "target": args.target_remote or origin_url,
            "last_synced_upstream": last_full,
            "history": [],
        }
    else:
        state["upstream"] = args.upstream
        state["upstream_branch"] = args.upstream_branch
        state["target_branch"] = args.target_branch
        if args.target_remote or origin_url:
            state["target"] = args.target_remote or origin_url
    if not isinstance(state.get("history"), list):
        state["history"] = []
    original_head = git(repo, ["rev-parse", "HEAD"]).stdout.decode().strip()
    applied = 0
    try:
        for idx, sha in enumerate(commits, 1):
            author_name, author_email, author_date, message, subject = get_commit_info(repo, sha)
            changes = get_changes(repo, sha)
            staged: set[str] = set()
            dropped, trash_entries = apply_commit_changes(
                repo, changes, rules,
                map_half=args.map_half,
                allow_trash_overwrite=args.allow_trash_overwrite,
                staged=staged,
            )
            state["last_synced_upstream"] = sha
            state["history"].append({
                "upstream_commit": sha,
                "subject": subject,
                "dropped_paths": dropped,
                "half_clean_changes": trash_entries,
            })
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(
                json.dumps(state, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8", newline="\n",
            )
            staged.add(state_rel)
            readme_rel, readme_msg = update_trash_readme(repo, trash_entries, sha, subject)
            if readme_rel:
                staged.add(readme_rel)
            stage_paths(repo, staged)
            staged_check = git(repo, ["diff", "--cached", "--quiet"], check=False)
            if staged_check.returncode == 0:
                raise SyncError(f"上游提交 {sha[:10]} 没有产生可提交的变更")
            sync_message = make_sync_message(message, sha, args.upstream)
            new_sha = commit_staged(repo, sync_message, author_name,
                                    author_email, author_date)
            applied += 1
            print(f"[{idx}/{len(commits)}] {sha[:10]} -> {new_sha[:10]} {subject}")
            for item in dropped:
                print(f"    丢弃[{item['reason']}]: {item['path']}")
            for entry in trash_entries:
                print(f"    半清理映射: {entry['orig']} -> {entry['trash']}")
            if readme_msg:
                print(f"    {readme_msg}")
    except Exception:
        # 安全回滚：恢复到同步前 HEAD，并清理本次写入但未跟踪的文件。
        git(repo, ["reset", "--hard", original_head], check=False)
        git(repo, ["clean", "-fd"], check=False)
        raise
    if args.push:
        target_remote = args.target_remote
        if not target_remote:
            target_remote = git(repo, ["remote", "get-url", "origin"]).stdout.decode().strip()
        validate_remote_url(target_remote, "目标仓库")
        try:
            git(repo, ["push", target_remote,
                       f"HEAD:refs/heads/{args.target_branch}"])
        except SyncError as exc:
            raise SyncError(
                f"{exc}\n本地已生成 {applied} 个同步提交并保留在 {args.target_branch}，"
                f"但推送失败；未使用强制推送，请检查 SSH/远端后手动普通推送"
            )
        print(f"已通过 git/ssh 推送 {args.target_branch} -> {target_remote}（非强推）")
    print(f"同步完成：应用 {applied} 个上游提交，状态已写入 {state_rel}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SyncError as exc:
        print(f"同步中止：{exc}", file=sys.stderr)
        raise SystemExit(2)
    except KeyboardInterrupt:
        print("同步已中断。", file=sys.stderr)
        raise SystemExit(130)








