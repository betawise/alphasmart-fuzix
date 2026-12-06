# AlphaSmart Neo FUZIX

Experimental emulator port, 2026-12-04. This target is the **Neo with 2 MiB
flash and 512 KiB SRAM**. Neo2's 4 MiB flash is not assumed. All source work
stays under `alphasmart-fuzix`; there is no hardware installer.

From the AlphaSmart workspace:

```sh
python3 alphasmart-fuzix/neo/launch.py
```

Choose the initial console font with `--font medium`, `small`, `tiny`, or
`large`. Each launch builds as needed and starts MAME on new temporary media.
Closing MAME discards that session. `--prepare-only NEW_DIRECTORY` prepares
private media and prints the complete raw MAME command.

## Console and editor

The graphical LCD is 264 by 64 pixels. The console uses fixed-width cells;
proportional fonts would require an application-specific layout rather than
ordinary terminal column addressing.

| Mode | Boot font | Cell | Console | Editor text rows |
| ---: | --- | --- | --- | ---: |
| 0 | medium | 6×8 | 44×8 | 7 |
| 1 | small | 5×7 | 52×9 | 8 |
| 2 | tiny | 4×6 | 66×10 | 9 |
| 3 | large | 12×16 | 22×4 | 3 |

Use the **unmodified upstream FUZIX commands**:

```sh
mode -s 1
stty
stty rows 10 cols 66
ue /etc/demo
```

`mode -s N` selects a font-backed display mode through `GFXIOC_SETMODE`.
`mode -i` reports the current mode; `mode -l` lists mode numbers. `stty` reports
TTY geometry through `TIOCGWINSZ`. Setting one of the four supported row/column
pairs through `TIOCSWINSZ` also selects its font. Unsupported geometry returns
`EINVAL`; it does not install fictitious dimensions. Pixel dimensions remain
264×64. A mode change clears text, resets the cursor, updates geometry, and
notifies the foreground process group with `SIGWINCH`.

Changes work at runtime; no reboot is required. There is no font hotkey while
editing. Select the font at the shell, then open `ue`; it queries the current
TTY geometry on startup. This editor has no live SIGWINCH redraw handler.
Its final row is reserved for messages. Type normally, use arrows/Backspace,
**Ctrl-Q** to quit, and **Ctrl-W** to attempt saving. The root is read-only;
the save error waits for any key, and unsaved edits remain in RAM until exit.

The image includes `/init`, `sh`, `echo`, `cat`, `ls`, `ue`, `mode`, and `stty`,
plus `/etc/demo` and `/etc/probe`. The console implements the small VT52 subset
needed by `ue`, not a complete ANSI terminal or curses implementation. ASCII
32–126 is supported; unsupported printable bytes display `?`. The cursor is a
steady underline, implemented by the kernel, rather than a vendor OS cursor.

## Memory and recovery

| CPU address range | Use |
| --- | --- |
| `400000..420000` | Preserved 128 KiB fixture prefix, including SmallROM and identity segment |
| `420000..440000` | Kernel XIP text/constants and initial RAM data |
| `440000..480000` | Vendor admission records/stubs and boot-font configuration |
| `480000..5E0000` | 1,408 KiB read-only FUZIX root |
| `5E0000..600000` | CRC validator and fallback trailer |

Allocation boundaries are multiples of 128 KiB. This conservative partitioning
is not identification or qualification of physical NOR erase geometry.
RAM vectors/diagnostics occupy `0000..2000`, kernel data begins at `2000`, and
the process allocator ends at `7C000`. The top 16 KiB is reserved for diagnostic
transcript/input, early stack and disposable capture scratch. User executables
load into RAM; only the kernel executes directly from flash. No MMU is required. The current kernel occupies **46,260 bytes of flash** and
**27,504 bytes of RAM** including alignment; 461 KiB is available to processes.
The eight 2 KiB ublocks include both per-process data and kernel stacks. A
checked-in shared-core patch in `../patches/` parameterizes the formerly
hard-coded 1 KiB assembly allocation, fork copy and exception-frame offsets;
AS3000 retains the 1 KiB default. The Neo C/assembly ABI is checked at build.

The immutable vendor **SmallROM**, not FUZIX, fixes these admission addresses:

| Path | Version/identity | Validator JSR | Main entry JSR |
| --- | --- | --- | --- |
| Primary | `44FFC4` / `44FFC6` | `46FFA2` | `46FF98` |
| Fallback | `5FFFC4` / `5FFFC6` | `5FFFA2` | `5FFF98` |

Primary version must be at least `0311`; fallback must be greater than `0300`.
Both identities must exactly match `System 3 Neo      ` followed by NUL.
The primary record and primary executable stubs are at different addresses.
These fixed locations contain JMP veneers; they do **not** require the kernel
or validator implementation to start there. The builder resolves the validator
entry from its linked ELF symbol, rather than assuming the first emitted C
function is its entry. The kernel currently has an explicit XIP link address
`420000`, also named by the veneers.

The validator conservatively preserves D1–D7/A0–A6 and returns its result in
D0. It checks CRC32 of the linked kernel and the 16-byte boot configuration at
`47FF00`. CRC detects corruption, not hostile modification or authentic
firmware. Root filesystem contents are not covered by this validator. Failing
both admission paths reaches the genuine SmallROM updater; keeping SmallROM
alone cannot make an arbitrary hanging validator safe.

The native pre-validation bypass is Right Shift + comma + period + slash at
reset, then the vendor password **ERNIE**. It is tested with both validator
stubs deliberately replaced by infinite loops. The test sends native matrix
keys and observes the real password scanner and updater polling loop. It does
not inject firmware returns, patch the CPU entry, or send flash-write commands.
USB recovery enumeration/transfer is not qualified by this Neo port's tests.

The public `build/neo/fuzix.rom` is a 1,920 KiB replacement-region image for
`420000..600000`; its `rom.json` records bounds, target and hashes. It contains
no vendor prefix. The three admission records are generated locally from the
protocol constants, including our own jump stubs and experimental label. No
vendor package is needed to build the ROM. It boots via the preserved SmallROM;
it is not a whole-chip image or a vendor updater package.

Original emulator fixtures are segmented update packages, not physical full-chip dumps.
The first 128 KiB is compared byte-for-byte with the assembled stock fixture.
The emulator currently exposes a 4 MiB aperture: the launcher pads the port's
private 2 MiB prefix-plus-ROM fixture with erased bytes solely for that emulator file format, and tests
require all 4 MiB to remain unchanged. No allocation depends on the upper half.

## Reproduction and evidence

Pinned FUZIX: `776bfc942c0ce3f5b86e4c48848d154a60ff1cb6`.
Local MAME source inspected: `53bcc26e4e5a6300a8742cffdc215290f3224a37`;
boot executable: `mame/neodiag`. The VZ register/timer model, Neo GPIO matrix,
LCD buses and segmented import were read from `mame/src/mame/skeleton/`.
The AS3000 flat 68000 scheduler, timer, read-only root, syscall and userspace
work are reused, with separate platform sources and `build/neo` artifacts.
Kernel builds use the installed original-68000 ELF toolchain, not Linux ABI GCC.
The pinned upstream checkout receives only the recorded `patches/series` core
adaptation and the separate platform copy.

Emulator-only firmware inputs under `Ghidra/Alphasmart Neo/SmartApplets`:

- `smallos3kneorom.os3kos`: SHA256 `6402c40878ba28747642ce474361b1596555b2a1f137db79c7ea8bb5b35a9523`.
- `os3kneorom.os3kos`: SHA256 `32fe55bb50c1b58326bd303f14973b8402ddf8bf6662b210e4d5e9f931c7e6c0`.

Font sources and their notices are retained in `fonts/`. The 6×8 source is the
public-domain BetaWise Terminal artwork, checked against the independent
canonical PNG by the local reader. The 5×7/4×6 sources are public-domain X11
Misc Fixed; the large font is exact 2× nearest-neighbour scaling of 6×8.

Build and run the complete Neo acceptance suite:

```sh
python3 alphasmart-fuzix/tests/neo/check.py
```

It uses temporary directories by default. `--no-build` reuses compiled binaries
and rebuilds the private image. `--boot-only --font tiny` selects a shorter
boot check; `--output NEW_DIRECTORY` retains a diagnostic run explicitly.
`tests/as3000/check.py` separately checks the AS3000 target after shared-core changes.

Acceptance uses native GPIO keys, non-mutating `NeoLCD.lua` RAM/state reads,
independent BDF rasterization and full 264×64 exact pixel assertions for every
font. Medium also uses the canonical `neo_reader.py` exact glyph decoder.
Cursor geometry and pixels are checked before hiding it through the normal
kernel `lcd_cursor` API. The harness observes the return, captures three equal
RAM/flag samples, restores the original mode, then restores guest registers
and scratch RAM. It captures only at the idle STOP boundary and restores the
instruction address, not MAME's prefetched PC. Diagnostic transcript counters
are reset between cases; no text-buffer or framebuffer bytes are edited.
Recovery acceptance separately checks control flow and UART state, and makes
no unsupported-font claim about the vendor updater screen. Raw test captures
and logs are disposable and are not archived.

Acceptance result (2026-12-04): **PASS** 50 native-key screen/cursor states,
including editor exit in all four fonts; separate Small/Tiny/Large boot options;
primary-record rejection with successful fallback; both-record rejection,
false validator, kernel/config CRC failures and native manual bypass of hung
validators. Every guest run leaves its entire private flash unchanged. The
interactive launcher build reaches the exact clean prompt with no injected
input. The AS3000 combined boot/recovery/shell/editor regression also passes
with its original 1 KiB ublocks after the shared-core adaptation.

Flash writing/translation, persistent saves, networking, hardware installation,
physical LCD/clock timing, battery/sleep/wake behaviour and full keyboard
repeat/debounce remain unqualified. The kernel relies on SmallROM's initial
chip-select/clock setup, but does not call the replaceable vendor System 3 OS.
