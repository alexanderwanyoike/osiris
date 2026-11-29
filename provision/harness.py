"""Install the Harness bar.

    python3 provision/harness.py [--repo PATH]

Lays down:
    /usr/share/thoth/lib/thoth/             the thoth package
    /usr/share/osiris/harness/              the drawer (Super+A) and its Skins
    /usr/bin/osiris-harness                 launcher
    /usr/share/dbus-1/services/             D-Bus activation
    /etc/xdg/autostart/osiris-harness.desktop
    /usr/share/cinnamon/extensions/harness-drawer@osiris   placement and slide
    /usr/share/cinnamon/applets/harness@osiris             the panel button
    /usr/share/icons/hicolor/scalable/apps/osiris-provider-*  Provider logos
    /usr/share/icons/hicolor/scalable/apps/osiris-maker-*     model makers' logos
    /usr/lib/osiris/askpass                 the askpass helper (ADR 0018)
    /usr/lib/osiris/agent-bin/sudo          the agent's sudo

The bar imports the osiris package that provision/themes.py installs into
/usr/share/osiris/lib, so it runs after that. The Engine, opencode, is a
package dependency (osiris/iso/package.py), not installed here.
"""
import argparse
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from thoth.admin import (  # noqa: E402
    AGENT_SUDO,
    AGENT_SUDO_SCRIPT,
    HELPER,
    HELPER_SCRIPT,
)

HARNESS_DIR = "/usr/share/osiris/harness"
# The thoth package; Osiris's own library is in /usr/share/osiris/lib.
LIB_DIR = "/usr/share/thoth/lib"
MOVED_TO_TOOLS = ("tool_server.py", "theme_store.py", "skin_store.py")
LAUNCHER_PATH = "/usr/bin/osiris-harness"
# Enabled in provision/cinnamon.py.
DRAWER_EXTENSION = "harness-drawer@osiris"
PANEL_BUTTON = "harness@osiris"

LAUNCHER = """#!/usr/bin/env python3
import runpy
import sys

sys.argv[0] = "osiris-harness"
runpy.run_path("/usr/share/osiris/harness/main.py", run_name="__main__")
"""

# Resident, like the theme switcher, so Super+A only has to signal it and the
# Engine connection is already open. D-Bus starts it if it is not running.
AUTOSTART = """[Desktop Entry]
Type=Application
Name=Osiris
Comment=Keep Osiris ready for Super+A
Exec=/usr/bin/osiris-harness --gapplication-service
NoDisplay=true
X-GNOME-Autostart-enabled=true
"""

SERVICE = """[D-BUS Service]
Name=dev.osiris.Harness
Exec=/usr/bin/osiris-harness --gapplication-service
"""


def write(path: str, text: str, mode: int = 0o644) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)
    os.chmod(path, mode)
    print(f"  {path}")


def install_admin_scripts() -> None:
    """The helper hands a password to sudo and the agent's sudo picks the
    helper, so both, and the folders they sit in, are root's alone: a file the
    person could change would let anything they run read the password."""
    for folder in sorted({os.path.dirname(HELPER), os.path.dirname(AGENT_SUDO)}):
        os.makedirs(folder, exist_ok=True)
        os.chown(folder, 0, 0)
        os.chmod(folder, 0o755)
    for path, text in ((HELPER, HELPER_SCRIPT), (AGENT_SUDO, AGENT_SUDO_SCRIPT)):
        write(path, text, 0o755)
        os.chown(path, 0, 0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    args = parser.parse_args()

    print("installing the thoth package")
    package = os.path.join(args.repo, "thoth")
    if not os.path.isdir(package):
        sys.exit(f"missing {package}")
    target = os.path.join(LIB_DIR, "thoth")
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(LIB_DIR, exist_ok=True)
    shutil.copytree(package, target,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"  {target}")

    print("installing the Harness bar")
    source = os.path.join(args.repo, "apps", "harness")
    os.makedirs(HARNESS_DIR, exist_ok=True)
    # Moved to /usr/share/osiris/tools with the Osiris tools; an older
    # install still has them here.
    for name in MOVED_TO_TOOLS:
        path = os.path.join(HARNESS_DIR, name)
        if os.path.exists(path):
            os.remove(path)
    for name in sorted(os.listdir(source)):
        if name.endswith(".py"):
            shutil.copy(os.path.join(source, name), os.path.join(HARNESS_DIR, name))
    skins = os.path.join(HARNESS_DIR, "skins")
    shutil.rmtree(skins, ignore_errors=True)
    shutil.copytree(os.path.join(source, "skins"), skins)
    print(f"  {skins}")
    write(LAUNCHER_PATH, LAUNCHER, 0o755)
    write("/usr/share/dbus-1/services/dev.osiris.Harness.service", SERVICE)
    write("/etc/xdg/autostart/osiris-harness.desktop", AUTOSTART)
    for name, kind in ((DRAWER_EXTENSION, "extensions"), (PANEL_BUTTON, "applets")):
        target = f"/usr/share/cinnamon/{kind}/{name}"
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(os.path.join(args.repo, "apps", "harness", name), target)
        print(f"  {target}")
    icons = "/usr/share/icons/hicolor/scalable/apps"
    os.makedirs(icons, exist_ok=True)
    logos = os.path.join(source, "logos")
    for name in sorted(os.listdir(logos)):
        if name.endswith(".svg"):
            shutil.copy(os.path.join(logos, name), os.path.join(icons, name))
    shutil.copy(os.path.join(logos, "NOTICE"), os.path.join(HARNESS_DIR, "LOGOS-NOTICE"))
    run_quietly = ["gtk-update-icon-cache", "-q", "-f", "-t", "/usr/share/icons/hicolor"]
    subprocess.run(run_quietly, check=False)
    print(f"  logos -> {icons}")
    install_admin_scripts()
    print("HARNESS_INSTALLED")


if __name__ == "__main__":
    main()
