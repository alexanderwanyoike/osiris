# Osiris glossary

The project's own words, and the few rules that hold them together. Use each
word as defined here in code, docs and commits. "Avoid" lists words that would
mean something else.

## Appearance

| Word | Meaning | Avoid |
|---|---|---|
| **Theme** | The desktop's colours and nothing else, a palette whose colours complement one another. | meta theme, colour scheme |
| **Skin** | The look apart from colour: the shapes of windows, panel, menus, dock and launcher, and the fonts, icons and cursor. | style, skin set |
| **Skinpack** | What a Skin is made from and shared as: its label, style sheets and pictures with named gaps for the Theme's colours, and its fonts, icons and cursor. Nothing in it runs. | skin file, preset |
| **Blank slate** | The Skinpack a new Skin starts from when none is close. Plain GTK in the Theme's colours, never worn. | empty Skin, base Skin |
| **Fixed colour** | A colour written into a Skin rather than taken from the Theme. | hard-coded colour |
| **Theme pair** | A light and a dark Theme made together from one idea, with a switch between them. | variant, mode |
| **Whole look** | A look asked for by name (a film, a place): a Theme pair, plus a Wallpaper for each half painted by an image model. A model never draws one itself; when the image model cannot paint, Osiris says why and the person decides. It leaves the Skin alone and takes no pictures from the web. | theme pack |
| **Theme intent** | What a Theme is asked to be: a seed colour or Wallpaper, a Harmony, light or dark, and a mood. | prompt, seeds |
| **Harmony** | The rule relating a Theme's colours: analogous, complementary, split-complementary, triadic or monochrome. | |
| **Shipped theme** / **User theme** | A Theme that comes with Osiris, whose colours always complement, or one someone made on the machine, helped towards complementing but not held to it. | custom theme |
| **Wallpaper** | The desktop background image, from the person, a model, or generated. | background (for the image) |
| **Generated wallpaper** | A Wallpaper made procedurally from a Theme's colours. | |
| **Boot screens** | The GRUB menu, the Plymouth splash and the login greeter. | boot theme |
| **System theme** | The one Theme the Boot screens use, chosen per machine. | |

## Thoth

**Thoth** is the agentic development environment built into Osiris. The person
sees it called **Osiris**; older code and paths call it the Harness. It lives in
its own repository, and its words (Engine, Conversation, Canvas, Thoth log and
the rest) and rules are in the
[Thoth glossary](https://github.com/alexanderwanyoike/thoth/blob/main/CONTEXT.md).

## Programs

| Word | Meaning | Avoid |
|---|---|---|
| **Program** | Anything Thoth builds for the person to keep, installed and shared as one thing: an app, a script, a command, a website, a new tool. | app (for all of these), plugin |
| **Program manifest** | What a Program is, what it may touch and how it runs, read before install. | metadata |

## Rules

### Appearance

- A Theme never carries shape and a Skin never carries colour, apart from its
  Fixed colours. Switching one keeps the other. The `ui` fields in today's theme
  manifests belong to Skins.
- A Skin is built from its Skinpack with the Theme's colours, again on every
  Theme switch (ADR 0019).
- A model never writes colours, only a Theme intent. Osiris's own rules derive
  the colours and guarantee Harmony and legibility; the person may then change
  any colour.
- A Theme made from a Wallpaper takes its colours from it. Changing an existing
  Theme's Wallpaper does not recolour it.
- Every Theme has a Generated wallpaper. Pictures from a Media provider are the
  person's files in `~/Pictures/Osiris`.
- An upgrade never overwrites a person's choices: their Theme, Skins,
  keybindings, dock and the files they edit. What Osiris keeps in a home is
  upgraded once, at the next login.
- A machine has one System theme, the first user's Theme by default, changed
  only by an administrator. The Boot screens take its colours, no Skin, and keep
  the Osiris mark.

### Programs

- A Program's source is its own Project in `~/Code`, in git, one atomic commit
  per change, with standard build files and an AGENTS.md. Only its Program
  manifest is Osiris's own (ADR 0017).
- Programs are written in Python, C or C++, Rust, Go or JavaScript, whose
  toolchains Osiris ships, unless the person asks for another language. They
  look like the rest of Osiris, following the Theme and Skin, unless the person
  asks otherwise.
- Installing asks first and shows the manifest. An installed Program is a copy
  of one commit; uninstalling keeps the source.
- A Program is shared as a single file. Putting anything online uses the
  person's own accounts and always asks first. Apart from its downloads and package
  repository, Osiris hosts nothing online. A machine may still answer the
  person's own devices on their home network.
