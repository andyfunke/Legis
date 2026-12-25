# Parking fee demo

A small product used only to exercise the Testgen loop: two features and one join.

## Rules

R01 • Elapsed time • Duration. `billable_minutes(entry, exit)` takes two whole minutes of the day, each from 0 to 1439. When `exit` is later than `entry` the elapsed time is `exit - entry`. When `exit` is earlier than `entry` the car left the next day, so the elapsed time is `exit - entry + 1440`. When they are equal the elapsed time is 0.

R02 • Grace period • Duration. When the elapsed time is 10 minutes or less the function returns 0. When it is 11 minutes or more it returns the whole elapsed time, including the first 10 minutes.

R03 • Bad times • Duration. A time that is not an `int`, that is a `bool`, or that is outside 0 to 1439 raises `ValueError`.

R04 • Half-hour blocks • Fee. `fee_cents(minutes)` charges 150 cents for each started block of 30 minutes. 0 minutes cost 0, 1 to 30 minutes cost 150 and 31 minutes cost 300.

R05 • Daily cap • Fee. The charge is never more than 2000 cents.

R06 • Bad minutes • Fee. A value that is not an `int`, that is a `bool`, or that is negative raises `ValueError`.

R07 • Visit charge • ROOT. The charge for one visit is `fee_cents(billable_minutes(entry, exit))`. The grace period is applied once, by the first function only: a visit of 11 minutes costs 150 cents and a visit of 31 minutes costs 300 cents.

## Rows

| Row | Operation | Kind | When | Declares | Positive | Adverse twin | Invariant twin | Witness | Unresolved | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| R01.1-Duration | `billable_minutes(entry, exit)` | Part | `exit > entry` | `elapsed = exit - entry` | `billable_minutes(600, 660) -> 60` | `billable_minutes(600, 661) -> 61` | `billable_minutes(601, 661) -> 60` | val | - | When `exit` is later than `entry` the elapsed time is `exit - entry` |
| R01.2-Duration | `billable_minutes(entry, exit)` | Part | `exit < entry` | `elapsed = exit - entry + 1440` | `billable_minutes(1430, 20) -> 30` | `billable_minutes(1429, 20) -> 31` | `billable_minutes(1431, 21) -> 30` | val | - | When `exit` is earlier than `entry` the car left the next day, so the elapsed time is `exit - entry + 1440` |
| R01.3-Duration | `billable_minutes(entry, exit)` | Part | otherwise | `elapsed = 0` | `billable_minutes(700, 700) -> 0` | `billable_minutes(700, 699) -> 1439` | `billable_minutes(0, 0) -> 0` | val | - | When they are equal the elapsed time is 0 |
| R02.1-Duration | `billable_minutes(entry, exit)` | Calculation | `elapsed <= 10` | `result = 0` | `billable_minutes(600, 610) -> 0` | `billable_minutes(600, 611) -> 11` | `billable_minutes(600, 605) -> 0` | val | - | When the elapsed time is 10 minutes or less the function returns 0 |
| R02.2-Duration | `billable_minutes(entry, exit)` | Calculation | otherwise | `result = elapsed` | `billable_minutes(600, 611) -> 11` | `billable_minutes(600, 610) -> 0` | `billable_minutes(1435, 6) -> 11` | val | - | When it is 11 minutes or more it returns the whole elapsed time, including the first 10 minutes |
| R03.1-Duration | `billable_minutes(entry, exit)` | Refusal | `type(entry) is not int or entry < 0 or entry > 1439` | `ValueError` | `billable_minutes(1440, 0) -> ValueError` | `billable_minutes(1439, 0) -> 0` | `billable_minutes(2000, 0) -> ValueError` | sig | - | `billable_minutes(entry, exit)` takes two whole minutes of the day, each from 0 to 1439 … A time that is not an `int`, that is a `bool`, or that is outside 0 to 1439 raises `ValueError` |
| R03.2-Duration | `billable_minutes(entry, exit)` | Refusal | `type(exit) is not int or exit < 0 or exit > 1439` | `ValueError` | `billable_minutes(0, 1440) -> ValueError` | `billable_minutes(0, 1439) -> 1439` | `billable_minutes(0, 2000) -> ValueError` | sig | - | A time that is not an `int`, that is a `bool`, or that is outside 0 to 1439 raises `ValueError` |
| R04.1-Fee | `fee_cents(minutes)` | Part | - | `charge = 150 * ceil(minutes / 30)` | `fee_cents(31) -> 300` | `fee_cents(30) -> 150` | `fee_cents(60) -> 300` | val | - | `fee_cents(minutes)` charges 150 cents for each started block of 30 minutes … 0 minutes cost 0, 1 to 30 minutes cost 150 and 31 minutes cost 300 |
| R05.1-Fee | `fee_cents(minutes)` | Calculation | - | `result = min(charge, 2000)` | `fee_cents(391) -> 2000` | `fee_cents(390) -> 1950` | `fee_cents(1439) -> 2000` | val | - | The charge is never more than 2000 cents |
| R06.1-Fee | `fee_cents(minutes)` | Refusal | `type(minutes) is not int or minutes < 0` | `ValueError` | `fee_cents(-1) -> ValueError` | `fee_cents(0) -> 0` | `fee_cents(True) -> ValueError` | sig | - | A value that is not an `int`, that is a `bool`, or that is negative raises `ValueError` |
| R07.1-ROOT | - | Join | - | `fee_cents(billable_minutes(entry, exit))` | `fee_cents(billable_minutes(600, 631)) -> 300` | `fee_cents(billable_minutes(600, 630)) -> 150` | `fee_cents(billable_minutes(1430, 21)) -> 300` | val | - | The charge for one visit is `fee_cents(billable_minutes(entry, exit))` … The grace period is applied once, by the first function only: a visit of 11 minutes costs 150 cents and a visit of 31 minutes costs 300 cents |

## Epochs

| Epoch | Module | Contract |
|---|---|---|
| Duration | duration.py | none ~ returns the billable minutes of one visit ~ R01 to R03 |
| Fee | fee.py | Duration ~ returns the charge in cents for billable minutes ~ R04 to R06 |

## Ports

| Port | Producer | Consumer | Operations |
|---|---|---|---|
| minutes | Duration | Fee | `billable_minutes(entry: int, exit: int): int` |
| cents | Fee | ROOT | `fee_cents(minutes: int): int` |
