# AS3000 3.01 SmallROM recovery contract

Scope: the two original package hashes enforced in `src/fixtures.py`, not every
AS3000 revision. SmallROM SHA-256:
`479adbe2f873da053046a749f95d2c86eeada23df442237a613b09e9780fd874`.
System package SHA-256:
`732dca63399d883071ce41cc07ad352fa19c506b7b8c307ace16d5c53e6f8708`.
Static disassembly and disposable emulator execution; no physical recovery or
erase/program qualification. All addresses are CPU-visible.

## Reset and automatic admission

The package's initial SP is `0003FFF0`, initial PC `0040042A`. At `40042A`
SmallROM masks interrupts and initializes the EZ328's peripheral/chip-select
state. At `40051E` it masks/clears interrupt state, selects stack `3FFF0`,
clears A6, and jumps to `400A90`.

`400A90` initializes the display/keyboard, checks the native manual-recovery
chord/password, and otherwise calls the admission routine at `400AD2`:

1. Read the **16-bit big-endian version at `4FFFC4`**.
2. Compare the NUL-terminated name at `4FFFC6` against the SmallROM string at
   `4037C8`: `System 3` followed by ten spaces. Both strings must terminate
   together; a matching prefix is insufficient.
3. Require version **strictly greater than `0300`** (`BLS` rejects `0300`).
   The supplied `0301` passes.
4. Execute an ordinary `JSR 4FFFA2`. The low byte of D0 is the validity result.
   SmallROM itself does not compute a whole-main-ROM checksum here. The stock
   target `4C332E` compares the trailer's name against the secondary system
   identity at `407BD8`; it does not independently hash the kernel.
5. On false, initialize the recovery connection state and call `402120`.
   On true, `400BD8` executes `JSR 4FFF98`. This is not a reset-vector fetch.
   A replacement must take ownership of its stack, vectors, data initialization,
   interrupt masks, A5, and hardware rather than inherit proprietary OS state.

The validator must obey the 68K calling convention, return, and avoid dependence
on uninitialized kernel data/A5. In the experiment it computes CRC32 over the
exact kernel text/constants/data-load image and returns 0 or 1. Low-memory
markers are explicit test telemetry. They are not an alternate boot path.

The new image supplies its own entry stubs at `4FFF80`, `4FFF92`, and
`4FFF98`, and a validator jump at `4FFFA2`. No old executable jump into the
replaced main ROM is retained. The fixed version/name metadata remains
compatible. The validator and trailer are allocated outside the storage region.

## Manual bypass of broken main firmware

The four key codes checked at `400B12` are `6E 60 62 73`. In the independently
maintained AS3000 emulator matrix these are:

* Right Shift: column 14, mask `40`.
* Comma: column 0, mask `40`.
* Period: column 2, mask `40`.
* Slash: column 3, mask `80`.

Hold them through reset. The native firmware displays
`Enter Small ROM Password:`. Release the chord, then enter the five physical
keys encoded at `4036E6`: `3A 3D 7F 30 3A`, corresponding to **ernie** in that
matrix. Each key is sampled between releases, without Return. The routine at
`400B5A` accumulates correctness across all five positions and shows stars.
Successful entry calls the updater before the main identity/version/validator
gate. Failed password entry continues to the normal admission path.

The test uses the actual matrix fields, DDRAM prompt/stars, and the native
any-key wait's stack return address to order releases and presses. It does not
patch the password check, set registers, inject a successful return, or jump to
the updater. With `4FFFA2` deliberately changed to an infinite loop, the manual
path still reaches:

```text
Small ROM Updater:
Waiting for USB or AlphaHub connection.
```

It reaches that state without executing the replacement validator or kernel.
The USB-capable emulator then enumerates the real SmallROM device as
`081E:BD01` and completes Manager protocol negotiation (`0220`).

This is the recovery escape from a hanging validator or kernel. SmallROM does
not automatically time out or authenticate a hanging `JSR 4FFFA2`. Corrupt
executable validator bytes can hang or fault before normal fallback. Preserving
SmallROM alone must not be described as automatic recovery from arbitrary main
firmware corruption. The native chord must remain operable, and actual physical
reset/cable behavior remains a hardware qualification item.

## Recovery transport and update boundary

The updater loop is `402120`; it polls connection detection and UART and enters
the SmallROM USB stack at `400EBE` when the connection is detected. The packet
parser/handler at `402470` supports the Manager switch/reset handshake, a
checksummed 8-byte header, and staged RAM payloads. Local USB tests exercise
descriptors and protocol negotiation only.

Relevant binary-derived commands:

| Command | Handler | Contract observed in disassembly |
| --- | --- | --- |
| `00` | `40270A` | Return the 64-byte trailer metadata record with payload checksum |
| `02` | `40275A` | Start staging a declared byte count with a 16-bit additive payload checksum; reply `42`; receive path `402A7E` replies `43` or `8E` |
| `16` | `402600` | Reset destination-segment counters; reply `54` |
| `17` | `402614` | Register a destination and KiB-sized extent, with a four-segment limit; invoke native sector erase workers; reply `55` on completion |
| `0B` | `4027A4` | Consume staged bytes into registered destinations with native programming workers; reply `47` or `8C` |
| `07` | `402940` | Set the completed-system flag; reply `48` |
| `08` | `40292C` | Set restart/request flag; reply `52`; the surrounding transport state handles RAM reset/startup |
| `18` | `4025F4` | Reply `56`; it is not itself proof of a safe arbitrary writer or reboot |

The native workers use RAM at `0C1C` and the `DEADF00D` guard at `1C9A`.
The handler has firmware-specific segment and staging state, not a general
authenticated block-device API. These addresses are useful for reconstructing
an installer, not permission to call private workers without their preconditions.

The normal vendor system image occupies `4C0000..500000`, whereas the experiment
places the kernel at `420000`. Keeping the SmallROM fixed trailer is sufficient
for experimental boot, but **does not make the stock package layout the new
kernel layout**. A qualified installer must supply appropriate destination
segments, honor the fitted erase geometry, preserve the recovery prefix and
identity/configuration bytes, install/verify kernel and validator before the
admitting trailer, and account for interruption between those operations.
Restoring stock firmware can overwrite storage in the new layout; export is
required before conversion in either direction.

The current AS3000 emulator maps flash read-only and ignores guest programming
commands. Therefore reaching the updater and negotiating USB does not prove
successful erase/program/readback, power-loss recovery, or restoration of a
complete stock image. No deployable installer is included.

## Reproducing static evidence

Use GNU 68K objdump on the original SmallROM as a big-endian 68000 binary with
base `400000`, and on the main package's first segment with base `4C0000`.
The maintained `src/inspect.py` prints the exact gates, strings, key encodings,
dispatch mapping and package checks instead of retaining raw disassembly.
Dynamic cases are run by `tests/as3000/run.py` and `tests/as3000/usb_recovery.py` using fresh
private flash, RAM and configuration each time.

## Public ROM versus private fixture

The distributable AS3000 `fuzix.rom` starts at CPU `420000` and ends at `500000`;
it omits `400000..420000`. The companion manifest specifies that preservation
requirement and region checksums. The entry stubs, identity/version fields and
experimental label at `4FFF80` are generated locally, without copying a vendor
trailer. Private tests prepend the unchanged recovery prefix from the pinned
fixtures. The artifact is not an OS3KOS updater package or a hardware installer.
