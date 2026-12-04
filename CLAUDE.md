# PICkit4 Programmer - project rules

## Language: everything on GitHub is English (user decision 03.12.2026)
This repository is published on GitHub, so everything in it is English:
README and other documents, file and folder names, script output, commit
messages, tag and release texts, issue / PR texts. This overrides the
maintainer's general rule "documents, changelog, commit messages in Turkish" for this
repository only.

- Code identifiers and comments: English, ASCII (as everywhere).
- Screen texts: the `TEXTS` table in `pickit4_programmer.py` holds Turkish and
  English; add both together. The default language is English.
- Messages to the user in the chat stay Turkish.
- Examples in README, docs, help texts and comments are generic (user decision
  04.12.2026): placeholders such as `<MPLAB X folder>`, `vX.YY`, `<device>` or
  common parts (PIC16F1939 ...), never paths, folders, product names or project
  layouts taken from the author's computer or company.

## GitHub
- Remote: `git@github.com:bemelab/pickit4-programmer.git` (created 04.12.2026 private, made public the same day).
  Changing visibility asks for GitHub "Confirm access" (sudo mode); the user approves it.
  The local folder keeps its old name `pickit4-programlayici`.
- `gh` is not logged in on this computer; SSH works as `bemelab`. A new GitHub
  repository is created in the desktop app's built-in browser (github.com/new,
  signed in as `bemelab`), then pushed over SSH.
- Push after every commit.

## Other
- Version `X.Y.Z`; only Z goes up without asking, Y / X only with the user's approval.
- `ipe\` (portable ipecmd, Microchip files) and `settings.json` are never committed.
- Writing to a board needs the user's approval each time; read the board ID first.
- README keeps "Last update", the version and a History row (date DD.MM.YYYY).
