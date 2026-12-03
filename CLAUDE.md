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

## Other
- Version `X.Y.Z`; only Z goes up without asking, Y / X only with the user's approval.
- `ipe\` (portable ipecmd, Microchip files) and `settings.json` are never committed.
- Writing to a board needs the user's approval each time; read the board ID first.
- README keeps "Last update", the version and a History row (date DD.MM.YYYY).
