# AlphaSmart FUZIX

> **EXPERIMENTAL:** emulator-tested research ports. Hardware installation is
> unqualified, and persistent storage is currently read-only.

AS3000 and **2 MiB Neo** FUZIX ports. One integration repository
contains local platforms, patches, image tools and deterministic emulator tests.
The upstream FUZIX submodule is pinned and stays unmodified. Neo2's extra flash
is not assumed.

```sh
git submodule update --init --recursive
make as3000
make neo
make check
make launch-as3000
make launch-neo FONT=tiny
```

Launches use new private flash/RAM/config media and discard the session when
MAME closes. For a raw MAME command, use either launcher with
`--prepare-only NEW_DIRECTORY`. Builds need no vendor binaries and produce
`build/as3000/fuzix.rom` or `build/neo/fuzix.rom`, with a matching `rom.json`.
Only launches and emulator acceptance require the separately supplied packages.

## Distributable ROM format

The ROM contains our kernel, root filesystem, CRC validator and locally
generated SmallROM compatibility records. **It excludes the first 128 KiB**,
which must remain unchanged on the device, including its existing SmallROM.
No compatibility record or executable code is copied from a vendor template.

| Target | ROM load address | End (exclusive) | ROM length |
| --- | --- | --- | --- |
| AS3000 | `0x420000` | `0x500000` | 896 KiB |
| Neo (2 MiB flash) | `0x420000` | `0x600000` | 1,920 KiB |

`rom.json` identifies the target, CPU byte addresses, preserved range,
individual regions and SHA256 checksums. Bytes are **CPU big-endian order**,
not AS3000 emulator byte-swapped order. The ROM boots through the existing
SmallROM. It is a replacement-region image, **not a whole-chip image or a
vendor updater package**; no hardware-qualified installer is provided.
Do not erase or overwrite `0x400000..0x420000` when applying it.

For tests, the launcher composes that exact ROM with a privately supplied
recovery prefix in a new temporary session. Complete flash fixtures are never
part of the published artifact. The Neo emulator's 4 MiB aperture additionally
uses erased padding outside the 2 MiB target.

![Experimental Neo FUZIX running the tiny-font console and editor in MAME](docs/images/neo-tiny.gif)

*Experimental Neo port in MAME: 4×6 fixed-width font, 66 columns × 10 rows.
The animation shows boot, the `ue` editor, and native-key editing. Actual LCD
screenshots are enlarged exactly 4× without smoothing; selected states are
held for readability. [Still image](docs/images/neo-tiny.png).*

Regenerate these documentation captures with
`python3 docs/capture-neo-tiny.py`. It checks exact LCD RAM, cursor behaviour,
rendered pixels and screenshot pixels locally before publishing the assets.

## Dependencies

- Python 3.11+, GNU Make, host C/C++ tools and a shell supporting the upstream
  build scripts.
- An original-68000 `m68k-elf` GCC/binutils toolchain. Set `M68K_ELF_PREFIX`
  to its complete prefix, for example `/opt/m68k/bin/m68k-elf-`. Otherwise the
  scripts use the ignored `toolchain/install/bin/m68k-elf-` installation.
  `src/toolchain.py` retains the pinned GCC 12.2 bootstrap recipe; it currently
  also requires installed `m68k-linux-gnu` binutils. The AS3000 inspection/image
  scripts use those binutils as well. Do not substitute Linux-target GCC for
  the accepted ELF-target kernel compiler.
- For emulator acceptance only: Pillow, the existing AlphaSmart MAME builds,
  and private original firmware packages supplied separately. They are not
  needed to build or distribute the ROM and are not in Git.

By default `ALPHASMART_WORKSPACE` is the parent of this repository. Set it to
another workspace root if needed. Its expected external inputs for emulator launches/tests are:

```text
Ghidra/Alphasmart 3000/SmartApplets/{SMALLOS3KROM,OS3KROM}.OS3KOS
Ghidra/Alphasmart Neo/SmartApplets/{smallos3kneorom,os3kneorom}.os3kos
mame-usb/asma3k
mame/neodiag
mame/roms/                 # AS3000 LCD character ROM
```

Original package hashes are checked only when constructing private emulator
fixtures; public ROM construction does not open those packages. The local
workspace reuses an existing installed compiler through an ignored symlink;
clones should supply their own toolchain using the prefix above.

## Source and patch layout

```text
upstream/fuzix/    clean submodule, commit 776bfc942c0ce3f5b86e4c48848d154a60ff1cb6
platforms/as3000/  local AS3000 kernel platform
platforms/neo/     local Neo kernel platform
patches/series     ordered conventional patches against the pinned revision
src/              shared/AS3000 build, image and launch tools
neo/              Neo build, image, fonts and launch tools
tests/as3000/     boot, recovery, userspace, editor and optional USB acceptance
tests/neo/        boot/fonts/editor/recovery and local exact LCD/font readers
build/            ignored source trees, binaries and images
```

`src/prepare.py` checks that the submodule is clean and at the expected commit,
exports that commit into a temporary directory, checks/applies `patches/series`,
and copies local platform files into it. Only successful preparation replaces
`build/fuzix-as3000` or `build/fuzix-neo`. Source fingerprints retain build
caches until platform or patch inputs change. The two targets have separate
source and output trees; builds never modify the upstream submodule.

The first patch makes 68000 kernel block sizing configurable. Each platform's
**`stack-size.h` is the single definition of `CONFIG_STACKSIZE`**, included by
both `config.h` (C) and `kernel.def` (assembly). `UBLOCK_SIZE` is derived from
that macro. AS3000 selects 1024 bytes and Neo 2048 bytes. Fork copying, saved
exception-frame offsets and supervisor stack initialization follow the same
value. Compile-time ABI assertions check the resulting C block size.

Upstream changes are explicit patches, not Python text substitutions. To update
the dependency, change the submodule and preparation pin together, refresh the
patches against that revision, and run both suites. There is no dependency on
upstream accepting these ports.

## Using the Neo console

Use the standard FUZIX `mode` and `stty` commands:

| Command | Console |
| --- | --- |
| `mode -s 0` | 44×8, 6×8 font |
| `mode -s 1` | 52×9, 5×7 font |
| `mode -s 2` | 66×10, 4×6 font |
| `mode -s 3` | 22×4, doubled 6×8 font |

`stty rows 10 cols 66` also selects its matching mode. Changes clear the
console. `make launch-neo FONT=small` chooses the boot font. Open
`ue /etc/demo` after selecting a mode; the editor reads current dimensions
when it starts. Arrows move, Ctrl-Q quits, and Ctrl-W reports read-only storage.

## Tests and documentation

`make check` uses disposable media and bounded state predicates. Neo acceptance
reads controller RAM/flags and uses exact local glyph/pixel comparisons; no
screenshots or model inference act as the oracle. Its verified font fixture
and reader dependencies are included in this repository. Captures and logs
are removed by default; `tests/neo/check.py --output NEW_DIRECTORY` explicitly
retains a diagnostic run. The optional AS3000 USB recovery test is selected
with `tests/as3000/check.py --usb`.

- [AS3000 details](docs/as3000.md) and [recovery contract](RECOVERY.md).
- [Neo details and recovery](neo/README.md).
- [Test fixture provenance](tests/neo/PROVENANCE.md).
- [Licensing](LICENSE), with component notices retained; vendor firmware is a
  private input and is not included in this repository.

Migration acceptance is recorded in [VALIDATION.md](VALIDATION.md).

## GitHub Actions builds

[Experimental builds](https://github.com/betawise/alphasmart-fuzix/actions/workflows/build.yml)
runs on pushes to `master`, pull requests, and manual dispatch. It builds a
checksum-verified GCC 12.2 original-68000 ELF compiler once, caches it, then
builds AS3000 and Neo independently. The pinned FUZIX commit is fetched from
its archived GitHub mirror in CI; the submodule's canonical URL is unchanged.

Each downloadable **experimental** artifact contains `fuzix.rom`, `rom.json`,
the separate kernel/root filesystem, ELF/linker information, checksums,
licenses and the exact public source archives. It contains **no AlphaSmart
vendor firmware**. The ROM boots with the preserved device SmallROM, using
the address range above. Artifacts expire after 14 days. Toolchains
are cached for building, not uploaded as release artifacts or checked into Git.

CI checks patch isolation, C/assembly stack settings, compilation, root
filesystem construction/extraction, ROM boundaries, generated admission records
and prefix preservation with synthetic data. The emulator acceptance suites still run
locally with separately supplied firmware and MAME; a green Actions build does
not establish runtime or hardware qualification. No firmware secrets are needed.

To reproduce the firmware-free build locally:

```sh
python3 src/ci-build.py as3000
python3 src/ci-build.py neo
```
