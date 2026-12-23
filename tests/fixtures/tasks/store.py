import json
from dataclasses import dataclass


@dataclass
class Task:
    text: str
    done: bool = False


def save(path, tasks):
    with open(path, "w") as handle:
        json.dump([{"text": t.text, "done": t.done} for t in tasks], handle)


def load(path):
    with open(path) as handle:
        return [Task(d["text"], d["done"]) for d in json.load(handle)]


def archive(tasks):
    return [t for t in tasks if not t.done]


def compact(tasks):
    return archive(tasks)
