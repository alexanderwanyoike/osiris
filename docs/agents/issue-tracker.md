# Issue tracker: GitHub

GitHub Issues on `alexanderwanyoike/osiris` hold what people using Osiris
report: bugs and ideas, filed through the forms in `.github/ISSUE_TEMPLATE/`.
Planned work is not filed here. It lives on the maintainer's planning board,
and GitHub holds the code and pull requests.

The to-prd, to-issues and triage skills do not apply to this repo: nothing
planned is published here, and there are no triage states.

## Handling a report

- **Read it**: `gh issue view <number> --comments`.
- **Ask for more**: comment with what is missing and add `needs-info`. Remove
  the label when the reporter answers.
- **Confirm it**: once it is reproduced and a fix is planned, add `confirmed`
  and one `area:` label (`gh label list` shows them).
- **Fix it**: the pull request says `Fixes #<number>`, so GitHub closes the
  issue when it is merged into `dev`, the default branch.
- **Take an idea**: when an idea will be built, put it on the planning board,
  then close the issue with a comment saying it is planned.
- **Decline it**: comment with the reason in product terms, add `wontfix` and
  close it.

## Osiris conventions

- **The repo is public and shown on YouTube.** Nothing from `.notes/` goes in
  an issue or a comment.
- **Use CONTEXT.md's words** in comments. No emojis.
