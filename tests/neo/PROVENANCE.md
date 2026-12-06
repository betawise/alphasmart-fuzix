# Local deterministic test dependencies

Copied from the local BetaWise tree at commit
`a0494c797a09fd88212c829ba57ee3ff765a9067`:

- `tests/mame/asneo/NeoLCD.lua` -> `support/NeoLCD.lua` (unchanged).
- `tests/mame/asneo/neo_reader.py` -> `support/neo_reader.py`; only the default
  font-fixture path changes to this repository's `fixtures/glyphs.png`.
- `fonts/fontgen.py` -> `support/fontgen.py` (unchanged).
- `tests/fonts/fixtures/glyphs.png` -> `fixtures/glyphs.png` (unchanged).

The fixture is independent of the target console renderer. Medium 6x8 uses
exact glyph decoding against it. Other sizes use independent BDF parsing and
full-display pixel assertions, including unused margins. Cursor geometry is
checked before normal-API hiding; three equal RAM samples and mode restoration
are required. No expected images are regenerated from guest captures.

The port's font sources and their public-domain notices are retained under
`neo/fonts` and `neo/LICENSE.md`. The original BetaWise repository is not a
runtime or test dependency.
