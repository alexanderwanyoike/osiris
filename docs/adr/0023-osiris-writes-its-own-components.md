# 23. Osiris writes its own components where they make it better

**Status:** Accepted. Supersedes 0005.

## Context

ADR 0005 said Osiris ships no GTK theme, no icon set and no desktop component
of its own. The cost it avoided was the time one maintainer needs to write a
component and keep it working against an upstream that moves.

That cost has changed. AI agents now write most of Osiris's code, under the
same tests, checks and reviews as any other change. A component of our own is
no longer a cost the project cannot carry.

The ceiling that ADR 0005 accepted has become the problem. Osiris cannot look
or work in a way that no packaged component allows, and its newest surfaces
(TV mode, a planned web OS, the Programs Thoth builds) are things no upstream ships.

Upstream also moves at human speed. GTK's contribution policy asks that
AI-assisted changes stay narrow, and gives them stricter review. Osiris cannot
depend on upstream changes to get what it needs.

## Decision

Osiris writes its own components when that gives the person a better
experience. This includes widgets, themes, frontends and a whole web OS. Using a
packaged component is a choice made for each feature, by what serves the
person best. It is not a rule.

A component of our own follows the house rules: tests first, ports and
adapters, and every check in CI.

ADR 0012 does not change. Anything that can erase a disk or leave a machine
unbootable stays with the tools Arch maintains.

## Consequences

Osiris carries more code of its own, and keeping it working is Osiris's job.

This record does not order a rewrite. The configuration that exists today
(the generated theme on adw-gtk3, Papirus's colour variants, Plank, rofi)
stays until a feature replaces it with something better.

Records that cite ADR 0005 (0013, 0014, 0016, 0022) explain past decisions.
They are not reasons to refuse a component now. ADR 0012 also cites 0005, but
it stands on its own and stays in force.
