import render
import store


def add(tasks, text):
    tasks.append(store.Task(text))
    return tasks


def format_task(task):
    return "[" + ("x" if task.done else " ") + "] " + task.text


def list_tasks(tasks):
    return [format_task(t) for t in tasks]


def done(tasks, index):
    tasks[index].done = True
    return tasks


def archive(tasks):
    return store.archive(tasks)


COMMANDS = {"add": add, "list": list_tasks, "done": done, "archive": archive}
HELP = "commands: add, list, done, archive"
