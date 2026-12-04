# PICkit4 Programmer - notes for contributors and AI assistants

## Public repository
This is a public GitHub project for a general audience.

- Everything in the repository is English: README and other documents, file and
  folder names, script output, commit messages, tags and release texts.
- The same applies to local, git-ignored files: their names and contents
  (for example `ipe\SOURCE.txt`, caches, logs and files the program writes).
  Exceptions: the Turkish texts of the selectable Turkish language, user data
  such as paths and device names, and third-party files.
- Examples are generic: placeholders such as `<MPLAB X folder>`, `vX.YY`,
  `<device>`, or common parts (PIC16F1939, PIC18F45K22 ...). Do not mention
  the author's own products, projects, customers, computers or folder layouts.
- Defaults in the code are generic too. Personal setups (own device lists,
  own project file formats) go into the local, git-ignored `settings.json`
  (`known_parts`, `device_files`).

## Code
- Identifiers and comments: English, ASCII.
- Screen texts: the `TEXTS` table in `pickit4_programmer.py`, Turkish and English;
  add both together. Default language: English.
- Version `X.Y.Z`: Z goes up per change; Y / X only with the maintainer's approval.
- README keeps "Last update", the version and a History row (date DD.MM.YYYY).
- Never commit `ipe\` (Microchip files) or `settings.json`.

## Hardware
- Writing to a board needs the maintainer's approval each time; read the device ID first.

## GitHub
- Remote: `git@github.com:bemelab/pickit4-programmer.git` (public). Push after every commit.
- If the `gh` CLI is not authenticated, repository settings can be changed in the
  GitHub web UI; visibility changes ask for GitHub "Confirm access", which the
  maintainer approves.
