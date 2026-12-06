# Migration acceptance — 2026-12-06

- `python3 tests/check-layout.py`: PASS. Both C and assembly select the same
  per-platform stack setting (AS3000 1024; Neo 2048), C ABI assertions compile,
  a rejected patch preserves an existing build tree, and upstream stays clean.
- `python3 tests/as3000/check.py`: PASS cold boot, all recovery rejection cases,
  native manual recovery, shell/fork/exec/wait, root reads and EROFS, and editor
  keys/scrolling/save refusal/return to shell.
- `python3 tests/neo/check.py`: PASS 50 exact LCD/cursor states; all four font
  modes and boot options; fallback boot; metadata/validator/kernel/config
  rejection; native password bypass with hung validators. Entire private flash
  remains unchanged in every run.
- `python3 tests/as3000/usb_recovery.py`: PASS genuine SmallROM USB
  enumeration as 081e:bd01 and Manager 0220 handshake, with unchanged flash.
  This localhost-socket test was run outside the socket-restricted sandbox.
- `python3 tests/as3000/check-launch.py`: PASS exact stable interactive prompt
  without injected input.

- `make neo` and the migrated Neo boot check: PASS image build and exact
  stable shell prompt using the new launcher.

- A fresh local clone with its pinned submodule initialized from the local
  object cache passes both source preparations, ABI/stack checks, and patch
  rejection checks; its worktree and submodule remain clean. This checks the
  checkout without relying on existing build outputs, not public hosting
  availability.

Tests use fresh private media and remove raw captures/logs by default. Compiler:
existing original-68000 ELF GCC 12.2 installation. MAME binaries and original
firmware inputs remain external workspace dependencies, not repository assets.
These results do not qualify physical installation, flash programming, battery
behaviour or power-loss safety. Persistent storage is still read-only.

## Published tiny-font capture — 2026-12-06

`python3 docs/capture-neo-tiny.py`: PASS three native MAME states (tiny-font
boot, editor, and native-key edits), exact independent LCD/text/cursor checks,
three equal cursor-free RAM samples with API return/restoration, rendered/LCD
parity and every screenshot pixel. Published PNG/GIF pixels round-trip exactly
at 4x nearest-neighbour scale; all private flash remains unchanged. Only the
requested documentation assets are retained. `make check` passes both ports
after the documentation addition.

## Firmware-free CI build — 2026-12-06

Both `src/ci-build.py` targets compile and construct checked/extracted FUZIX
root filesystems with `ALPHASMART_WORKSPACE` pointing to an empty directory.
The artifact staging list excludes flash images, vendor firmware, sessions and
toolchains. CI runs only build/layout/filesystem checks; full `make check`
continues to pass locally with separately supplied firmware and MAME.

## Distributable ROM artifacts — 2026-12-06

Both default image builders now produce `fuzix.rom` plus `rom.json` without
opening vendor packages. AS3000 covers `420000..500000` (917,504 bytes); Neo
covers `420000..600000` (1,966,080 bytes). Compatibility records are generated
locally. Private fixtures prepend the unchanged 128 KiB recovery prefix to
that exact public payload only when starting an emulator session.

PASS `make check` with the new records, including all AS3000 boot/recovery/
shell/editor checks and Neo's 50 LCD/cursor states, font boot options and
recovery cases. `tests/check-rom.py` independently checks address bounds,
record opcodes/identity/version, payload region hashes, erased gaps, exact
synthetic-prefix preservation, corrupt-ROM rejection and wrong-target
rejection. The AS3000 launcher and native SmallROM USB handshake also pass.

Both `src/ci-build.py` targets pass with an empty `ALPHASMART_WORKSPACE`.
Artifact ROM hashes match both manifests; the staging allowlist excludes any
complete flash fixture and all vendor prefix bytes. The ROM is not a whole-
chip image, a vendor updater package, or a hardware-qualified installer.
