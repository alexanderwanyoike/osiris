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

| Word | Meaning | Avoid |
|---|---|---|
| **Thoth** | The agentic development environment built into Osiris: the Conversations, the Canvas, the permissions, the tools and what it builds, around an agent loop it rents from the Engine. The person sees it called **Osiris**. Older code and paths call it the Harness. | Harness (the old name), assistant, agent, copilot |
| **Engine** | What Thoth rents for model access and the agent loop; opencode first (ADR 0015). | backend |
| **Provider** | A company whose models the Engine reaches with the person's own account, such as ChatGPT. | subscription, backend |
| **Media provider** | A service that makes pictures on the person's own key, apart from the Engine. FAL first. | |
| **Image model** | A model a Media provider offers, read from its live catalog. | |
| **Default model** / **Fallback model** | The model used unless told otherwise, and the one used when it cannot answer. | |
| **Usage** | How much of a Provider's allowance is spent and when it resets. | quota, credits |
| **Entry point** | A place that opens Thoth with what the person is looking at attached: a key, the panel button, a file, the terminal. | trigger |
| **Compact** / **Expanded** | Thoth's one surface when narrow (the Conversation alone) and when wide (Conversations, the Conversation and the Canvas). | bar, drawer, panel (Cinnamon's word) |
| **Canvas** | The part of Expanded that shows whatever a Conversation is making or looking at. | artifact, preview pane |
| **Conversation** | A run of questions and answers, held by the Engine as one of its sessions. | session (the Engine's word), thread, chat |
| **Project** | A folder the person works in, or its git root, as the Engine defines it. Its instructions are its AGENTS.md. | workspace |
| **Action tier** | How far an Osiris tool reaches: a look, or an undoable change. A hint; the Permission rules decide. | permission level |
| **Permission rules** | The Engine's rules that allow, ask about or deny each action. The last match wins. | policy |
| **Auto mode** | The person's choice to allow whatever the Permission rules ask about. Shown as **Allow everything**. Deny rules and sudo still hold. | yolo |
| **Admin password card** | Where Thoth asks for the administrator password when a command uses sudo. | sudo prompt |
| **Form card** | Where Thoth asks the person what the model needs to know before it goes on. | question card |
| **Thoth log** | The kept record of everything sent to a model and every action taken. What the Osiris tools do is kept in their own record and read as part of it. | history (for this), audit trail |
| **Thoth memory** | What Thoth has learned about the person, as lines they can edit. | profile |
| **Program** | Anything Thoth builds for the person to keep, installed and shared as one thing: an app, a script, a command, a website, a new tool. | app (for all of these), plugin |
| **Program manifest** | What a Program is, what it may touch and how it runs, read before install. | metadata |
| **Skill** | Instructions for how Thoth goes about a kind of task. Not a Program. | prompt |
| **Reviewer** | The Engine subagent that reviews a change to a Program before it is called done: read-only, answers pass, partial or fail. | checker |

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

### Thoth

- There is one Thoth, on one Engine at a time. Every Entry point opens it with
  one history and one set of permissions.
- It acts only when asked and watches nothing. Nothing reaches a model that the
  person cannot see first.
- A look just happens, an undoable change happens without asking, and anything
  else asks first. It never empties or bypasses the Trash.
- A Conversation belongs to at most one Project, taken from the Entry point that
  opened it or from the person's choice before the first message. One with none
  takes the Project of the first Program it creates or changes.
- Only the person starts a new Conversation or resizes Thoth. Expanded, it
  covers the dock like any window, and the dock hides until the pointer reaches
  it.
- The Canvas shows code for reading; editing happens in the code editor Osiris
  ships (ADR 0016).
- Deleting a Conversation erases it from the Engine, the Thoth log and the
  Osiris tools' record, and asks first. What it did stays done.
- The admin password goes to sudo only: never to a model, the log or a file.
  Every command asks again.
- The Default and Fallback models are settings, never code. Thoth falls
  back only when the default cannot answer, and says so. The Provider, model and
  Usage in play are always visible, and the Thoth log records which model
  answered each request. Usage is shown as the Provider reports it, never
  estimated; a limit it does not report is shown once hit, until it lifts.
- Everything that shapes Thoth (instructions, Thoth memory, permissions,
  models, Entry points) is plain text the person can read and edit. Thoth
  asks first before changing any of it.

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
