# 21. Each vendor's models run on that vendor's own agent

**Status:** Accepted. Amends 0015 and 0020.

## Context

ADR 0015 gave the **Harness** one **Engine**, opencode. People want to use the
Claude and Gemini plans they already pay for. Neither plan is reachable through
opencode on the vendor's terms:

- A Claude plan is used through Claude Code. Anthropic's Agent SDK drives
  Claude Code from a program, with the person's own sign-in and settings.
  Anthropic's legal and compliance page does not let an app offer its own
  claude.ai login or send requests with a person's plan on their behalf. It
  does let a person sign in to the unmodified Claude Code program with their
  own plan. Other desktop clients (T3 Code, MonoCode) reach Claude this way.
- A Gemini plan is used through Google's Antigravity agent, which speaks the
  Agent Client Protocol (ACP). Google allows this when the agent is unmodified,
  signs in natively, and one person is typing.

The Engine port already exists (`osiris/harness/engine.py`). A few opencode
action names had leaked past it into the Harness.

## Decision

Each vendor's models run on that vendor's own agent, each behind its own
**Engine** adapter: opencode for what it reaches, Claude Code through the
Python Agent SDK for Claude, Antigravity over ACP for Gemini.

- A router in the Harness, not an Engine itself, holds the Engines and passes
  each call on. A new **Conversation** goes to the Engine of its model; every
  later call goes to the Engine of its Conversation. An account call goes to
  the Engine of the account's **Provider**.
- A Conversation runs on one Engine for its whole life. The model picker shows
  only models of that Engine.
- Osiris names the actions (read, edit, list, find, search, fetch, search the
  web, run a command). Each Engine adapter translates its own tool names into
  them. An action it cannot name asks, even where its rules would allow it;
  **Auto mode** answers it like any other.
- Neither Claude Code nor Antigravity is bundled on the ISO. A vendor's agent
  is installed when the person asks, with that vendor's own installer, signed
  in with that vendor's own sign-in (`claude auth login`, the first run of
  `agy`), and kept current by that vendor. Osiris shows no sign-in of its own. A copy the person already has is
  used as it is, with its settings. Osiris never stores their tokens.
- Each Engine's own permission rules decide what asks (ADR 0020). Every request
  that asks reaches the Harness's approval card, unless Auto mode is on.
  Careful starting rules are written only for opencode. Claude Code's own
  defaults already ask before edits and commands; Antigravity's are settled
  with the Gemini design.
- What the person sees never presents Thoth as Claude Code or as any vendor's
  product, as Anthropic's branding rules for the Agent SDK require.

## Considered options

- **opencode for every vendor**: one adapter, but its Claude and Gemini routes
  use API keys or sign-ins the vendors do not allow for plans.
- **Bundling Claude Code and Antigravity on the ISO**: works offline from the
  first boot, but Osiris would ship and update two proprietary agents and their
  terms.
- **Calling the vendors' APIs directly**: needs API keys and the person pays
  twice.

## Consequences

- Three Engine adapters to keep working against three upstreams, each moving
  at its own pace.
- Moving a Conversation to another vendor's model means a new Conversation.
- A cross-Engine **Fallback model** is not built; failures say why instead.
- Anthropic's pages also say products built on the Agent SDK should use API
  keys. Osiris reads that as aimed at products that handle a person's login,
  which Osiris does not. If Anthropic says otherwise, the Claude Engine falls
  back to an API key the person enters.
