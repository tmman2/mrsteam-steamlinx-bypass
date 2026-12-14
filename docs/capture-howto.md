# Capturing the bus

1. Power the control board from a 24 VAC plug-in transformer in place of the generator's internal transformer, with no line voltage connected. Module A stays plugged into J10, with the SteamLinx hub (module B) on your network.
2. Clip a logic analyzer to J10: ground to pin 3, SCL to pin 2, SDA to pin 4. Pin 1 is a flat 5 V line and can be left off. The Saleae Logic 8 handles 5 V inputs; check your analyzer's limits first.
3. Capture digital only, at 10 MS/s or more, for 30 seconds at a time. Press ON, set a few temperatures and OFF in the SteamLinx app, and note the times.
4. In Logic 2, the built-in I2C analyzer decodes the bus once SDA and SCL are on the right channels (if you only see start and stop markers, swap them).
5. Export the raw digital CSV and run `tools/decode_i2c.py` on it to list every transaction.

Listen first. Only transmit frames you have already seen on the bus.
