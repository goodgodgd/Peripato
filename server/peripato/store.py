"""The server's own small JSON files (data/shares.json, data/settings.json): read, and replace in one rename.

A missing file is the empty default. A file that is there but cannot be read as the expected JSON is an error
(BrokenFile), never the default: falling back would hide it, and the next write would replace every entry in it
with just the new one (all share links gone, the hidden voices back).
"""
import json


class BrokenFile(RuntimeError):
    """A data file exists but is not the JSON it should be. Fix or remove it; nothing is written over it."""


def read(path, default):
    """The parsed file, `default` when there is none. The value must have the type of `default` (dict, list)."""
    try:
        text = path.read_text(encoding='utf-8')
    except FileNotFoundError:
        return default
    except (OSError, UnicodeDecodeError) as e:   # UnicodeDecodeError is a ValueError: callers must not take it for theirs
        raise BrokenFile('%s cannot be read: %s' % (path, e)) from e
    try:
        value = json.loads(text)
    except ValueError as e:
        raise BrokenFile('%s is not valid JSON (%s); fix or remove it' % (path, e)) from e
    if not isinstance(value, type(default)):
        raise BrokenFile('%s holds a %s, not a %s; fix or remove it'
                         % (path, type(value).__name__, type(default).__name__))
    return value


def write(path, value):
    """Write beside the file, then rename over it: a reader sees the old file or the new one, never half."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.part')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding='utf-8')
    tmp.replace(path)
