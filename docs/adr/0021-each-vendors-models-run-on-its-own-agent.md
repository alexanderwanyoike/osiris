# 21. Each vendor's models run on that vendor's own agent

**Status:** Accepted. Amends 0015 and 0020.

## Context

ADR 0015 gave the **Harness** one **Engine**, opencode. People want to use the
Claude plan they already pay for. A Claude plan is not reachable through
opencode on Anthropic's terms. It is used through Claude Code, and Anthropic's
Agent SDK drives Claude Code from a program, with the person's own sign-in and
settings.

Anthropic's legal and compliance page does not let an app offer its own
claude.ai login or route requests through a person's plan credentials. It does
let a person sign in to the unmodified Claude Code program with their own plan.
Osiris drives that program as the person signed it in, and never holds their
credentials. The same pages say products built on the Agent SDK should use API
keys. That line is the known risk in this decision.

The Engine port already exists (`osiris/harness/engine.py`). A few opencode
action names had leaked past it into the Harness.

## Decision

A vendor's models run on that vendor's own agent, behind its own **Engine**
adapter. Today that is Claude Code, through the Python Agent SDK, for Claude
on a plan, and opencode for everything else, Claude through an API key
included. Each model and each **Provider** belongs to one Engine.

- A router in the Harness, not an Engine itself, holds the Engines and passes
  each call on. A new **Conversation** goes to the Engine of its model; every
  later call goes to the Engine of its Conversation. An account call goes to
  the Engine of the account's **Provider**.
- A Conversation runs on one Engine for its whole life. The model picker shows
  only models of that Engine.
- Osiris names the actions, such as read, edit, run a command, ask a question,
  use a skill, start a subagent and update the task list. Osiris's own tools
  keep their names. Each Engine adapter translates its tool names into these.
- An action Osiris cannot name asks. The Claude Code adapter checks every call
  before it runs, so this holds even where Claude Code's rules allow it.
  opencode raises only what its rules ask about, so its careful starting rules
  ask about anything they do not list. **Auto mode** answers these like any
  other.
- Claude Code is not bundled on the ISO, and Osiris does not ship the copy the
  Agent SDK carries inside it. The adapter points the SDK at the person's own
  `claude`. Claude Code is installed when the person asks, with Anthropic's own
  install script, fetched and then run as an argv array (ADR 0002). It signs in
  with its own sign-in (`claude auth login`) and keeps itself current. Osiris shows no
  sign-in of its own. A copy the person already has is used as it is, with its
  settings. Osiris never stores their tokens.
- Each Engine's own permission rules decide what asks (ADR 0020). Every request
  that asks reaches the Harness's approval card, unless Auto mode is on.
  Careful starting rules are written only for opencode; Claude Code's own
  defaults already ask before edits and commands.
- What the person sees never presents the Harness as Claude Code or as any Anthropic
  product, as Anthropic's branding rules for the Agent SDK require.

## Considered options

- **opencode for Claude too**: one adapter, but its Claude route needs an API
  key or a sign-in Anthropic does not allow for plans.
- **Bundling Claude Code on the ISO**: works from the first boot, but Osiris
  would ship and update a proprietary agent and its terms.
- **Calling Anthropic's API directly**: needs an API key and the person pays
  twice.
- **Gemini through Google's Antigravity agent** was looked at and left out.
  Google's FAQ says wrapping it in third-party apps is not supported on consumer
  plans, only a Google staff reply on GitHub says otherwise, and people report
  losing access to their accounts. It waits until Google publishes the rule.

## Consequences

- A second Engine adapter to keep working against Claude Code, which moves at
  its own pace.
- Moving a Conversation to another vendor's model means a new Conversation.
- A cross-Engine **Fallback model** is not built; failures say why instead.
- Osiris reads Anthropic's API-key line as aimed at products that handle a
  person's login, which Osiris does not. If Anthropic says otherwise, this decision is
  revisited for Claude.
