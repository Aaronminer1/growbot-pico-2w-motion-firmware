# Android replay bench appendix

This appendix documents the research setup. The [website integration](../docs/growbot.md) uses the existing GrowBot pairing flow. These tools are only for the separate Android direct route. The controller was a phone. A desktop staged the session and recorded measurements over USB. Motion packets went directly from the phone to the Pico.

## Components and provenance

- [replay.mjs](android/assets/replay.mjs) wraps the gesture lane of RelayBody. [lab.html](android/assets/lab.html) generates an open-loop forward stroke with left trim −10, right trim −2 and no swap.
- [Runner.java](android/Runner.java) hosts a local WebView in a foreground service, keeps the phone awake and exchanges UDP packets. The activity offers a stop button. The notification also provides stop.
- [receiver.py](receiver.py) is a one-session RAM overlay for the frozen Q9 modules. It temporarily disables the relay and normal commands. The bench uses CH0, CH1 and CH2 as a left-channel mirror. Keep CH2 unloaded. A held load can fall when PWM releases.
- The packaged harness generalizes the measured scripts with explicit arguments, configurable injection, a source check, idle exit, portable addresses and local signing. The completed physical runs used the original bench scripts. The public packaging was build-checked and exercised with host tests. It has not repeated the full hardware run. The recorded image itself is unchanged.

## Reproduction details

Use a trusted isolated network with client-to-client communication. No inbound Internet ports. The UDP session token travels in clear text. Session and packet numbers suppress stale data but do not protect against a hostile network. Use a private workstation. ADB launch arguments can be visible to local processes. This is a bench transport only.

1. Install the UF2 as in the [main guide](../README.md#flash-and-connect-to-growbot). Use your own Wi-Fi. Configure pair=[0,1], outputs=False, growbot=False and reboot. Leave the Pico on USB and wait for Wi-Fi connection. Close the serial terminal. Only the optional --live flag enables outputs in RAM.
2. Supply your local GrowBot versions of forward-basic.js, forward-walk.js, relay-transport.js and walk.json together in a separate directory. [Input hashes](android/growbot-inputs.sha256) identify the versions used. No third-party site bundle or developer signing key is included. Build with Python 3.10+, JDK 17 or later on PATH, Android SDK platform 34, platform-tools and build-tools 36.0.0. Set ANDROID_HOME to the SDK and put adb on PATH. The build creates an ignored local debug keystore. Do not use it for distribution.
3. From the repository root, replace the uppercase placeholders with your own values. PHONE_SERIAL identifies the authorized Android device. PHONE_WIFI_IP is its LAN IPv4 address. PICO_PORT is the serial port of the Pico. Use a current Android WebView, USB debugging and notification permission. A separate console can record Q9Walk output.

~~~sh
python -m pip install pyserial
python bench/android/build.py GROWBOT_INPUT_DIRECTORY
adb -s PHONE_SERIAL install -r bench/android/walk-debug.apk
adb -s PHONE_SERIAL logcat -v epoch Q9Walk:I "*:S"
~~~

The separate launcher command defaults to a ten-second simulation.

~~~sh
python bench/start.py --port PICO_PORT --adb PHONE_SERIAL --phone PHONE_WIFI_IP --inject
~~~

The 20-minute configuration used --seconds 1200 --inject --live. The short rail configuration used --seconds 180. A --battery run stages the receiver before requesting removal of Pico USB. The S9+ stays on USB. Only switch power with verified independent board power. Never connect a raw battery to Pico GPIO. Loss of board power erases the overlay.

Live mode is limited to unloaded, mechanically clear outputs with an independent physical cutoff. Disconnect actuator power during installation. Verify channel orientation and range. The 3 s lost-heartbeat release permits continued movement after network loss. Stop from the notification, activity or the following command. Cut actuator power if motion persists.

~~~sh
adb -s PHONE_SERIAL shell am startservice -n lab.q9.walk/.Runner -a STOP
~~~

The walk requires 25 positions per second and appends an 18-step neutral return at completion. Verify state done and the played count in telemetry. A sent command alone does not confirm execution. Each run needs a fresh session. Reset the Pico with servo power removed to resume its configured Q9 startup. No temporary profile is saved to its filesystem.

Host checks from the repository root use python -m unittest discover -s tests and node tests/adapter.mjs. They require no servos or network access.
