"""
services/app_indexer.py

Discovers installed applications on Windows from multiple sources and
builds a searchable, cached application index.

Sources:
    - Start Menu (user + common)
    - Desktop (user + public)
    - System PATH
    - Registry (App Paths)
    - Program Files / Program Files (x86)
    - UWP / Microsoft Store apps (via Get-StartApps)

Design rules (per FRIDAY philosophy):
    - No hardcoded user paths.
    - No manually maintained JSON mapping — the cache is fully
      regenerable via refresh().
    - Every source is independently replaceable and failure-isolated:
      one broken source never blocks the others.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Iterable, Optional

try:
    import winreg  # Windows only
    _HAS_WINREG = True
except ImportError:
    _HAS_WINREG = False

try:
    import win32com.client  # pywin32, used to resolve .lnk shortcuts
    _HAS_PYWIN32 = True
except ImportError:
    _HAS_PYWIN32 = False


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class AppEntry:
    name: str                  # canonical display name
    exe: str                   # resolved executable path OR UWP launch string
    source: str                # "start_menu" | "desktop" | "path" | "registry" | "program_files" | "uwp"
    is_uwp: bool = False
    aliases: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "AppEntry":
        return AppEntry(
            name=d["name"],
            exe=d["exe"],
            source=d.get("source", "unknown"),
            is_uwp=d.get("is_uwp", False),
            aliases=d.get("aliases", []),
        )


# ---------------------------------------------------------------------------
# Alias generation
# ---------------------------------------------------------------------------

# Seed aliases for apps whose common nicknames don't derive cleanly from
# their display name. This augments automatic discovery, it never
# replaces it — nothing here is required for the launcher to work.
_KNOWN_ALIASES: dict[str, list[str]] = {
    "visual studio code": ["code", "vscode", "vs code"],
    "google chrome": ["chrome"],
    "microsoft edge": ["edge"],
    "mozilla firefox": ["firefox"],
    "windows terminal": ["terminal", "wt"],
    "microsoft word": ["word", "winword"],
    "microsoft excel": ["excel"],
    "microsoft powerpoint": ["powerpoint", "ppt"],
    "notepad++": ["notepad plus plus", "npp"],
    "visual studio": ["vs", "devenv"],
    "windows powershell": ["powershell", "ps"],
}

_NOISE_WORDS = {"the", "a", "an", "for", "and", "app", "application"}

_SUFFIX_PATTERN = re.compile(
    r"\s*\((x86|x64|64-bit|32-bit)\)\s*$|\s*\d{4}\s*$", re.IGNORECASE
)


def _normalize(name: str) -> str:
    return _SUFFIX_PATTERN.sub("", name).strip()


def build_aliases(display_name: str) -> list[str]:
    """Generate a set of reasonable search aliases for an app name."""
    clean = _normalize(display_name)
    lower = clean.lower()
    aliases = {lower}

    if lower in _KNOWN_ALIASES:
        aliases.update(_KNOWN_ALIASES[lower])

    words = [w for w in re.split(r"[\s\-_]+", lower) if w]
    meaningful = [w for w in words if w not in _NOISE_WORDS]

    if meaningful:
        aliases.add(meaningful[0])  # first word, e.g. "spotify music" -> "spotify"

    if len(meaningful) >= 2:
        acronym = "".join(w[0] for w in meaningful if w)
        if 1 < len(acronym) <= 5:
            aliases.add(acronym)  # e.g. "visual studio code" -> "vsc"

    no_space = "".join(meaningful)
    if no_space:
        aliases.add(no_space)  # e.g. "vs code" -> "vscode"

    aliases.discard("")
    return sorted(aliases)


# Generic keywords that mark an entry as a system/background process rather
# than something a user would ever say "open X" for — updater stubs, OEM
# background agents, UI host processes, uninstallers, verifiers, etc.
# Substring match (not word-boundary) on purpose: registry/PATH entries are
# frequently CamelCase-concatenated (e.g. "AcerCCAgent", "ApplicationFrameHost")
# with no separator a word-boundary regex could anchor on.
_NOISE_KEYWORDS = (
    "uninstall", "updater", "update", "verifier", "background",
    "diagnostic", "telemetry", "helper", "broker", "host",
    "setup", "crash", "reporter", "agent", "registration",
    "installer", "watchdog", "redistributable", "vcredist",
)


def _is_noise(name: str) -> bool:
    lowered = name.lower()
    return any(keyword in lowered for keyword in _NOISE_KEYWORDS)


def _is_system_path(exe_path: str) -> bool:
    """
    True if exe_path resolves to somewhere under the Windows directory
    (System32, SysWOW64, WinSxS, the .NET Framework tree, etc.).

    This is where the bulk of index noise actually comes from: System32
    is always on PATH and holds hundreds of internal OS components
    (bitlocker helpers, code-integrity diagnostics, ActiveX installer
    services...) that no one launches by name. Filtering by *location*
    scales far better than trying to blocklist every such name — genuine
    tools that happen to live there (Notepad, Calculator) are still
    picked up separately via Start Menu shortcuts or the UWP scan.
    """
    windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows"
    try:
        exe_resolved = Path(exe_path).resolve()
        win_resolved = Path(windir).resolve()
        return exe_resolved == win_resolved or win_resolved in exe_resolved.parents
    except (OSError, ValueError):
        return False


# ---------------------------------------------------------------------------
# Indexer
# ---------------------------------------------------------------------------

class AppIndexer:
    """
    Discovers installed applications from every available Windows source
    and merges them into a single deduplicated, alias-enriched index.
    """

    START_MENU_DIRS = [
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
    ]
    DESKTOP_DIRS = [
        Path.home() / "Desktop",
        Path(os.environ.get("PUBLIC", "")) / "Desktop",
    ]
    PROGRAM_FILES_DIRS = [
        Path(os.environ.get("PROGRAMFILES", "C:/Program Files")),
        Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")),
    ]

    # Lower number = higher trust when the same app is found by multiple
    # sources (a real registry/UWP entry beats a shortcut pointing at an
    # uninstaller stub).
    _SOURCE_PRIORITY = {
        "uwp": 0, "registry": 1, "start_menu": 2,
        "program_files": 3, "desktop": 4, "path": 5,
    }

    def __init__(self, cache_path: Path):
        self.cache_path = Path(cache_path)
        self._entries: dict[str, AppEntry] = {}

    # -- public API -----------------------------------------------------

    def refresh(self) -> dict[str, AppEntry]:
        """Rebuild the full index from scratch and persist it to disk."""
        self._entries = {}
        sources = [
            self._scan_start_menu,
            self._scan_desktop,
            self._scan_path,
            self._scan_registry_app_paths,
            self._scan_program_files,
            self._scan_uwp,
        ]
        for finder in sources:
            try:
                for entry in finder():
                    self._merge(entry)
            except Exception as exc:
                # A failing source should never block the rest of the index.
                print(f"[AppIndexer] source {finder.__name__} failed: {exc}", file=sys.stderr)

        self._purge_stale()
        self._save()
        return self._entries

    def _purge_stale(self) -> int:
        """
        Drop cached entries whose exe points at a version-pinned
        WindowsApps path that no longer exists on disk (Store apps
        auto-update and invalidate these). Called during refresh() so
        a rebuild can't keep resurrecting dead entries from the old
        cache contents.
        """
        stale = [
            k for k, v in self._entries.items()
            if self._is_stale_windowsapps(v.exe) and not os.path.exists(v.exe)
        ]
        for k in stale:
            del self._entries[k]
        return len(stale)

    @staticmethod
    def _is_stale_windowsapps(exe_path: str) -> bool:
        """
        True if exe_path points into the WindowsApps store folder with a
        version-pinned package directory (e.g.
        ...\\Microsoft.WindowsNotepad_11.2605.29.0_x64__8wekyb3d8bbwe\\...).

        Store apps auto-update and every update rewrites the version
        segment, so these registry-sourced paths go stale within weeks.
        The launchable identity of a store app is its version-less
        shell:AppsFolder AppID, which never changes - that's what the
        UWP scan records.
        """
        if not exe_path:
            return False
        normalized = exe_path.replace("/", "\\").lower()
        return "windowsapps" in normalized and "_8wekyb3d8bbwe" in normalized

    def load(self) -> dict[str, AppEntry]:
        """Load the cached index from disk, building it if missing/corrupt."""
        if not self.cache_path.exists():
            return self.refresh()
        try:
            raw = json.loads(self.cache_path.read_text(encoding="utf-8"))
            self._entries = {k: AppEntry.from_dict(v) for k, v in raw.items()}
        except (json.JSONDecodeError, OSError, KeyError, TypeError, AttributeError):
            # Covers a missing file, invalid JSON, and also a cache written
            # by an older/incompatible schema (e.g. the old flat
            # {name: path_string} format) — any of these should just
            # trigger a clean rebuild rather than crash.
            return self.refresh()
        return self._entries

    # -- merging ----------------------------------------------------------

    def _merge(self, entry: AppEntry) -> None:
        key = _normalize(entry.name).lower()
        if not key or _is_noise(entry.name):
            return
        if not entry.is_uwp and _is_system_path(entry.exe):
            return
        entry.aliases = build_aliases(entry.name)

        existing = self._entries.get(key)
        if existing is None:
            self._entries[key] = entry
            return

        if self._SOURCE_PRIORITY.get(entry.source, 9) < self._SOURCE_PRIORITY.get(existing.source, 9):
            entry.aliases = sorted(set(existing.aliases) | set(entry.aliases))
            self._entries[key] = entry
        else:
            existing.aliases = sorted(set(existing.aliases) | set(entry.aliases))

    def _save(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        data = {k: v.to_dict() for k, v in self._entries.items()}
        self.cache_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # -- discovery sources --------------------------------------------------

    def _scan_start_menu(self) -> Iterable[AppEntry]:
        for base in self.START_MENU_DIRS:
            if not base.exists():
                continue
            for lnk in base.rglob("*.lnk"):
                target = self._resolve_shortcut(lnk)
                if target and target.lower().endswith(".exe"):
                    yield AppEntry(name=lnk.stem, exe=target, source="start_menu")

    def _scan_desktop(self) -> Iterable[AppEntry]:
        for base in self.DESKTOP_DIRS:
            if not base.exists():
                continue
            for lnk in base.glob("*.lnk"):
                target = self._resolve_shortcut(lnk)
                if target and target.lower().endswith(".exe"):
                    yield AppEntry(name=lnk.stem, exe=target, source="desktop")

    def _scan_path(self) -> Iterable[AppEntry]:
        seen_dirs = set()
        for raw_dir in os.environ.get("PATH", "").split(os.pathsep):
            d = Path(raw_dir)
            if not d.exists() or d in seen_dirs:
                continue
            seen_dirs.add(d)
            try:
                for f in d.iterdir():
                    if f.is_file() and f.suffix.lower() == ".exe":
                        yield AppEntry(name=f.stem, exe=str(f), source="path")
            except (PermissionError, OSError):
                continue

    def _scan_registry_app_paths(self) -> Iterable[AppEntry]:
        if not _HAS_WINREG:
            return
        key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive, key_path) as key:
                    i = 0
                    while True:
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                        except OSError:
                            break
                        i += 1
                        try:
                            with winreg.OpenKey(key, subkey_name) as sub:
                                exe_path, _ = winreg.QueryValueEx(sub, "")
                                if exe_path and exe_path.lower().endswith(".exe"):
                                    yield AppEntry(
                                        name=Path(subkey_name).stem,
                                        exe=exe_path,
                                        source="registry",
                                    )
                        except OSError:
                            continue
            except OSError:
                continue

    def _scan_program_files(self) -> Iterable[AppEntry]:
        # Shallow scan: top-level app folder, one level deep for the exe.
        # Program Files trees are huge; a deep recursive scan is slow and
        # mostly finds helper/uninstaller binaries, not launch targets.
        for base in self.PROGRAM_FILES_DIRS:
            if not base.exists():
                continue
            try:
                for app_dir in base.iterdir():
                    if not app_dir.is_dir():
                        continue
                    try:
                        exes = list(app_dir.glob("*.exe")) or list(app_dir.glob("*/*.exe"))
                    except (PermissionError, OSError):
                        continue
                    if exes:
                        best = min(exes, key=lambda p: len(p.parts))
                        yield AppEntry(name=app_dir.name, exe=str(best), source="program_files")
            except (PermissionError, OSError):
                continue

    def _scan_uwp(self) -> Iterable[AppEntry]:
        """
        UWP / Microsoft Store apps (Spotify-from-Store, WhatsApp, etc.)
        aren't launched via a plain .exe — they're launched via
        shell:AppsFolder\\<AppUserModelID>. Get-StartApps returns exactly
        the launchable UWP + Store apps for the current user, without
        needing to hand-parse the WindowsApps folder (which is
        permission-locked anyway).
        """
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-StartApps | ConvertTo-Json -Compress"],
                capture_output=True, text=True, timeout=15,
            )
        except (subprocess.SubprocessError, FileNotFoundError):
            return
        if result.returncode != 0 or not result.stdout.strip():
            return
        try:
            apps = json.loads(result.stdout)
        except json.JSONDecodeError:
            return
        if isinstance(apps, dict):
            apps = [apps]
        for app in apps:
            name, app_id = app.get("Name"), app.get("AppID")
            if name and app_id:
                yield AppEntry(
                    name=name,
                    exe=f"shell:AppsFolder\\{app_id}",
                    source="uwp",
                    is_uwp=True,
                )

    # -- helpers --------------------------------------------------------

    def _resolve_shortcut(self, lnk_path: Path) -> Optional[str]:
        if not _HAS_PYWIN32:
            return None
        try:
            shell = win32com.client.Dispatch("WScript.Shell")
            shortcut = shell.CreateShortCut(str(lnk_path))
            return shortcut.Targetpath or None
        except Exception:
            return None
        