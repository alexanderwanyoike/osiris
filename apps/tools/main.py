"""Runs the Osiris tool server on stdio, over the real theme engine.

The Engine spawns this when the Harness registers it; what the tools do is in
osiris/apps/tool_server.py and osiris/themes/actions.py, where it is tested.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
# /usr/bin/osiris-tools runs this with runpy, which leaves this folder off the
# path; the adapters beside it are imported from here.
sys.path.insert(0, HERE)
for candidate in ("/usr/share/osiris/lib", REPO):
    if os.path.isdir(os.path.join(candidate, "osiris")):
        sys.path.insert(0, candidate)
        break

from skin_store import EngineSkinStore  # noqa: E402
from theme_store import EngineStore, user_wallpapers  # noqa: E402

from osiris.apps.tool_server import server  # noqa: E402
from osiris.platform import (  # noqa: E402
    RealFileSystem,
    SubprocessRunner,
    SystemIdentity,
)
from osiris.programs.programs import Programs  # noqa: E402
from osiris.records.tools import RECORD_FILE, ToolRecord  # noqa: E402

if __name__ == "__main__":
    files, home = RealFileSystem(), SystemIdentity().home
    runner = SubprocessRunner(sink=lambda _line: None)
    programs = Programs(files, runner, home)
    wallpapers = user_wallpapers(files, runner, home)
    server(EngineStore(), programs, ToolRecord(files, home / RECORD_FILE), wallpapers,
           skins=EngineSkinStore()).run()
