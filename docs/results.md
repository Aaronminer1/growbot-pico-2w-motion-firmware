# Q9 bench record

Initial tests used a Pico 2 W Arm build with motor output disabled. A subsequent live test used two servos on Waveshare CH0 and CH1. The test controller was a Pi 5 over Wi-Fi.

| Check | Observation |
| --- | --- |
| UF2 flash and boot | Q9 identified on the Pico and loaded the frozen modules |
| Boot after configuration | A hardware reset restored the local page. The Pi read idle, simulation mode, all widths zero and zero output writes |
| Direct HTTP | Loaded the built-in page. A request without the key was rejected. Valid pose, frame, stop and wiggle commands were accepted |
| Bounds and timeout | A 999 microsecond frame was rejected. An unattended pose returned to idle |
| Replay | 160 scheduled steps at 50 Hz. The Pi omitted steps 24, 25, 87, 125 and 126. All five were requested and recovered. The digest matched with no playback holds |
| Relay transport | Pico certificate validation succeeded against the real relay. The WebSocket adapter received and verified the real HTTP 101 upgrade during development without sending a live robot hello |
| Controlled relay | The Pi substituted for the relay at the socket layer in a temporary RAM test. It verified the Q9 hello, pose echo, act, append, wiggle, busy replies in both directions and stop from either controller |
| Host tests | Five deterministic tests cover channel mapping, pose timeout, handoff, validation, out-of-order delivery, missing records, duplicates and underrun recovery |
| Build review | Patches applied to clean copies of the pinned files and matched the source used to build the image |

The HTTP test included responses taking over half a second. Use complete plans or buffered playback for timed motion. A browser request is not a guaranteed real-time control signal. Earlier ten-minute loaded runs were on Q8. Q9 has not undergone the same endurance test.

## Live GrowBot tester

The corrected UF2 allows USB Ctrl+C during frozen startup. BOOTSEL installation, USB interrupt, relay pairing and output release were verified on the device. In Chromium on the Pi, the [official tester](https://growbot.dev/tester/) paired through the real relay. In simulation the tester sent an acknowledged gesture. With temporary live outputs, the tester moved CH0 and CH1 independently, then sent a 760 ms wiggle and stop. The operator confirmed both servos moved and wiggled. The Pico reported idle and zero widths afterward. An earlier wider pose arrived before the deliberate slider tests. Its source was not established. Only connect one controller at a time and keep the pairing code private.

## Acceptance checklist for the receiving team

- [ ] Confirm hardware uses the direct PWM mapping and no peripheral conflicts.
- [ ] Pair through the actual website in simulation and check the normal attach workflow.
- [ ] Verify gestures, queued actions, stop, and a phone disconnect. Check the idle state on the local page.
- [ ] Try the local controller on the same image and confirm busy and stop behavior.
- [ ] Test the Pi replay example on an isolated LAN if using a movement server.
- [ ] Only after those checks, qualify one unloaded actuator at a time with an independent cutoff.

This is a test candidate. No phone-to-relay-to-physical-servo pass is claimed.
