# GrowBot Pico 2 W motion firmware · Q9

GrowBot can run from a phone and a Pico 2 W on a Waveshare direct-PWM board. No Raspberry Pi computer is required. We used two separate phones, a Galaxy S26 and a Galaxy S9+.

## Why we built Q9

We could see the servo hesitate during a repeating forward walk. Sometimes the movement stopped altogether. The phone was sending a new target every 40 milliseconds. When the next target arrived late, the body could hold an old position or release its outputs after the safety timeout.

One battery run made the problem clear. The phone received an echo for **every one of the 29,993 targets it sent**. The scope still recorded six interruptions spanning 8.34 seconds. A reply could arrive after the instant when the robot needed the command.

## What changed for the robot

Q9 lets the Pico keep time for a planned movement. In the buffered phone configuration, the phone sends numbered one-second blocks. The Pico builds up a reserve of movement, asks for missing blocks and ignores duplicate copies. It continues playing the positions it already has while the phone retries.

During a 2.253-second gap between phone replies, the Pico advanced 56 poses. That is the expected pace at 25 poses per second. If the reserve runs out or the connection stays lost, the bench receiver releases the outputs. Stop takes priority.

**The tradeoff is startup delay.** This approach suits a planned walk or gesture. Steering, balance corrections and stop need fresh input. The existing website can already send ordinary gestures to the UF2. The buffered result used the additional replay software described below.

[Download the UF2](https://raw.githubusercontent.com/Aaronminer1/growbot-pico-2w-motion-firmware/main/firmware/Bench-Q9.uf2) · [Checksum](firmware/SHA256SUMS) · [Command reference](docs/protocol.md) · [Build](docs/build.md) · [What was tested](docs/results.md)

## Findings and recommended integration

The Galaxy S9+ battery walk completed 30,000 poses using Q9 and the direct replay adapter. The scope found **zero sustained PWM interruptions**. Stock GrowBot via its relay had **six interruptions spanning 8.34 seconds** on battery. This comparison includes the transport, sender and firmware changes. The scope measured a signal on the companion channel. Mechanical position was unmeasured.

**[GrowBot integration proposal](docs/growbot.md)** covers the existing website interface, the recommended client change and the additional relay and receiver work required for replay. [Full report](docs/engineering-report.md) includes hardware, Wi-Fi, power and limitations.

[Download the recorded runs](evidence/README.md) · [What changed in Q9](docs/changes.md)

## Start here

- **Using the GrowBot website?** Follow the steps below. The existing relay supports ordinary gestures. No phone build or Pi required.
- **Reproducing the buffered walk?** Follow the [direct Android guide](bench/README.md). The 20-minute result used extra software on both ends. Flashing this image alone does not enable replay on the website.
- **Reviewing the results?** Read the [engineering report](docs/engineering-report.md), [changes](docs/changes.md) and [measurement tables](evidence/README.md).

This is an independent bench release for evaluation. Keep a physical power cutoff within reach. Use an isolated test network.

## Flash and connect to GrowBot

**Use your own 2.4 GHz Wi-Fi network.** The firmware contains no bench network name, password or preconfigured device key. Replace both placeholders below locally in the USB console. Do not paste credentials into GitHub, a shared log or the website. A reflash can preserve older files on your board. Explicitly set the network even if the board was previously configured.

Start with a spare Pico 2 W or a complete backup. Disconnect actuator power and leave servo horns free. Q9 starts in simulation on a fresh installation. A previous Q9 configuration survives a firmware update, so check the output mode every time. Existing boot.py still runs. This build replaces automatic main.py execution with Q9. It does not erase old scripts. Check boot.py before flashing.

1. Hold BOOTSEL while connecting USB. Copy **Bench-Q9.uf2** to the Pico boot volume. Do not copy the source folder. The board reboots.
2. Open the USB MicroPython REPL in Thonny or a serial terminal at 115200. Press Ctrl+C if Q9 is already running. Run the lines below. They configure simulation with the original GrowBot direct-wire GP4 and GP5 mapping. **For the Waveshare CH0/CH1 bench, change the pair to [0,1].** Confirm actual wiring before enabling any output. The profile does not drive an I2C servo expander.

~~~python
import q9, machine, q9_ws
print(q9_ws.ID)
print(q9.configure("YOUR_2.4_GHZ_SSID", "YOUR_WIFI_PASSWORD", pair=[4,5], growbot=True, outputs=False))
machine.reset()
~~~

Keep the printed key private. It authorizes the local interface. The USB console prints the local address after joining Wi-Fi. If your terminal disconnected on reset, reopen it or use the router client list. In the REPL, import network and print network.WLAN(network.STA_IF).ifconfig()[0] to retrieve the current address. Press Ctrl+D to restart Q9 after using Ctrl+C.

3. On a trusted, isolated LAN, open the printed http address on a phone. Enter the device key and choose **Connect**. Confirm **Simulation • outputs off**. The page should show the selected channels. A local test can run without a relay by setting growbot=False.
4. For the website, use the existing GrowBot attach flow with the printed gb- ID and the robot's normal pairing code. The local key is separate. Wait for the Q9 page to show **Relay online**. Trigger a pose, a gesture, then stop from the website. Confirm that the write count increases and the mode returns to idle in the local page. Try Wiggle on the local page. While it plays, the website should be unable to take over until stop or completion. Either side can stop. Please record the browser, board, pair, relay status, write count, and any error. Never share the key, passwords or raw device backup.
5. Check the controller status and confirm stop releases the outputs. Keep only one controller active.

The official [GrowBot tester](https://growbot.dev/tester/) drove both Waveshare servos over the live relay during the earlier browser work. A full phone brain session remains a separate check. The original body commands are supported. The optional GrowBot arm module, I2C expanders, calibration dance, Wi-Fi recovery portal and account management are outside this build.

## Enabling actuators

Only after testing the correct mapping in simulation, checking clearances and arranging an independent power cutoff, press Ctrl+C in USB and run the following. Disconnect power first. Enabling outputs persists until changed. All 16 GPIOs 0–15 must be dedicated to PWM when using a full frame or replay.

~~~python
import q9, machine
_ = q9.configure(outputs=True)
machine.reset()
~~~

Start with an unloaded servo and a small movement near center. Pulses are limited to 1,000–2,000 microseconds. Travel can differ from the original GrowBot calibration. Stop releases PWM, which can let a supported load fall. Network stop is not a hardware emergency stop. Use outputs=False and reset to return to simulation.

## Recovery and rollback

Use the current UF2. The first build disabled Ctrl+C during automatic startup. If that build is running, power down fully and use BOOTSEL to install the corrected image. The USB interrupt path was retested on the board.

Disconnect actuator power. Ctrl+C returns to the REPL. To disable Q9 startup, remove q9.json with os.remove("q9.json") and reset. This also deletes its key and any Wi-Fi credentials stored there. If USB is inaccessible, use BOOTSEL. Restore the original board-specific firmware and filesystem backup to roll back. Restoring a standard MicroPython image can start an existing main.py again. Keep actuator power off until the original configuration is checked.

## Privacy and scope

The local page and API use HTTP with a device key on a trusted network. HTTP does not encrypt the key. Replay uses UDP with source filtering, session IDs and CRC32, which do not authenticate a hostile sender. Do not expose these ports to the internet. The GrowBot link uses outbound WSS with certificate validation and depends on the existing relay for user authorization. Enabling it sends the device ID and presence to that service. The image contains the relay hostname and a public trust anchor. No personal credentials or device-specific keys are bundled.

See [component notices](notices/). The gesture engine is adapted from the supplied GrowBot project. This evaluation kit does not grant redistribution rights to third-party materials.
