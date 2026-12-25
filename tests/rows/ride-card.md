# Ride card, version 2

A prepaid card for a small bus line. It keeps a balance between calls. Settled by Claude, not by the owner: R03, which error wins when an amount is both too large and past the limit; R05, a refund past the limit; R08 and R09.

## Rules

R01 • Fare • Fare. `fare(zones)` gives the price of one ride in cents. A ride costs 120 cents plus 60 cents for each zone after the first. `zones` is a whole number from 1 to 6, and anything else raises `ValueError`. A ride through 3 zones costs 240 cents.

R02 • New card • Card. A new card starts with 0 cents and no rides.

R03 • Topping up • Card. `top_up(cents)` adds the amount to the balance and returns the new balance. The amount is a whole number from 100 to 5000, otherwise it raises `ValueError`. The balance can never go above 10000 cents. A top-up that would push it past that raises `OverflowError` and leaves the card as it was. An amount outside 100 to 5000 raises `ValueError` whatever the balance is. Topping up a new card with 500 cents returns 500.

R04 • Riding • Card. `ride(price)` takes the price off the balance, counts one more ride and returns what is left. The price is a whole number of 1 or more, otherwise it raises `ValueError`. If the balance is too low it raises `PermissionError` and nothing changes.

R05 • Refund • Card. `refund()` gives back the price of the last ride and returns the new balance. A ride can be refunded only once. With no ride to refund it raises `LookupError`. The number of rides does not go down. A refund that would push the balance above 10000 cents raises `OverflowError` and leaves the card as it was.

R06 • Reset • Card. `reset()` empties the card and returns the balance it had. After a reset the card is like new.

R07 • Taking the bus • ROOT. A trip through `zones` zones is paid with `ride(fare(zones))`.

R08 • Ride count • Card. `rides()` returns the number of rides.

R09 • Order • Card. What a card is asked counts in the order it is asked.

## Rows

| Row | Operation | Kind | When | Declares | Positive | Adverse twin | Invariant twin | Witness | Unresolved | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| R01.1-Fare | `fare(zones)` | Calculation | - | `result = 120 + 60 * (zones - 1)` | `fare(3) -> 240` | `fare(4) -> 300` | `fare(3); fare(3) -> 240` | val | - | `fare(zones)` gives the price of one ride in cents … A ride costs 120 cents plus 60 cents for each zone after the first … A ride through 3 zones costs 240 cents |
| R01.2-Fare | `fare(zones)` | Refusal | `type(zones) is not int or zones < 1 or zones > 6` | `ValueError` | `fare(7) -> ValueError` | `fare(6) -> 420` | `fare(0) -> ValueError` | sig | - | `zones` is a whole number from 1 to 6, and anything else raises `ValueError` |
| R02.1-Card | - | Kept thing | - | `balance = 0` | `reset() -> 0` | `top_up(100); reset() -> 100` | `reset(); reset() -> 0` | val | - | A new card starts with 0 cents and no rides |
| R02.2-Card | - | Kept thing | - | `count = 0` | `rides() -> 0` | `top_up(500); ride(120); rides() -> 1` | `top_up(500); rides() -> 0` | val | - | A new card starts with 0 cents and no rides |
| R02.3-Card | - | Kept thing | - | `last = None` | `top_up(500); refund() -> LookupError` | `top_up(500); ride(120); refund() -> 500` | `top_up(100); refund() -> LookupError` | sig | - | A new card starts with 0 cents and no rides |
| R03.1-Card | `top_up(cents)` | Refusal | `type(cents) is not int or cents < 100 or cents > 5000` | `ValueError` | `top_up(99) -> ValueError` | `top_up(100) -> 100` | `top_up(5001) -> ValueError` | sig | - | The amount is a whole number from 100 to 5000, otherwise it raises `ValueError` |
| R03.2-Card | `top_up(cents)` | Refusal | `otherwise, balance + cents > 10000` | `OverflowError` | `top_up(5000); top_up(5000); top_up(100) -> OverflowError` | `top_up(5000); top_up(4900); top_up(100) -> 10000` | `top_up(5000); top_up(5000); top_up(5000) -> OverflowError` | sig | - | The balance can never go above 10000 cents … A top-up that would push it past that raises `OverflowError` and leaves the card as it was … An amount outside 100 to 5000 raises `ValueError` whatever the balance is |
| R03.3-Card | `top_up(cents)` | Transition | - | `balance = balance + cents` | `top_up(500); top_up(100) -> 600` | `top_up(500); top_up(101) -> 601` | `top_up(100); top_up(500) -> 600` | state | - | `top_up(cents)` adds the amount to the balance and returns the new balance … Topping up a new card with 500 cents returns 500 |
| R03.4-Card | `top_up(cents)` | Calculation | - | `result = balance` | `top_up(500) -> 500` | `top_up(501) -> 501` | `reset(); top_up(500) -> 500` | val | - | `top_up(cents)` adds the amount to the balance and returns the new balance |
| R04.1-Card | `ride(price)` | Refusal | `type(price) is not int or price < 1` | `ValueError` | `top_up(500); ride(0) -> ValueError` | `top_up(500); ride(1) -> 499` | `top_up(500); ride(-1) -> ValueError` | sig | - | The price is a whole number of 1 or more, otherwise it raises `ValueError` |
| R04.2-Card | `ride(price)` | Refusal | `price > balance` | `PermissionError` | `top_up(100); ride(101) -> PermissionError` | `top_up(100); ride(100) -> 0` | `ride(1) -> PermissionError` | sig | - | If the balance is too low it raises `PermissionError` and nothing changes |
| R04.3-Card | `ride(price)` | Transition | - | `balance = balance - price; count = count + 1; last = price` | `top_up(500); ride(120); rides() -> 1` | `top_up(500); ride(120); ride(120); rides() -> 2` | `top_up(500); ride(300); rides() -> 1` | state | - | `ride(price)` takes the price off the balance, counts one more ride and returns what is left |
| R04.4-Card | `ride(price)` | Calculation | - | `result = balance` | `top_up(500); ride(120) -> 380` | `top_up(500); ride(121) -> 379` | `top_up(400); top_up(100); ride(120) -> 380` | state | - | `ride(price)` takes the price off the balance, counts one more ride and returns what is left |
| R05.1-Card | `refund()` | Refusal | `last is None` | `LookupError` | `top_up(500); ride(120); refund(); refund() -> LookupError` | `top_up(500); ride(120); refund() -> 500` | `refund() -> LookupError` | sig | - | A ride can be refunded only once … With no ride to refund it raises `LookupError` |
| R05.2-Card | `refund()` | Refusal | `balance + last > 10000` | `OverflowError` | `top_up(5000); top_up(4901); ride(50); top_up(100); refund() -> OverflowError` | `top_up(5000); top_up(4900); ride(50); top_up(100); refund() -> 10000` | `top_up(5000); top_up(5000); ride(200); top_up(200); refund() -> OverflowError` | sig | - | A refund that would push the balance above 10000 cents raises `OverflowError` and leaves the card as it was |
| R05.3-Card | `refund()` | Transition | - | `balance = balance + last; last = None` | `top_up(500); ride(120); refund(); rides() -> 1` | `top_up(500); ride(120); reset(); rides() -> 0` | `top_up(500); ride(120); rides() -> 1` | state | - | `refund()` gives back the price of the last ride and returns the new balance … The number of rides does not go down |
| R05.4-Card | `refund()` | Calculation | - | `result = balance` | `top_up(500); ride(120); refund() -> 500` | `top_up(600); ride(120); refund() -> 600` | `top_up(500); ride(300); refund() -> 500` | state | - | `refund()` gives back the price of the last ride and returns the new balance |
| R06.1-Card | `reset()` | Part | - | `had = balance` | `top_up(500); reset() -> 500` | `top_up(501); reset() -> 501` | `top_up(400); top_up(100); reset() -> 500` | state | - | `reset()` empties the card and returns the balance it had |
| R06.2-Card | `reset()` | Transition | - | `balance = 0; count = 0; last = None` | `top_up(500); reset(); top_up(100) -> 100` | `top_up(500); top_up(100) -> 600` | `reset(); top_up(100) -> 100` | state | - | `reset()` empties the card and returns the balance it had … After a reset the card is like new |
| R06.3-Card | `reset()` | Calculation | - | `result = had` | `top_up(500); reset() -> 500` | `top_up(500); reset(); reset() -> 0` | `top_up(500); ride(120); refund(); reset() -> 500` | state | - | `reset()` empties the card and returns the balance it had |
| R08.1-Card | `rides()` | Calculation | - | `result = count` | `top_up(500); ride(120); rides() -> 1` | `rides() -> 0` | `top_up(500); ride(120); rides(); rides() -> 1` | state | - | `rides()` returns the number of rides |
| R09.1-Card | - | Order | - | `top_up, ride` | `top_up(500); ride(120); reset() -> 380` | `ride(120); top_up(500); reset() -> 500` | `top_up(100); top_up(400); ride(120); reset() -> 380` | state | - | What a card is asked counts in the order it is asked |
| R09.2-Card | - | Order | - | `top_up, refund` | `top_up(5000); top_up(4901); ride(50); top_up(100); refund(); reset() -> 9951` | `top_up(5000); top_up(4901); ride(50); refund(); top_up(100); reset() -> 9901` | `top_up(5000); top_up(4901); ride(50); rides(); top_up(100); refund(); reset() -> 9951` | state | - | What a card is asked counts in the order it is asked |
| R09.3-Card | - | Order | - | `top_up, reset` | `reset(); top_up(500); ride(120) -> 380` | `top_up(500); reset(); ride(120) -> PermissionError` | `reset(); top_up(400); top_up(100); ride(120) -> 380` | state | - | What a card is asked counts in the order it is asked |
| R09.4-Card | - | Order | - | `ride, refund` | `top_up(500); ride(100); ride(120); refund(); reset() -> 400` | `top_up(500); ride(100); refund(); ride(120); reset() -> 380` | `top_up(500); ride(100); ride(200); refund(); reset() -> 400` | state | - | What a card is asked counts in the order it is asked |
| R09.5-Card | - | Order | - | `ride, reset` | `top_up(500); ride(120); reset() -> 380` | `top_up(500); reset(); ride(120) -> PermissionError` | `top_up(400); top_up(100); ride(120); reset() -> 380` | state | - | What a card is asked counts in the order it is asked |
| R09.6-Card | - | Order | - | `refund, reset` | `top_up(500); ride(120); refund(); reset() -> 500` | `top_up(500); ride(120); reset(); refund() -> LookupError` | `top_up(500); ride(120); rides(); refund(); reset() -> 500` | state | - | What a card is asked counts in the order it is asked |
| R07.1-ROOT | - | Join | - | `ride(fare(zones))` | `top_up(500); ride(fare(3)) -> 260` | `top_up(500); ride(fare(4)) -> 200` | `top_up(400); top_up(100); ride(fare(3)) -> 260` | state | - | A trip through `zones` zones is paid with `ride(fare(zones))` |

## Epochs

| Epoch | Module | Contract |
|---|---|---|
| Fare | fare.py | none ~ returns the price of one ride ~ R01 |
| Card | card.py | Fare ~ keeps the balance of one card ~ R02 to R06, R08, R09 |

## Ports

| Port | Producer | Consumer | Operations |
|---|---|---|---|
| price | Fare | Card | `fare(zones: int): int` |
| card | Card | ROOT | `top_up(cents: int): int; ride(price: int): int; refund(): int; reset(): int; rides(): int` |
