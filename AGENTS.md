# AlphaSmart FUZIX development

- Edit local `platforms/`, tooling, tests and conventional `patches/` files.
  Keep the pinned `upstream/fuzix` submodule clean; patched builds belong only
  in disposable `build/fuzix-*` trees.
- Each platform's `stack-size.h` is the sole platform stack-size definition.
  C and assembly must consume it. Run `make check-layout` after core changes.
- Run `make check` for both ports. Neo validation must remain local and
  deterministic: use `tests/neo/support/NeoLCD.lua`, the exact glyph reader and
  independent bitmap assertions. Never use screenshots/model inference as an
  oracle, infer obscured glyphs, or regenerate references from failing captures.
  Preserve cursor geometry, normal-API hide/return/sample/restore checks and
  three identical RAM samples. See `tests/neo/PROVENANCE.md`.
- Use new private flash/RAM for tests; never modify a user's saved session or
  original firmware packages. Do not commit firmware, generated images,
  toolchains, raw captures or logs. Summarize reproducible results briefly.
- Commit subjects are imperative and at most 50 characters; separate the body
  with a blank line and wrap it at 72 characters. Include relevant validation.
