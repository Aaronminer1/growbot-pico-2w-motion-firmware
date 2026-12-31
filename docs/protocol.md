# Q9 interfaces

Use the browser on the Pico or HTTP POST /command with a JSON body and Authorization header containing Bearer followed by a space and the device key. No SDK is needed. The page runs on port 80. Keep the LAN isolated.

| JSON example | Behavior |
| --- | --- |
| {"t":"status"} | Local mode, output enable, owner, pair, last result, widths, writes and relay state |
| {"t":"pose","lr":"85,95","seq":1} | Left and right angles, 0–180. Send regularly or the outputs release after 500 ms |
| {"t":"act","rid":5,"steps":[{"l":80,"r":100,"ms":400},{"l":90,"r":90,"ms":600}],"mode":"replace"} | Play one complete plan locally. Append adds to the current plan |
| {"t":"routine","rid":6,"name":"wiggle"} | Built-in 1.9 second gesture |
| {"t":"frame","us":[1500,1500,1500,1500,1500,1500,1500,1500,1500,1500,1500,1500,1500,1500,1500,1500]} | Local 16-channel frame, GP0–15 in order, 500 ms timeout |
| {"t":"stop","rid":7} | Cancel and release all channels |
| {"t":"play","sid":123,"count":160} | Local request to fetch a planned stream from the configured Pi |

Commands return a JSON acknowledgment. Check ok and error even for HTTP 200 responses. Sequenced poses echo seq and ts. Invalid framing can close the connection. Gesture chunks allow 64 frames, at most 3 seconds per frame and 15 seconds queued. The first cold pose snaps to the target. Motion ownership is per transport, not per browser tab. Use only one local controller at a time. Commands from the other transport receive busy while motion is active. Either can send stop. A late fresh command can start moving again.

The GrowBot adapter opens /d/gb-… on the saved project's relay. It handles hello, heartbeat, pose, act, routine, stop and basic wifi_status. It does not add a second Pi server to the website path. The 2-second buffer applies to streamed playback only. Ordinary website gestures are already complete records and begin immediately. The pin pair changes the two-channel commands only.

## Buffered replay

The optional sender must own the movement data. Configure peer with the Pi's Wi-Fi IPv4 address using q9.configure(peer="PI_ADDRESS",outputs=False), then reset. On that Pi, run the following from the repository root. Substitute the Pico IPv4 address. The example prompts for the key, checks simulation mode, and uses only the Python 3 standard library.

~~~sh
python3 examples/replay_test.py PICO_ADDRESS
~~~

The Pico requests playback from the configured peer on UDP 39853. The Pi replies to UDP 39854. The test omits five records, responds to requests and compares the ordered SHA-256 digest. The Pico waits for the first 100 consecutive steps or the whole shorter sequence, plus two seconds relative to the stream clock. The 512-slot window bounds memory. The Pi should retain at least 512 recent frames. A gap holds the prior output for up to 8 seconds and then aborts. Wi-Fi disconnection, a stalled network loop or stop can release earlier.

Wire format is big endian. Sessions use nonzero 16-bit IDs. Step counts are 1–65,535. A record contains a 2-byte session ID, a 2-byte zero-based step number, 16 packed 12-bit widths (24 bytes, most significant first), and a 4-byte CRC32 of those first 28 bytes. Send at 50 Hz. GO plus the session starts the transfer. RQ plus the session, 16-bit base and 32-bit mask requests missing steps. Bit zero selects the base. OK plus the session signals end of transfer. Confirm success from status.last.reason and the digest. This confirms software command processing only.
