# mrsteam-steamlinx-bypass

Local control of **Mr. Steam** steam generators from **Home Assistant**, with no cloud, no app and no SteamLinx hardware.

Mr. Steam's SteamLinx module (the generator-side "module A") talks to the generator's control board over a plain **I2C** bus. This project documents that bus and replaces module A with an **ESP32 running ESPHome**.

**What works (bench-tested):** ON, OFF, and temperature setpoint (80 to 120 F).
**What does not work yet:** reading state back from the board (see [Limitations](#limitations-and-open-questions)).

## Safety and scope

- Steam generators run on 208/240 V and heat water. Nothing here requires touching mains. **I never connected line voltage to the generator during this work.**
- To power the control board on the bench, I fed it from a plug-in **24 VAC** transformer in place of the generator's internal transformer (secondary leads disconnected at the transformer end), with **no 240 V connected**. The heater never ran, and **real steam output is untested**. Heater, water-level and fault behavior under load are untested.
- I listened first (capture, decode), then transmitted only frames that I had already seen on the bus.
- This is a hobby reverse-engineering project for personal interoperability. It is not endorsed by Mr. Steam, may void warranties, and you do this at your own risk. Keep the generator's own safety cutoffs (60 minute run limit) in place.
- Tested on one board revision only: liquid level control board **PN 104724** (MSSUPER-class generator, SteamLinx module, iTempo control). Other models and revisions may differ.

## Hardware

- Mr. Steam generator with SteamLinx module A and an iTempo control
- Adafruit ESP32 Feather V2 (product 5900) and Terminal Block FeatherWing (product 2926)
- 4-channel BSS138 bidirectional I2C level shifter (the bus is 5 V; the ESP32 is 3.3 V only)
- Optional: logic analyzer (I used a Saleae Logic 8), DS18B20 probe and 4.7k resistor for room temperature

## The bus

The SteamLinx connector on the control board is a 4-pin header labeled **J10 "I2C"**. (J12 is a second, similar header; I used the one module A was plugged into.)

| J10 pin | Function |
|---|---|
| 1 | 5 V |
| 2 | SCL |
| 3 | GND |
| 4 | SDA |

Pin 1 is the end farthest from the "J10 I2C" silkscreen text; pin 4 is nearest it. Verify with a meter before connecting anything: with the board powered, pins 1, 2 and 4 should each read about 4.9 V above pin 3.

- Module A is the I2C **controller**; the board is the target at **address 0x17**. With A unplugged, the bus is silent.
- The board has pull-ups to 5 V, so idle SDA and SCL read 5 V even with A unplugged.
- The clock runs at about **19 kHz** (measured), much slower than standard I2C. The ESP32 is set to match.

## Wiring the ESP32

Use a BSS138 level shifter between the board (high side, 5 V) and the Feather (low side, 3.3 V). Module A stays unplugged.

| Shifter | Connects to |
|---|---|
| HV | J10 pin 1 (5 V) |
| GND (HV row) | J10 pin 3 (GND) |
| HV1 | J10 pin 4 (SDA) |
| HV2 | J10 pin 2 (SCL) |
| LV | Feather 3V |
| GND (LV row) | Feather GND |
| LV1 | Feather SDA (GPIO22) |
| LV2 | Feather SCL (GPIO20) |

Never connect the board's 5 V to anything on the Feather side. Leave HV3, HV4, LV3 and LV4 unconnected.

## Protocol summary

Every command is one I2C write to address 0x17, followed by a 2-byte read that returns `00 00`.

| Part | Bytes |
|---|---|
| Header | `17 0D 00 00 00 17 09 00 00 00 00 00` |
| Length | 1 byte: number of payload bytes |
| Payload | command data |
| Checksum | 1 byte: XOR of every earlier byte in the frame |

| Action | Payload | Example full frame |
|---|---|---|
| ON | `46 03 03 01 00 01` | `17 0D 00 00 00 17 09 00 00 00 00 00 06 46 03 03 01 00 01 44` |
| OFF | `46 03 03 01 00 00` | `17 0D 00 00 00 17 09 00 00 00 00 00 06 46 03 03 01 00 00 45` |
| Set temperature | `46 03 03 01 08 HH LL` | 100 F: `17 0D 00 00 00 17 09 00 00 00 00 00 07 46 03 03 01 08 02 A8 E6` |

Temperature value `HHLL` = `(F - 32) * 10`, high byte first: 80 F = `01 E0` (checksum AD), 100 F = `02 A8` (E6), 115 F = `03 3E` (71).

Details, including the status frames, are in [docs/protocol.md](docs/protocol.md).

## ESPHome

The config is in [esphome/steam-bridge.yaml](esphome/steam-bridge.yaml). Replace the placeholder secrets with your own. It exposes Home Assistant entities **Steam ON**, **Steam OFF**, **Steam Setpoint F** and **Steam OFF failed**. ON and setpoint retry up to 3 times and OFF up to 5, because the first transaction after the board has been idle can time out (`I2C hardware timeout`, err=2). If all OFF tries fail, the **Steam OFF failed** indicator turns on, which is a good thing to attach a phone notification to.

Notes:

- Send the setpoint after each ON. The iTempo's own memory feature does not apply to commands from the ESP32.
- There is no Feather-side auto-off timer in this config. Use Home Assistant to send OFF for your session length; the generator's own 60 minute cutoff is the backstop.
- For room temperature, a DS18B20 on GPIO27 with a 4.7k pull-up to 3V works with ESPHome's `one_wire` and `dallas_temp` components (see the config comments).

## How the bus was captured

See [docs/capture-howto.md](docs/capture-howto.md). A small decoder for raw Logic 2 CSV exports is in [tools/decode_i2c.py](tools/decode_i2c.py).

## Limitations and open questions

- **No state readback.** Reads from the board always return `00 00`. The status frames (running state, temperature, faults) are written by module A, and I do not yet know where A gets them. Home Assistant state is therefore "what was last commanded".
- **Not tested with real steam.** The bench had no 240 V and no water. I do not know whether the board needs A's periodic status frames while actually heating.
- **Occasional first-command timeout** after idle; the retries handle it.
- iTempo PAUSE and other app features are not captured.
- Only one board revision was tested.

If you have a different Mr. Steam model or board revision, a capture of J10 (idle, ON, OFF and a few setpoints) would help. Issues and pull requests are welcome.

*The capture, decoding and config were worked out with an AI assistant (Claude), and every command listed was verified on real hardware.*

## License

MIT, see [LICENSE](LICENSE). The safety notes above still apply: this is provided as is, with no warranty.
