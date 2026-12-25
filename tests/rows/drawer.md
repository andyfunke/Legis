# Drawer: rows about lists, tables, sorting and text

## Rules

R01 • Free name • Name. `free(name, taken)` gives a file its name. Blanks around the name are dropped and it is written in small letters. When it is not in `taken` that is the answer. Otherwise ` (2)` is added.

R02 • Bad name • Name. A name that is no text raises `ValueError`.

R03 • Big files • Pick. `big(files, least)` gives the names of the files of at least `least` bytes, sorted.

R04 • Room • Pick. `room(files)` adds up the sizes of all files.

R05 • Keeping • Store. The drawer starts empty. `put(name, size)` keeps the size under the name and answers how many names there are. A size below 0 raises `ValueError` and nothing changes.

R06 • Asking • Store. `size_of(name)` answers the size kept under the name, or 0 when there is none.

## Rows

| Row | Operation | Kind | When | Declares | Positive | Adverse twin | Invariant twin | Witness | Unresolved | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| R01.1-Name | `free(name, taken)` | Part | - | `plain = name.strip().lower()` | `free(' A', []) -> 'a'` | `free(' B', []) -> 'b'` | `free('a ', []) -> 'a'` | val | - | `free(name, taken)` gives a file its name. Blanks around the name are dropped and it is written in small letters. |
| R01.2-Name | `free(name, taken)` | Calculation | `plain not in taken` | `result = plain` | `free('a', ['b']) -> 'a'` | `free('a', ['a']) -> 'a (2)'` | `free('a', []) -> 'a'` | val | - | When it is not in `taken` that is the answer. |
| R01.3-Name | `free(name, taken)` | Calculation | otherwise | `result = plain + ' (2)'` | `free('A', ['a']) -> 'a (2)'` | `free('A', ['b']) -> 'a'` | `free('a', ['a', 'c']) -> 'a (2)'` | val | - | Otherwise ` (2)` is added. |
| R02.1-Name | `free(name, taken)` | Refusal | `type(name) is not str` | `ValueError` | `free(5, []) -> ValueError` | `free('5', []) -> '5'` | `free(None, []) -> ValueError` | sig | - | A name that is no text raises `ValueError`. |
| R03.1-Pick | `big(files, least)` | Calculation | - | `result = sorted([f.name for f in files if f.size >= least])` | `big([File(name='b', size=5), File(name='a', size=7)], 5) -> ['a', 'b']` | `big([File(name='b', size=4), File(name='a', size=7)], 5) -> ['a']` | `big([File(name='a', size=7), File(name='b', size=5)], 5) -> ['a', 'b']` | val | - | `big(files, least)` gives the names of the files of at least `least` bytes, sorted. |
| R04.1-Pick | `room(files)` | Calculation | - | `result = sum(f.size for f in files)` | `room([File(name='a', size=2), File(name='b', size=3)]) -> 5` | `room([File(name='a', size=2), File(name='b', size=4)]) -> 6` | `room([File(name='b', size=3), File(name='a', size=2)]) -> 5` | val | - | `room(files)` adds up the sizes of all files. |
| R05.1-Store | - | Kept thing | - | `sizes = {}` | `put('a', 5) -> 1` | `put('a', -1) -> ValueError` | `put('b', 5) -> 1` | val | - | The drawer starts empty. |
| R05.2-Store | `put(name, size)` | Transition | - | `sizes = {**sizes, name: size}` | `put('a', 5); put('b', 1) -> 2` | `put('a', 5); put('a', 1) -> 1` | `put('b', 1); put('a', 5) -> 2` | state | - | `put(name, size)` keeps the size under the name |
| R05.3-Store | `put(name, size)` | Calculation | - | `result = len(sizes)` | `put('a', 5); put('b', 1) -> 2` | `put('a', 5); put('a', 1) -> 1` | `put('b', 1); put('a', 5) -> 2` | state | - | and answers how many names there are. |
| R05.4-Store | `put(name, size)` | Refusal | `size < 0` | `ValueError` | `put('a', -1) -> ValueError` | `put('a', 0) -> 1` | `put('b', -2) -> ValueError` | sig | - | A size below 0 raises `ValueError` and nothing changes. |
| R06.1-Store | `size_of(name)` | Calculation | - | `result = sizes.get(name, 0)` | `put('a', 5); size_of('a') -> 5` | `put('a', 5); size_of('b') -> 0` | `put('b', 5); size_of('b') -> 5` | state | - | `size_of(name)` answers the size kept under the name, or 0 when there is none. |

## Epochs

| Epoch | Module | Contract |
|---|---|---|
| Name | name.py | none ~ R01, R02 |
| Pick | pick.py | none ~ R03, R04 |
| Store | store.py | none ~ R05, R06 |
