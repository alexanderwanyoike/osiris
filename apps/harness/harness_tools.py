"""Runs the Harness's own tools on stdio.

The Engine spawns this when the Harness registers it; what the tools do is in
osiris/apps/harness_tools.py, where it is tested.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for candidate in ("/usr/share/osiris/lib", REPO):
    if os.path.isdir(os.path.join(candidate, "osiris")):
        sys.path.insert(0, candidate)
        break

from osiris.apps.harness_tools import server  # noqa: E402
from osiris.harness.log import LOG_FILE, HarnessLog  # noqa: E402
from osiris.harness.proposals import SKILLS  # noqa: E402
from osiris.harness.trust import auto_mode_on  # noqa: E402
from osiris.platform import RealFileSystem, SystemIdentity  # noqa: E402

if __name__ == "__main__":
    files, home = RealFileSystem(), SystemIdentity().home
    server(HarnessLog(files, home / LOG_FILE),
           skill_taken=lambda name: files.exists(home / SKILLS / name),
           auto_mode=auto_mode_on(files, home)).run()
