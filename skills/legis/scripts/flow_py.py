"""The canary runtime for a Python test run. Copied beside the source as _flow.py.

Every firing is one line: order, monotonic nanoseconds, test, key. It never raises.
"""
import os
import threading
import time

_lock = threading.Lock()
_fd = None
_seq = 0
LIMIT = int(os.environ.get('RHA_FLOW_LIMIT', '1000000'))


def _rha_f(key):
    global _fd, _seq
    try:
        path = os.environ.get('RHA_FLOW_FILE')
        if not path:
            return
        with _lock:
            if _fd is None:
                _fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            _seq += 1
            if _seq > LIMIT:
                if _seq == LIMIT + 1:
                    os.write(_fd, b'truncated\n')
                return
            os.write(_fd, f"{_seq}\t{time.monotonic_ns()}\t"
                          f"{os.environ.get('RHA_FLOW_TEST', '')}\t{key}\n".encode())
    except Exception:
        pass
