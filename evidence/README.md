# Recorded runs

The archives contain numeric data and raw DSO138 ADC snapshots. The phone and Pico logs have been reduced to measurement fields. Local configuration, network identifiers, absolute scope timestamps and device backups are excluded. Each archive opens independently. [SHA-256 checksums](runs/SHA256SUMS) cover the downloads.

| Recording | What is inside |
|---|---|
| [Galaxy S26 · Q9 USB](runs/s26-q9-usb.zip) | Per-frame command and write timing, acceptance and retry timing, CH2 mirror, raw scope |
| [Galaxy S9+ · stock USB 1](runs/s9-stock-usb-1.zip) | Positions, echoes, gaps and both CH4 acquisition rates |
| [Galaxy S9+ · stock USB 2](runs/s9-stock-usb-2.zip) | Repeat with CH4, echo intervals and dip analysis |
| [Galaxy S9+ · stock battery](runs/s9-stock-battery.zip) | CH4, poses, echoes, interruptions and interval histogram |
| [Galaxy S9+ · Q9 battery](runs/s9-q9-battery.zip) | CH1, block telemetry and scope observations |
| [3V3 · USB and both servos](runs/rail-usb-pair.zip) | Idle, walk and end of manually shortened run |
| [3V3 · USB without servos](runs/rail-usb-unloaded.zip) | Idle and 4,500 commanded poses |
| [3V3 · regulator modes](runs/rail-regulator.zip) | Idle mode changes and forced-PWM walk without servos |

## Reading the data

- [Five-run comparison](walks.csv), [stock echo metrics](Walk-comparison.csv), [S9+ Q9 status](battery-telemetry.csv), [earlier Q7 traffic](wifi.csv), [Q8 playback](q8-servos.csv), [rail comparison](Rail-comparison.csv) and [regulator readings](regulator.csv).
- In each scope folder, events.csv lists markers, readings.csv contains window statistics and samples.csv has ADC counts. Seconds start at recording start. At DC 1 V/div use volts = ADC × 0.01011793729534 − 20.47021324554. The stock 1 rate change split its recording. An ADC snapshot has 896 samples. Adjacent snapshots are not a continuous stream.
- For battery-only comparisons use the trimmed [stock](stock-battery-scope.csv) and [Q9](q9-battery-scope.csv) windows. Walk time zero was approximately 167.467 and 48.8074 seconds into the respective recordings. Count groups of two or more consecutive rows with max_ADC below 2185. Take the time from first to last row of each group. Single isolated windows are listed in some interruption files but excluded from totals.
- In the telemetry CSV, elapsed_ms is relative to the first log entry. A timeout row has empty counters. The next field is the next block requested. The played counter counts poses issued. Gaps and duplicates are cumulative. The S26 delivery file is the source for individual deliberate replay timings.
- Rail windows in seconds from scope start were 55–85 and 92–272 for the pair, 24.5–54.5 and 61.5–241.5 unloaded. Regulator windows were 1–31, 34–64, 73–103 and 111.5–291.5. AC RMS uses all sample residuals after subtracting each window's mean. Peak-to-peak is calculated within each window.
- See [the report](../docs/engineering-report.md) for the controller, power, loading and timing differences. The chart below predates the final S9+ battery replay run.

![Observed PWM interruptions](Walk-tests.png)
