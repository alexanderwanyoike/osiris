"""~/.local/bin on every user's PATH.

LightDM starts the desktop session through the person's login shell, zsh on
Osiris, which reads /etc/zsh/zshenv; so do terminals and anything the session
starts, rofi included. systemd user services, Thoth's among them, read
environment.d instead. Both are system files, so a user who upgrades gets the
folder on PATH with no change to their own files. No package owns
/etc/zsh/zshenv, so Osiris writes all of it, on every upgrade: an edit made
there is lost.
"""

ZSHENV_PATH = "/etc/zsh/zshenv"

# typeset -U keeps each folder once, as nested shells read this file again.
ZSHENV = """# Written by Osiris: programs installed for one person are on their PATH.
typeset -U path PATH
path=("$HOME/.local/bin" $path)
"""

ENVIRONMENT_D = "/etc/environment.d/60-osiris-local-bin.conf"

ENVIRONMENT = "PATH=$HOME/.local/bin:$PATH\n"
