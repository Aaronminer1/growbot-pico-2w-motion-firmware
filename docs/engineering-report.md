# Q9 motion continuity and power findings

## Decision for GrowBot

Use the existing relay and Q9's local gesture execution for ordinary planned movement. Keep sensor feedback and stop on the immediate path. Add sequence-aware replay only for motions that can tolerate startup delay. The [integration design](growbot.md) identifies the client, relay and body changes.

The strongest evidence is the battery comparison on the same Galaxy S9+. All 29,993 transmitted stock poses eventually echoed, yet the scope caught six sustained losses of PWM. With buffered Q9 the receiver reported 30,000 poses played. All 13,527 analyzed scope windows contained a high signal. The practical improvement was maintaining playback while replies were delayed. Radio interruptions still occurred.

## Equipment and method

- Pico 2 W, Waveshare direct GPIO PWM carrier, independently regulated approximately 5 V servo supply, unloaded hobby servos, DSO138 single-channel scope and a common ground. Battery refers to removal of the Pico USB cable. The S9+ remained on USB for logs.
- Two separate phones served as controllers. The Galaxy S26 ran the earlier background replay experiment. The Galaxy S9+ ran the stock comparisons, Q9 battery walk and rail measurements. A Pi 5 served as a development, traffic and browser host in earlier work. Neither completed phone walk path requires one.
- Stock used the restored MicroPython 1.28.0 GrowBot image, GP4/GP5 and a 500–2,500 microsecond range. Q9 used 1.29.0, GP0/GP1 and 1,000–2,000 microseconds. The carrier exposes GPIO-direct servo channels. An I2C expander is a different interface.
- All completed walks used 1,200 seconds of the forward stroke at 25 scheduled poses per second. Stationary phones generated an open-loop gait. There was no balance feedback or walking-distance measurement. The bench sender exercised GrowBot motion code. These were not autonomous conversations with the hosted site.
- Stock streamed poses via the relay. The phone skipped overdue poses. Q9 used the separate direct UDP sender and temporary receiver described in the [bench appendix](../bench/README.md). Q9 deliberately rejected the first attempt at selected blocks and withheld selected acknowledgements to exercise replay. These were injected protocol events, not measured radio packet losses.

## Five completed walks

| Controller and route | Servo / scope | Sustained losses | Combined observed spans | Longest |
|---|---|---:|---:|---:|
| S9+ stock USB 1 | CH5 / CH4 | 5 | 21.822 s | 16.955 s |
| S9+ stock USB 2 | CH5 / CH4 | 11 | 31.253 s | 16.973 s |
| S9+ stock battery | CH5 / CH4 | 6 | 8.340 s | 1.651 s |
| S26 Q9 USB | CH0 and CH1 / CH2 mirror | 0 | 0 s | 0 s |
| S9+ Q9 battery | CH0 / CH1 | 0 | 0 s | 0 s |

[Download the five walk recordings and three power recordings](../evidence/README.md). The [timeline](../evidence/Walk-tests.png) includes the earlier S26 Q9 run and the three stock runs. The S9+ Q9 battery run is reported separately in the table.

### What the stock phone recorded

| S9+ run | Sent | Skipped | No echo | 75–100 ms | 101–499 ms | ≥500 ms | Longest echo interval |
|---|---:|---:|---:|---:|---:|---:|---:|
| USB 1 | 30,000 | 0 | 710 | 114 | 103 | 6 | 24.628 s |
| USB 2 | 29,996 | 4 | 717 | 161 | 81 | 13 | 24.199 s |
| Battery | 29,993 | 7 | 0 | 185 | 77 | 8 | 2.577 s |

Repeated identical logging of stock battery pose 28,859 counted once. Echo intervals include the return path. At a 40 ms target interval, a 50 ms echo interval does not imply a 50 ms mechanical stall. Logs captured four and eleven safety releases on the two USB runs. Serial discontinuities and restarted counters are consistent with restarts. The cause was unresolved. The battery run avoided the very long outages but still lost PWM. This small sample cannot establish a causal effect of USB.

### What replay changed

The S9+ reported acceptance of all 1,200 blocks, 120 requested replays, 120 ignored duplicates and 53 unanswered phone requests. Over the longest interval between valid replies, 2.253 seconds, the played counter advanced 56 poses. The operator reported smooth motion despite visible voltage and pulse-width spikes. Completion counts came from receiver telemetry. The scope monitored the opposite unloaded channel.

The S26 USB run supplied per-pose software evidence. All 30,000 angle pairs matched the reference produced from the same policy. All 120 deliberately missed blocks recovered in 18–34 ms, median 23 ms. The receiver suppressed 120 duplicate blocks. The smallest acceptance lead was 2.096 seconds. Completed software writes were 29–51 ms apart, median 40 ms and 99th percentile 44 ms. The 18-position neutral ramp followed the walk and outputs released.

Earlier shorter-watchdog attempts stopped during roughly 2.1–2.3 second gaps. A four-second prebuffer and three-second heartbeat cutoff were used on the unloaded bench. The receiver can keep moving for up to roughly three seconds following loss of check-ins. A delivered stop takes priority. These settings are unsuitable for immediate sensor control or reliance as a safety system. Phone rotation and background operation were separate confounders. The final Android harness runs the sender in a foreground service.

## Why the protocol changed

Host driver instrumentation traced transmit credits, queue expiration, echo returns and receive overflows. The [six Q7 workloads](../evidence/wifi.csv) compared 512, 128, 64 and 32 byte records at 50 Hz plus 32 bytes at 100 and 200 Hz. Both cores were loaded and 16 signals active. At 50 Hz delivery ranged from 98.54% to 99.44%. Smaller messages alone did not eliminate multi-second gaps. The 100 Hz run had a 6.717 s maximum Pi arrival gap. No single cause explains every loss.

Q8 moved recovery to the motion layer. During the two-servo, 16-signal dual-core test it issued 30,000 steps at 50 Hz with a two-second buffer, 268 replay requests, 423 retransmitted packets and 295 duplicates ignored. Both sequence digests matched. There were zero playback holds or late cycles and maximum scheduling lag was 5.304 ms. Q9 kept the binary playback path and added GrowBot-compatible control. The Android experiment used one-second gesture blocks with a longer buffer. These are distinct protocols and workloads.

## Electrical findings

One earlier metal-gear servo repeatedly caused about 0.7–0.8 V battery sag and excess heat. The symptom followed it across channels. The replacement caused about 0.1 V of sag by itself. Those were operator meter readings. This identified a suspect servo without establishing a component failure.

The approximately 3.3 V high level on a servo signal is different from a supply measurement. CH4 stock and CH1 Q9 battery walks both showed 3.337 V median pulse peaks. Short spikes also appeared during smooth Q9 motion. Pulse shape alone was a poor stall indicator.

For the separate rail study the positive probe moved to Pico 3V3 OUT and the negative to ground. Pico USB remained connected. The signal source was the S9+ running the same Q9 walk. The two-servo run was stopped after about 190 seconds. Comparisons use approximately 180 seconds of playback and 30 seconds of preceding idle. All channels were unloaded mechanically.

| USB condition | Mean DC | Within-window RMS | Median peak-to-peak |
|---|---:|---:|---:|
| Two servos idle | 3.319 V | 7.13 mV | 60.7 mV |
| Two servos walking | 3.317 V | 7.89 mV | 70.8 mV |
| Servos removed, idle | 3.316 V | 7.25 mV | 60.7 mV |
| Servos removed, commands running | 3.313 V | 7.43 mV | 60.7 mV |

The 0.46 mV RMS difference is too small to assign confidently to the motors. The scope calibration was about 10.12 mV per count. Display averaging did not alter recorded samples. Scope input noise, grounding and load effects were not separated. We did not obtain a ground-short noise baseline or battery-only rail comparison in this series.

The [Pico 2 W datasheet](https://datasheets.raspberrypi.com/picow/pico-2-w-datasheet.pdf) describes WL_GPIO1 and the regulator efficiency tradeoff. The pin initially read high. Initial, automatic and forced-PWM idle RMS readings were 7.32, 8.53 and 7.29 mV. The forced-PWM unloaded walk measured 7.40 mV. We stopped before an explicit automatic-mode walk. The pin returned to its original input state and read high. There is no demonstrated reason to change the production power mode based on these readings.

## Interpretation limits

The scope sampled 896 points per snapshot, usually at 20.48 kS/s. The S26 run used 10.24 kS/s. The first stock run changed rate with a recording gap. We excluded two seconds at each end and counted two or more successive snapshots below ADC 2185 as a sustained interruption, using first-to-last snapshot times. Scope sampling was intermittent. Memory reads can overlap or mix acquisition periods. Some isolated pulse measurements appeared near 10 or 30 ms instead of 20 ms. Their cause remains unresolved. A zero count cannot exclude brief interruptions or prove smooth shaft motion.

The tests changed transport, command policy, pulse mapping and monitored side. They establish the behavior of the complete configurations. They cannot quantify a firmware-only improvement or predict performance on a loaded robot.
