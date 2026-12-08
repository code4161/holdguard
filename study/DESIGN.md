# Collapse alert study: design, fixed before results

Internal build notes. Written 2026-12-08 before any outcome in the sample was computed. A change to
any rule below after results are seen is recorded here as a dated amendment, with the reason.

## Sample

Solana pools from Coingecko megafilter, created 30 to 44 days before the freeze time in
study/data/freeze.json, up to 10 pages of 20 a creation day. A pool is eligible when one hour of
its hourly candles reached $20,000 of volume. Each eligible pool is read as 15 minute USD candles
over its first ten days.

Known bias: megafilter lists pools Coingecko still indexes. A pool it dropped is absent, so the
collapse rate is a floor.

## Split

Pools split by the first hex digit of sha256(address): 0 to 7 train, 8 to f test. Thresholds are
chosen on train only. Test is read once, after the thresholds are written into this file.

## Outcome

Collapse at time c: the first 15 minute close at or below 20% of the running peak close (peak from
the pool's first candle to c), with no close above 50% of that peak in the following 24 hours.
A pool with no such time in its ten days is a survivor.

## What a holder gets from an alert

For a signal firing at time t on a pool that later collapses at c (t before c):

- caught: the close at t is at least 40% of the running peak at t, so selling there kept value.
- lead: c minus t.
- kept: close at t divided by close at c (how much more a sale on the alert returns than a sale
  at the collapse).

On survivors and on firings with no collapse in the next 24 hours: a false alarm.

Per signal, reported on test: catch rate over collapsed pools, median lead, median kept,
false alarms per survivor pool, and the share of all firings that were false.

## Baseline (the field's move)

A plain price alert: fire when the 15 minute close is 20% or more below the close one hour earlier.

## Candidate signals (past data only at each time)

- S1 trailing stop: close at or below a fraction of the running peak.
- S2 activity fade: volume of the last 2 hours below a fraction of the mean hourly volume since the
  peak hour, after at least 6 hours of trading.
- S3 failed bounce: after a drawdown of at least 30% from peak, a rise of at least 10% followed by a
  close below the drawdown low.
- S4 combinations of two of the above, firing when both hold.

Each signal has one threshold chosen on train by the largest catch rate subject to a false alarm
share no worse than the baseline's on train.

## Clarifications, 2026-12-08, written before any outcome was computed

- Candles are sparse (a 15 minute candle exists only where a trade happened). The grid runs every
  15 minutes from the first candle; a missing bar carries the last close and has zero volume.
- After a signal fires it does not fire again for 4 hours, so a trailing stop counts once a
  drawdown, not once a bar.
- The firing scored for a collapse at c is the first firing in the 24 hours before c. Any firing
  with no collapse in the 24 hours after it is a false alarm.
- Baseline: close at or below 80% of the close 4 bars (1 hour) earlier.
- Threshold grids: S1 fraction of peak 0.5, 0.6, 0.7, 0.75, 0.8, 0.85; S2 fraction 0.05, 0.1, 0.2,
  0.3; S3 has fixed values (30% drawdown, 10% bounce). S4 pairs use each part's train threshold.
- The bootstrap resamples pools, paired across signals, 2,000 times, seed 7.

## Amendment 1, 2026-12-09, after the train run and before any test read

The first train run (678 pools, 424 collapsed) showed about 96% false alarms for every trailing
stop. The cause was the scorer, not the signals: a condition that stays true on a dead token fired
again every 4 hours after the collapse, and each of those firings counted as false. Two changes,
applied to every signal and to the baseline alike:

- A signal fires when its condition turns true (false on the previous bar, true now), still with the
  4 hour cooldown.
- Firings at or after the collapse bar count neither as caught nor as false: the token is already
  dead.
- The planted control becomes a condition that is true on every third bar, so it still fires often
  under the new rule and must still fail the false alarm test.

## Thresholds chosen on train, 2026-12-09

Train: 678 pools, 424 collapsed (study/thresholds.json). Baseline: catch 33.5%, false share 58.3%.
Qualified (false share no worse than the baseline's): S1 at 0.5 of peak (catch 32.8%, false 57.2%)
and S3 (catch 17.0%, false 57.0%). S2 did not qualify at any threshold (false share 90% or more).
Tested once on the test half: baseline, S1 at 0.5, S3, and S1 with S3.

## Pass rule

A signal ships in the app as measured when, on test, its catch rate beats the baseline's with a
bootstrap 95% interval over pools that excludes zero, and its false alarm share is no worse than the
baseline's. Every other signal and the baseline ship with their measured record shown, labelled as
not beating the plain alert. If nothing passes, the app says so and the study is published with
that result.
