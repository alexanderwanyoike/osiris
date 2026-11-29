# 22. TV mode is Osiris's own big-screen menu

**Status:** Accepted. Amends 0005.

## Context

TV mode is a full-screen menu for a PC under the TV: games, emulators,
streaming services, apps and the Programs the Harness builds, driven from the sofa
with a controller, a keyboard or the phone.

ADR 0005 says Osiris writes no GTK theme, icon set or desktop component of its
own, because each is a permanent cost against a moving upstream. It was
written for the desktop. Read literally, it would make TV mode build on an
existing big-screen launcher.

That would put the menu's look and layout in someone else's format. TV mode is
the surface Osiris means to be rewritten by asking. What it shows is plain
data, and its frontends are real code in `~/Code` that the person or the
Harness can change. A launcher Osiris only configures cannot be that.

The word Skin already means something on the desktop. ADR 0019 makes a Skin a
Skinpack compiled with the Theme's colours, in which nothing runs.

## Decision

ADR 0005 covers the desktop. Osiris writes TV mode itself, as a web frontend
and a small backend.

- TV mode is a full-screen window on top of Cinnamon, which a machine set up
  for TV opens at login. It is not a session of its own, so ADR 0009 still holds.
- A **TV Skin** is a whole frontend, code that runs. It keeps the name Skin in
  TV mode's own context; ADR 0019's rule that nothing in a Skinpack runs is
  about desktop Skins.
- A TV Skin only asks the backend: what is on the machine, launch something, the
  Theme's colours. It never touches the system itself.
- Every TV Skin uses the same set of Theme colour names, so switching the
  Theme keeps the Skin and switching the Skin keeps the Theme.
- The Harness makes TV Skins when asked. Each one is the person's code in
  `~/Code`, so it is a **Program** (ADR 0017). A TV Skin from someone else
  needs that ADR's trust story; sharing them is not decided here.

## Consequences

Osiris now maintains a component of its own, the cost ADR 0005 exists to
avoid. It is kept small. The backend starts with three requests, and what
runs a game, an emulator or a stream stays the packaged tool's job.

The backend is the only way from a TV Skin to the system, so it is where TV
mode is tested and where its limits are enforced. A Skin can be rewritten
freely because it can do nothing the backend does not offer.

Skin means two things depending on where it is used. The glossary has to say
which once TV mode exists.
