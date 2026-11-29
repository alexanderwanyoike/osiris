"""Runs the Harness's own tools on stdio.

The Engine spawns this when the Harness registers it; what the tools do is in
osiris/apps/harness_tools.py and osiris/apps/picture_tools.py, where it is
tested.
"""
import os
import sys
from datetime import date
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for candidate in ("/usr/share/osiris/lib", REPO):
    if os.path.isdir(os.path.join(candidate, "osiris")):
        sys.path.insert(0, candidate)
        break
from osiris.apps.tools_command import folder  # noqa: E402
from osiris.platform import RealFileSystem  # noqa: E402

# The theme engine's adapter ships with the Osiris tools.
sys.path.insert(0, str(folder(RealFileSystem(), Path(REPO))))

from theme_store import EngineStore  # noqa: E402

from osiris.apps.harness_tools import server  # noqa: E402
from osiris.harness.log import LOG_FILE, HarnessLog  # noqa: E402
from osiris.harness.media.catalog import FalCatalog  # noqa: E402
from osiris.harness.media.connected import ConnectedFal  # noqa: E402
from osiris.harness.media.fal import FalImages  # noqa: E402
from osiris.harness.media.key import fal_key  # noqa: E402
from osiris.harness.media.pictures import Pictures  # noqa: E402
from osiris.harness.proposals import SKILLS  # noqa: E402
from osiris.harness.trust import auto_mode_on  # noqa: E402
from osiris.platform import SystemIdentity, UrllibClient  # noqa: E402

if __name__ == "__main__":
    files, home = RealFileSystem(), SystemIdentity().home
    # A picture takes seconds, and longer when FAL is busy.
    http = UrllibClient(timeout=120)
    catalog = FalCatalog(http, lambda: fal_key(files, home))
    fal = ConnectedFal(
        files, home, lambda key, before: FalImages(http, key, catalog.spec, before), date.today)
    server(HarnessLog(files, home / LOG_FILE),
           skill_taken=lambda name: files.exists(home / SKILLS / name),
           auto_mode=auto_mode_on(files, home),
           store=EngineStore(),
           pictures=Pictures(fal, files, home, catalog)).run()
