# Security policy

## Reporting a vulnerability

Please do not open a public issue. Report it privately on GitHub:
[Security → Report a vulnerability](https://github.com/MathOpenTools/ER2/security/advisories/new).
Only the maintainers see the report. Say what an attacker can do, and
give the smallest program or input that shows it, with the ER2, Python
and cypari2 versions (`er2 --version`).

You will get an answer within a week. A confirmed problem is fixed in a
release of its own, and the advisory is published with it, crediting you
unless you prefer otherwise.

## Supported versions

Only the latest release on [PyPI](https://pypi.org/project/er2/) gets
security fixes. Before 1.0 there are no maintenance branches; a fix may
change behaviour that is otherwise stable
([docs/STABILITY.md](docs/STABILITY.md), Exception).

## What ER2 trusts

ER2 runs the code it is given, as Python does: a `.er2` program, a
notebook cell or a Quarto document runs with your permissions. These are
not vulnerabilities, but they are worth knowing:

- **The user's GP files run as code.** ER2 reads every `*.gp` in
  `~/.config/er2/gp/` and in the directories of `ER2_GP_PATH` when PARI
  starts. Keep there only files you wrote or trust, and never add a
  directory others can write to; `ER2_NO_USER_GP=1` turns them off
  (README, "The `.gp` files run as code").
- **`pari.raw` is cypari2's PARI**, and `pari.raw("...")` runs any GP
  code, including the functions that read and write files or run
  commands (`read`, `write`, `system`, `extern`), which ER2's own `pari.`
  names leave out. Do not pass it text from someone you do not trust.
- **The OEIS client** (`er2.oeis`) downloads from oeis.org over HTTPS and
  only reads what it downloads; it never runs it.

A way around these, such as code that runs without being asked to, or a
`.gp` file read from a directory that is not listed above, is a
vulnerability: report it as above.
