"""Every reference to four symbols of this fixture, listed by hand from reading the files.

Written apart from isis_find.py: no code here parses anything. Each entry is (file, line), and the
names that the finder cannot resolve are marked unknown (a name in a string or a config file).
"""
EXPECTED = {
    "cli.add": {("cli.py", 5), ("cli.py", 27), ("cli.py", 28), ("README.md", 3),
                ("tests/test_tasks.py", 13), ("tests/test_tasks.py", 16)},
    "store.archive": {("store.py", 21), ("store.py", 26), ("cli.py", 24), ("cli.py", 27), ("cli.py", 28),
                      ("README.md", 3), ("tasks.cfg", 1), ("tests/test_tasks.py", 32)},
    "cli.format_task": {("cli.py", 10), ("cli.py", 15)},
    "store.Task.text": {("store.py", 7), ("store.py", 13), ("store.py", 18), ("cli.py", 11), ("render.py", 2),
                        ("tests/test_tasks.py", 16), ("tests/test_tasks.py", 28), ("tests/test_tasks.py", 43)},
}
UNKNOWN = {
    "store.archive": {("cli.py", 27), ("tasks.cfg", 1), ("tests/test_tasks.py", 32)},
    "store.Task.text": {("store.py", 13), ("store.py", 18)},
    "cli.add": {("cli.py", 27)},
    "cli.format_task": set(),
}
