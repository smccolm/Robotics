# Jaw recovery after a radio timeout

Engineering review on 30 December 2026. **Simulation only. Keep the actuators disconnected.** The new [S firmware](../../results/firmware-recovery.json) uses the [R power watch](../response/README.md), the Q sensors and the O wheel assembly. A separate [T experiment](../../results/firmware-quiet.json) requests an earlier PWM shutdown on the same electronics. Neither target was uploaded. The unresolved release risk is a shortened last pulse or continued servo torque after the command signal disappears.

[Revision U](../window/README.md) investigates both failure modes with an external frame gate and a switched output rail. S and T remain the B08 comparisons.

## Reproduce the problem

The earlier travel run ended at 6.25 s. Its positive opening control used a newly initialized specimen. That pair of tests never exercised the transition between losing a radio link and releasing the original token. A simulation error also left the jaw actuator gains permanently zero after disable. The [corrected fixture](../../grasp.py) restores the actual specimen's original simulated stiffness on a permitted frame. On R, a neutral ARM clears the mechanical grip command. In **64 of 64** simulated attempts, the original 50 g token fell at least 25 mm within 80–90 ms of neutral rearm, before a release was requested.

In the [local lab](http://127.0.0.1:8790/), choose **Digital twin → Motor rail → 3.3 V · S jaw recovery**. Inspect the simulated jaws, click **Jaws checked**, then **Run 50 g payload trial**. After the timeout, set **Fault injection** to **None**. Click **Arm at neutral**. Check the height and current while the controller waits. **Release token** starts a separate opening cycle. **Reset** prepares a new trial. The browser demonstration uses the clean signal model.

Under **Logic**, see **S · Recovery** for the R comparison, **S · Jaw signals** for PWM and rail currents, **S · Last pulse** for an interrupted pulse and **T · Early cutoff** for the proposed mitigation. The T view replays a separate experiment. The web lab never contacts a physical radio.

## One continuous simulation

The [experiment](../../recovery_study.py) uses one MuJoCo instance, the same controller, heat history, cell charge, servo supply, jaws, token and encoder counters for the entire run. It uses the original O fitted specimens, sampled washer torques, sampled optical parameters and the external 3.3 V rail. There is no second grip attempt. It compares initial travel and height at 6.25 s with the stored O traces for each seed. This is a matched follow-up on a known population.

| Simulated time | Action or requirement |
| --- | --- |
| 0–0.6 s | Close the jaws with the token supported. Withdraw the tray. |
| 0.6–3.6 s | Drive forward, strafe, then turn for one second each. |
| 3.6 s | Remove radio commands. Check the 160 ms timeout from the last accepted command and 250 ms brake window. Apply the [original motion and stop gates](../../bench/README.md#before-any-powered-trial). |
| 6.25–6.40 s | Restore the radio and wait. No automatic restart. |
| 6.40–7.10 s | Arm with all axes neutral. Check for zero commanded traction, no jaw torque and token displacement within 6, 4 and 5 mm on X, Y and Z through the wait. |
| 7.10–8.20 s | Send a single S opening request. Require the first 25 mm fall within 1 s of that request, final jaw angles under 5° in magnitude, the token below the shoes and automatic return to inhibit. |

| Comparison | Result |
| --- | ---: |
| R, original neutral rearm, early drops | 64/64 |
| S, clean pulse termination and immediate torque removal, passes with **both** encoder beam widths | 320/320 builds |
| S, same 32 specimens with command sampling shifted by 10 ms | 32/32 |
| S, same 16 specimens with 0.5 ms dynamics steps | 16/16 |
| S, time from deliberate release until token falls 25 mm | 220–470 ms |

The two 320-run profiles reuse each build. The [752 records](../../results/s-missions.csv) include comparisons and repeated cases. The lowest simulated bus, servo and logic voltages on S were 7.086, 4.931 and 4.970 V. Peak pack current was 2.203 A. Maximum computed opening torque was 108.2 mN·m. The hottest modeled surface reached 41.4 °C during these short runs. This does not validate continuous-duty cooling or establish actual reliability.

[Reconciled results](../../results/s-recovery.json) · [R trace](../../results/s-previous.csv) · [S trace](../../results/s-broad.csv) · [Reconciliation](../../recovery_report.py)

## Firmware and console

The [shared controller](../../src/control.h) implements a separate recovery state. The optional `jaw_phase` field is available over UDP and in [capture files](../../capture.py). The [bench client](../../pilot.py) sends one explicit command per operator action. All command packets use the existing 20-byte format, session and increasing sequence. A lost one-shot request requires another click. A radio reconnect alone cannot request opening.

| Code | Meaning |
| --- | --- |
| 0 | Earlier controller, no recovery protocol. |
| 1 | Inspection required at boot and after the opening cycle. Confirm the fixture is empty or supported using mode 4 at neutral. Confirmation changes the session and invalidates any queued ARM. |
| 2 | Normal operation. Stopping with grip or an opening sweep commanded stores the last width. |
| 3 | Possible load. The controller has no direct object sensor. A neutral ARM enters the waiting state. |
| 4 | Drive and servo outputs inhibited. Require neutral heartbeats over at least 300 ms. |
| 5 | Ready for a deliberate opening. Only fresh neutral commands refresh the link. Mode 5 at neutral requests release. |
| 6 | Open from the saved width by up to 4 µs per control tick. Target −88 µs for 720 ms then return toward −32 µs. End at 1 s. A new interruption requires another neutral arm and release. |

The [firmware](../../src/main.cpp) holds ENABLE low and servo OE high during the wait. The [Permit board](../permit/README.md) requires ENABLE to pass jaw signals. During opening, all eight wheel PWM signals are zero, the pan channel is forced off, and the two jaw signals are enabled. The motor bridges can therefore be awake. A software stop does not isolate energy. There is no shaft position feedback for the saved pulse offset. A power cycle loses it and returns to inspection. Verify the physical position before any subsequent activation.

## Signal-loss counterexamples

[B05 is Adafruit 1143, MG90D](https://www.adafruit.com/product/1143). Its product listing does not resolve the effect of a missing pulse in this assembly. [Pololu's measured servo comparison](https://www.pololu.com/blog/17/servo-control-interface-in-detail) describes devices that keep holding after command pulses stop. [NXP's PCA9685 data sheet](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf) describes asynchronous OE, register updates, the FULL OFF bits and an orderly shutdown through ALL_LED_OFF_H in sections 7.3.1.1 and 7.3.3–7.3.4. Confirm the actual output edge on the fitted module and the response of each servo lot.

The following [192 runs](../../results/s-decoder.csv) use 32 of the same specimens per case. The nominal commands at loss are 1.623 ms on channel 1 and 1.377 ms on channel 2. A deliberate counterexample assumes the first decoder accepts one shortened 1.412 ms pulse and the other holds its previous command. The test varies the duration for which the position controllers stay active after the pulses end.

| Assumed behavior | Fell early | Within retention limits | Whole test passed |
| --- | ---: | ---: | ---: |
| Last command held throughout | 0/32 | 32/32 | 0/32 |
| Last command held for 500 ms | 0/32 | 32/32 | 0/32 |
| Short pulse acted on for 20 ms | 8/32 | 0/32 | 0/32 |
| Short pulse acted on for 100 ms | 25/32 | 0/32 | 0/32 |
| Short pulse acted on for 500 ms | 25/32 | 0/32 | 0/32 |
| Short pulse held throughout | 22/32 | 0/32 | 0/32 |

Retaining a load while still applying motor torque fails the inhibit test. The maximum waiting torque was 95.8 mN·m in the sustained hold case. With a 500 ms delay, the controller still has a powered actuator 100 ms after completing its opening cycle. An early drop means the first 25 mm downward displacement occurs by 7.10 s. A smaller shift can still fail retention. The scope column `pulses` denotes model command permission. The waveform still needs measurement. `torque_Nmm` reports the larger magnitude of the two actuator torques.

## T timing experiment

On **quiet_3v3**, the firmware writes 0x10 to address 0xFD on the PCA9685 once the newest drive frame is 100 ms old. It maintains this request while stale and in the final 80 ms of a scheduled opening. The 160 ms timeout, immediate fault response and physical interlocks remain in place. A failed I²C write calls inhibit. This technique cannot protect against a sudden power cut, an asynchronous operator stop or an output change that truncates an active pulse.

The [phase sweep](../../signal_loss.py) places the cutoff at each of 4,096 counter phases using prescale 121 and the close-pose commands. At nominal 25 MHz the immediate OE edge intersects one of the jaw pulses at 614 phases. Only 25 have a left-channel width in the selected 1.38–1.50 ms test band. These counts are deterministic timing cases. They do not give the chance of a real drop.

The 144 timing cases use 22.5, 25 and 27.5 MHz, dispatch ages of 100–129 ms, assumed write delays of 1–25 ms and three update policies. If the register changes at frame rollover and a whole frame fits before cutoff, no pulse is cut in the sweep. Nine of 48 timing combinations lack that full-frame margin. For those, a hard cutoff can still hit an active pulse. An immediate register change can also shorten the pulse.

| T test on 32 specimens per case | Early drops | Whole test passed |
| --- | ---: | ---: |
| Clean output end at request | 0 | 32 |
| Clean end after 30 ms | 0 | 32 |
| Clean end after 30 ms, servo response continues for 100 ms | 0 | 32 |
| Clean end after 30 ms, servos keep holding | 0 | 0 |
| Immediate update, short pulse acted on for 100 ms | 10 | 0 |

The T runs bracket cessation timing in 10 ms control steps. They do not resolve a real servo's sub-frame decoder. Keep the build unpowered until the [physical checks](../../bench/README.md#s-and-t-jaw-recovery) establish the actual timing, mechanical retention and independent stop behavior.

[Timing cases](../../results/s-phase.csv) · [T motion results](../../results/s-quiet.csv) · [Summary](../../results/s-shutdown.json) · [Hold trace](../../results/s-hold.csv) · [Short pulse trace](../../results/s-cut100.csv) · [Early shutdown trace](../../results/s-late.csv)

## Reproduce

In the prepared [V2 environment](../../README.md), run the following to regenerate the MuJoCo histories, sweep timing, check matched seeds and test the compiled controller.

```text
python recovery_study.py
python recovery_study.py --memory
python recovery_study.py --quiet
python recovery_report.py
python signal_loss.py
python -m unittest -v test_recovery
```

`python project.py firmware` builds the target binaries without upload. `python project.py test` checks the stored histories, reruns the matched baseline and S example and regenerates the phase sweep. `python project.py rebuild` also regenerates the full mission groups. No physical trial has been added to the [ledger](../../bench/units.csv).
