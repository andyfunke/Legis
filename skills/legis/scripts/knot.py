"""The Knot: a table of seams, one patch, kept as revisions of one record.

A seam is one place a patch touches. Every change is a new revision of the same key (rev + 1); old
revisions stay. A function here never writes the record of a stop: it raises `Stop(cause)`, and the
caller turns that into a hold.

usage (library): import knot; k = knot.open(pin, seams); k = knot.tie(k, "S1", before, after)
"""
import copy
import hashlib
import json

RINGS = 2
OPEN, TIED, TOMBSTONED, REFUTED = "OPEN", "TIED", "TOMBSTONED", "REFUTED"
ALLOWED = {(OPEN, TIED), (TIED, TOMBSTONED), (REFUTED, OPEN), (TIED, OPEN)}


class Stop(Exception):
    """A library function wants to end the run. `cause` is one of the hold causes."""
    def __init__(self, cause, detail=""):
        super().__init__(f"{cause}: {detail}" if detail else cause)
        self.cause = cause


class MemoryStore:
    """In-memory stand-in for the Horus node store: revisions of one key, oldest first."""
    def __init__(self):
        self.nodes = {}

    def put(self, key, value):
        raw = json.dumps(value, sort_keys=True).encode()
        self.nodes.setdefault(key, []).append(value)
        return {"key": key, "rev": hashlib.sha256(raw).hexdigest()}

    def latest(self, key):
        return self.nodes[key][-1]

    def history(self, key):
        return list(self.nodes[key])


STORE = MemoryStore()


def _seam(knot, seam_id):
    for seam in knot["seams"]:
        if seam["id"] == seam_id:
            return seam
    raise KeyError(seam_id)


def _move(seam, status, reason=None, allow_tombstoned=False):
    if seam["status"] == status:
        return
    if seam["status"] == TOMBSTONED and status == OPEN and allow_tombstoned:
        return
    if status == REFUTED or (seam["status"], status) in ALLOWED:
        seam["status"], seam["reason"] = status, reason
        return
    raise ValueError(f"seam {seam['id']}: {seam['status']} to {status} is not allowed")


def open(pin, seams):
    """Knot rev 1: every seam OPEN, ring 1. Called once by the find step."""
    knot = {"patch": pin["patch"], "rev": 1, "seams": [], "moves": [], "stations": [], "ring": 1}
    for seam in seams:
        seam = dict(seam)
        seam.update(status=OPEN, reason=None, before=seam.get("before"), after=None, ring=seam.get("ring", 1))
        knot["seams"].append(seam)
    return _store(knot)


def _revise(knot):
    new = copy.deepcopy(knot)
    new["rev"] = knot["rev"] + 1
    return new


def _store(knot):
    STORE.put("isis/knot/" + knot["patch"], {k: v for k, v in copy.deepcopy(knot).items() if k != "_saved"})
    return knot


def extend(knot, new_seams, ring):
    """New seams OPEN. Past RINGS the run stops with ring-limit."""
    if ring > RINGS:
        raise Stop("ring-limit", f"ring {ring} is past {RINGS}")
    new = _revise(knot)
    have = {s["id"] for s in new["seams"]}
    for seam in new_seams:
        if seam["id"] in have:
            continue
        seam = dict(seam, status=OPEN, reason=None, ring=ring, after=None)
        new["seams"].append(seam)
    new["ring"] = max(new["ring"], ring)
    return _store(new)


def extend_moves(knot, moves, stations):
    new = _revise(knot)
    new["moves"], new["stations"] = copy.deepcopy(moves), copy.deepcopy(stations)
    moved = {sid: m["id"] for m in moves for sid in m.get("seams", [])}
    for seam in new["seams"]:
        seam["move"] = moved.get(seam["id"])
    return _store(new)


def tie(knot, seam_id, before, after):
    new = _revise(knot)
    seam = _seam(new, seam_id)
    seam["before"], seam["after"] = before, after
    _move(seam, TIED)
    return _store(new)


def tombstone(knot, seam_id, old_rev, bytes_ref, reason, dependents, trigger, test_id):
    new = _revise(knot)
    seam = _seam(new, seam_id)
    seam["tombstone"] = dict(old_rev=old_rev, bytes_ref=bytes_ref, reason=reason,
                             dependents=list(dependents), trigger=trigger, test_id=test_id)
    _move(seam, TOMBSTONED)
    return _store(new)


def reopen(knot, seam_ids, reason, allow_tombstoned=False):
    """OPEN seams are skipped. A TOMBSTONED seam raises unless the flag is set (heal and tie only)."""
    new = _revise(knot)
    for seam_id in seam_ids:
        seam = _seam(new, seam_id)
        if seam["status"] == OPEN:
            seam["reason"] = reason or seam.get("reason")
            continue
        if seam["status"] == TOMBSTONED and not allow_tombstoned:
            raise ValueError(f"seam {seam_id} is TOMBSTONED; reopening needs allow_tombstoned")
        if seam["status"] == TOMBSTONED:
            seam["old_tombstone"] = seam.get("tombstone")
        seam["status"], seam["reason"] = OPEN, reason
    return _store(new)


def refute(knot, cause):
    new = _revise(knot)
    for seam in new["seams"]:
        if seam["status"] == OPEN:
            seam["status"], seam["reason"] = REFUTED, cause
    return _store(new)


def tombstone_records(knot):
    """Every tombstone record of the branch, so the judge and the close step see all stations."""
    return [dict(seam=s["id"], **s["tombstone"]) for s in knot["seams"] if s.get("tombstone")
            and s["status"] == TOMBSTONED]


def close(knot):
    moves = {m["id"]: m for m in knot["moves"]}
    for seam in knot["seams"]:
        removal = moves.get(seam.get("move"), {}).get("kind") == "remove"
        if seam["status"] not in (TIED, TOMBSTONED):
            raise Stop("open-seam", f"{seam['id']} is {seam['status']}")
        if removal and seam["status"] != TOMBSTONED:
            raise Stop("open-seam", f"removal seam {seam['id']} has no tombstone")
        if seam["status"] == TOMBSTONED:
            record = seam.get("tombstone") or {}
            if not record.get("test_id") or not record.get("old_rev"):
                raise Stop("open-seam", f"{seam['id']} has no qualified tombstone record")
    new = _revise(knot)
    new["closed"] = True
    return _store(new)
