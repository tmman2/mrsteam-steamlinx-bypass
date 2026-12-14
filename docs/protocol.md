# Protocol notes

All values are hex unless noted. Everything here comes from logic analyzer captures of module A talking to the control board (PN 104724) on header J10, plus replay tests from an ESP32.

## Transport

- I2C, 5 V, about 19 kHz clock, board is the target at address **0x17**; module A is the controller.
- A typical exchange is one write to 0x17 followed by a 2-byte read from 0x17. Reads returned `00 00` in all normal captures (one read right after power-up returned `04 04`, meaning not understood; the following command worked).

## Frame format

```
17 0D 00 00 00 17 09 00 00 00 00 00 | LEN | PAYLOAD (LEN bytes) | CHK
```

`CHK` is the XOR of every byte before it, including the leading `17`. Verified on every command and status frame captured.

The header swaps `0D` and `09` for the frames that module A writes on the other direction ("status" frames): `17 09 00 00 00 17 0D ...`. The meaning of those two node bytes is not known.

## Commands (module A to board)

| Action | LEN | Payload | CHK |
|---|---|---|---|
| ON | 06 | `46 03 03 01 00 01` | 44 |
| OFF | 06 | `46 03 03 01 00 00` | 45 |
| Setpoint 80 F | 07 | `46 03 03 01 08 01 E0` | AD |
| Setpoint 100 F | 07 | `46 03 03 01 08 02 A8` | E6 |
| Setpoint 115 F | 07 | `46 03 03 01 08 03 3E` | 71 |

Temperature encoding: value = `(F - 32) * 10` as 16-bit big endian. 110 F (the iTempo default) = 780 = `03 0C`.

A 1-byte hello-like pair also appears occasionally: payload `4A` (CHK 4E) followed by payload `00` in the opposite node order (CHK 05). Purpose unknown.

## Status frames (module A writes these every 1 to 2 s)

Frame lengths of 42 and 78 bytes (total, counting bytes after the I2C address). Indices below count from 0 at the first `17` after the address. These are **hypotheses from a handful of captures**, not confirmed:

| Byte(s) | Observation |
|---|---|
| 18 | `00` to `01` when a session starts (stays `01` through a fault); back to `00` when turned off |
| 27, 28 | Setpoint, same encoding as above |
| 33, 57 | `08` / `0C` while the generator is actually running; `00` when stopped (57 also shows `04` and `08` transitions) |
| 34 | `08` when the no-water (H2O) fault was active; cleared on restart |
| 40, 41 | `01 xx`, a temperature in the same encoding; `9A`/`A4` alternated (73 and 74 F) and rose to `AE`, `B8` when the iTempo's sensor was warmed by hand |
| 56 | `3C` (60 minutes) while a session is running |

The iTempo's own sensor appeared to read about 6 F above the room on the bench.

## Replay test results

Frames built as above and sent from the ESP32 (Feather V2, ESP-IDF, 19 kHz) with module A unplugged were ACKed and acted on by the board: ON starts the iTempo and generator, OFF stops them, setpoints appear on the iTempo display. The first command after an idle period sometimes returns an I2C hardware timeout; a retry succeeds.
