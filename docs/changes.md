# Changes in the bench release

| Layer | Implementation and rationale |
|---|---|
| Base | MicroPython 1.29.0, Pico 2 W Arm target. The [build notes](build.md) pin source revisions, toolchain steps and patches. The corrected startup permits Ctrl+C for configuration and recovery. |
| Radio and IP stack | [CYW43 driver changes](../patches/cyw43.patch) and [MicroPython changes](../patches/micropython.patch) instrument transmit credit waits, receive handling and queue behavior. They preserve real credit accounting. Radio and network gaps still occur. These are host driver changes. There is no replacement for the radio vendor's internal firmware. |
| Motion | [Runtime](../src/q9.py) handles networking and dispatch. A worker owns [motion](../src/q9_motion.py), bounds commands, drives 50 Hz PWM and releases stale live poses. A separate CPU core reduces coupling to network servicing. MicroPython still shares runtime resources. |
| Compatibility | [WebSocket client](../src/q9_ws.py) handles the existing body protocol. The built-in page and local API use the same owner. Stop is accepted across transports. Commands from another owner can return busy. |
| Calibration | Stock GP4/GP5 and 500–2,500 microseconds changed to configurable channels and 1,000–2,000 microseconds. Identical angles can yield different travel. |
| Binary playback | The Pi path uses packed 16-channel records, a two-second startup buffer, bounded replay window, missing-record requests and digest checking. See [wire format](protocol.md). |
| Android research path | A RAM-only receiver handles one-second gesture blocks and a phone service supplies pacing and retries. This separate protocol produced the reported Q9 phone walk results. |

The release keeps the exact tested UF2. All 3,536 payload blocks matched the board backup. The private filesystem, pairing information, credentials and development keys are excluded. The regulator experiment did not change the released image.
