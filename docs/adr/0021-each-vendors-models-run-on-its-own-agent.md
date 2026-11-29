# 21. Each vendor's models run on that vendor's own agent

**Status:** Accepted. Amends 0015.

## Context

ADR 0015 gave the **Harness** one **Engine**, opencode. People want to use the
Claude and Gemini plans they already pay for. Neither plan is reachable through
opencode on terms the vendor allows:

- A Claude plan is used through Claude Code. Anthropic's Agent SDK drives
  Claude Code from a program, with the person's own sign-in and settings.
- A Gemini plan is used through Google's Antigravity agent, which speaks the
  Agent Client Protocol (ACP). Google allows this when the agent is unmodified,
  signs in natively, and one person is typing.

The Engine port already exists (`osiris/harness/engine.py`). A few opencode
action names had leaked past it into the Harness.

## Decision

Each vendor's models run on that vendor's own agent, each behind its own
**Engine** adapter: opencode for what it reaches, Claude Code through the
Python Agent SDK for Claude, Antigravity over ACP for Gemini.

- The Harness still sees one Engine. A routing Engine holds the others and
  passes each call on: by model for a new **Conversation**, by Conversation
  after that. Accounts are routed the same way.
- A Conversation runs on one Engine for its whole life. The model picker shows
  only models of that Engine.
- Osiris names the actions (read, edit, list, find, search, fetch, search the
  web, run a command). Each Engine adapter translates its own tool names into
  them; an action it cannot name always asks.
- Nothing is bundled on the ISO. A vendor's agent is installed when the person
  asks, with that vendor's own installer, signed in with that vendor's own
  sign-in, and kept current by that vendor. A copy the person already has is
  used as it is, with its settings. Osiris never stores their tokens.
- Each Engine's own permission rules decide what asks (ADR 0020). Every request
  that asks reaches the Harness's approval card.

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
- Anthropic has not publicly said that a desktop app may drive Claude Code with
  a person's plan through the Agent SDK. That stays an open question on the
  Claude feature.
