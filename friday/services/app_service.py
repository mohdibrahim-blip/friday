from __future__ import annotations

import difflib
import os
import subprocess
from pathlib import Path
from typing import Optional

from friday.services.app_indexer import AppIndexer, AppEntry
from friday.config.config import DATA_DIR


class AppService:

    def __init__(self, cache_path: Optional[Path] = None):

        if cache_path is None:
            cache_path = Path(DATA_DIR) / "app_cache.json"

        self.indexer = AppIndexer(Path(cache_path))

        self._entries: dict[str, AppEntry] = self.indexer.load()

    # -----------------------------------------------------

    def refresh(self) -> int:

        self._entries = self.indexer.refresh()

        return len(self._entries)

    # -----------------------------------------------------

    def find(self, query: str) -> Optional[AppEntry]:

        if not query:
            return None

        query = query.lower().strip()

        # Exact match

        if query in self._entries:

            return self._entries[query]

        # Alias match

        for entry in self._entries.values():

            if query in entry.aliases:

                return entry

        # Partial match

        partial = []

        for key, entry in self._entries.items():

            if query in key:

                partial.append(entry)

                continue

            if any(query in alias for alias in entry.aliases):

                partial.append(entry)

        if partial:

            return min(partial, key=lambda x: len(x.name))

        # Fuzzy

        searchable = {}

        for entry in self._entries.values():

            searchable[entry.name.lower()] = entry

            for alias in entry.aliases:

                searchable.setdefault(alias, entry)

        matches = difflib.get_close_matches(

            query,

            searchable.keys(),

            n=1,

            cutoff=0.60

        )

        if matches:

            return searchable[matches[0]]

        return None

    # -----------------------------------------------------

    def launch(self, query: str):

        entry = self.find(query)

        if entry is None:

            return (

                False,

                f"Sorry Sir, I couldn't find '{query}'."

            )

        try:

            if entry.is_uwp:

                os.startfile(entry.exe)

            else:

                subprocess.Popen(

                    [entry.exe],

                    shell=False

                )

            return (

                True,

                f"Opening {entry.name}, Sir."

            )

        except Exception as e:

            return (

                False,

                f"Found {entry.name} but failed to launch.\n{e}"

            )

    # -----------------------------------------------------

    def list_apps(self):

        return sorted(

            {

                entry.name

                for entry in self._entries.values()

            }

        )