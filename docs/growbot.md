# Integrating Q9 into GrowBot

## What ships today

The [UF2](../firmware/Bench-Q9.uf2) includes the body, WebSocket relay client, local HTTP controls and a separate binary Pi playback protocol. Use the [flash and pairing instructions](../README.md#flash-and-connect-to-growbot). The phone does not need a Pi. Leave the existing GrowBot attach flow, pairing and relay authorization intact. The gb- device ID and the local HTTP token serve different purposes. Never embed the local token in the public site.

| Path | Included today | When to use it |
|---|---|---|
| Website to existing relay to Q9 | Yes | Pose, act, wiggle, stop and Wi-Fi status |
| Local browser to Pico | Yes | Setup and direct local commands on an isolated LAN |
| Pi binary stream | Yes, with a configured peer | Packed 16-channel sequences with missing-step requests |
| Android to temporary receiver | Separate [bench sources](../bench/README.md) | Recorded open-loop walk with numbered blocks |
| Website replay through the relay | Proposed | Requires changes at both endpoints and relay support |

The [relay client](../src/q9_ws.py) advertises heartbeat support. A Q9 firmware string alone does not establish replay support. A browser cannot use the Android UDP bridge directly.

## Recommended website update using the current image

Keep the sensor-driven walk loop and interactive controls on fresh poses. Discard stale targets on reconnect. Buffering feedback by four seconds changes the control loop. Use preplanned movement only for the gesture path below.

In the code that already holds a connected RelayBody, send a short plan in a single act call. This reduces the number of messages that have to arrive on time. Q9 interpolates locally. Here is a small example for a configured and mechanically qualified body.

~~~js
// Register onAck with the existing RelayBody constructor.
// This example allows one outstanding gesture per controller.
let pending = null
function queuePlan(body, steps, append = false) {
  if (!body.ready || pending !== null) throw Error('Body unavailable')
  pending = body.act(steps, append ? 'append' : 'replace')
}
function onAck(message) {
  if (pending === null || message.rid !== pending) return
  pending = null
  if (!message.ok) {
    console.warn('Plan rejected', message.error)
    return
  }
  console.info('Accepted duration in ms', message.queued_ms)
}
function stopNow(body) {
  pending = null
  body.stop()
}
// Example call after pairing, initially in simulation
// queuePlan(body, [{l:85,r:95,ms:300},{l:90,r:90,ms:300}])
~~~

Use a fresh controller state per connection. Acknowledge by rid. Show queued, running, stopped and unknown separately. On rejection, timeout or loss of connection, discard the remaining plan, request stop if reachable and require an explicit new start. Never blindly retry an ordinary append after an ambiguous acknowledgement. It could execute twice. Always route emergency stop immediately and provide a physical cutoff.

Limits in [q9_motion.py](../src/q9_motion.py) include 1–64 steps per act, 0–180 degrees and 0–3,000 ms per step. Keep the total under 15 seconds and the pending queue under 128 steps. Use conservative calibrated angles. Stock and Q9 have different pulse ranges. The ordinary queue has no sequence-based replay guarantee.

## Proposed replay extension for planned walks

1. **Body and relay.** Add an explicit versioned capability such as q9_walk_v1 to the authenticated hello and forward it only to the paired controller. Extend the relay allowlist in both directions. Require one owner, encrypted transport, message size limits and rate limits. The current UF2 requires a new body build for this path.
2. **Phone or website.** Put the [adapter](../bench/android/assets/replay.mjs) beside relay-transport.js. Create a new session after successful capability negotiation. Use a fresh ID, send through the existing authenticated socket and route replies by session. The adapter assumes the current synchronous RelayBody.act implementation. A dedicated sendGesture hook in RelayBody would remove the Proxy dependency.
3. **Receiver.** Port the state machine in [receiver.py](../bench/receiver.py) into the motion owner. Replace the temporary UDP layer, walk-specific limits and deliberate losses. Keep the queue and output writer serialized. Accept only the next sequence, request the missing sequence, acknowledge duplicates without reapplying them and reject stale sessions. Validate every step before enqueueing. The bench uses up to eight one-second blocks. Allocate a separate walk queue or enforce the existing act limits.
4. **Playback.** The demonstrated policy used 25 angle pairs per block and 40 ms per pair. Four contiguous blocks precede the startup countdown. Target roughly four seconds of lead thereafter. Pace sends from receiver next and due status. Keep polling during playback. The lab checks in roughly every 120 ms plus network time. The four-second countdown, three-second heartbeat cutoff and open-loop gait are bench settings. Select deadlines for the actual robot and validate independently before any deployment.
5. **Stop and resume.** A stop must invalidate the session, clear queued data and release outputs immediately. On missing data at its deadline, excess lateness, sender change or loss of heartbeat, fail closed. Never automatically resume a discarded session. Add an explicit end marker, last applied index and reason to distinguish acceptance from completion.

~~~js
import {attachReplay} from './replay.mjs'
// Proposed wiring only, after negotiation. sendEnvelope is the site's
// authenticated gesture transport. Keep pose and stop outside its queue.
const walk = attachReplay(body, sessionId, sendEnvelope, () => body.stop())
function onReplayMessage(m) {
  if (m.sid === sessionId && ['q9_ack','q9_gap'].includes(m.t)) walk.receive(m)
}
function sendNextBlock(steps) {
  // Call only when receiver status allows another 25-step block.
  walk.act(steps, 'append')
}
function stopWalk() {
  try { body.stop() } finally { walk.stop() }
}
~~~

The bench sends q9_act with sid, seq and the original act gesture. A q9_gap requests that sequence again. A q9_ack with ok equal to 1 retires it. The adapter retries at 150 ms intervals, caps pending messages at 32 and cancels at 2.8 seconds. It does not pace blocks by itself. The [phone scheduler](../bench/android/assets/lab.html) handles pacing and status. Disable injection outside a controlled evaluation. Do not expose the lab UDP port on the public Internet.

The [report](engineering-report.md) records the evidence behind these recommendations. No changes were made to the hosted GrowBot site or relay.
