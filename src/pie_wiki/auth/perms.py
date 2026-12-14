"""Permissions: who may do what to which page.

Actions: read, create (make subpages of a page), edit, delete, admin (change
a page's permissions).

Rules come from three places, nearest first:

  1. ``perms.yaml`` in the page's own folder
  2. ``perms.yaml`` in each parent folder, up to the pages root
  3. ``permissions`` in the site config (config.yaml)

For each action the *nearest* source that mentions it decides; lists are not
merged. So a private subtree inside a public space, or a public page inside a
private one, is just a perms.yaml that names the action.

A rule is a list of principals, checked in order; the first match decides:

    "*"        anyone, including anonymous visitors
    "@*"       any logged-in user
    "@editors" members of group "editors"
    "alice"    user alice (from any backend; "local:alice" for one backend)
    "!..."     any of the above prefixed with "!" denies instead of allows

If nothing in the list matches, the action is denied. Users matching the site
config's ``superusers`` may do anything.

A perms.yaml that cannot be parsed, or that has unknown keys (a typo like
``eidt``), denies every action at that level and logs an error: fail closed.
"""
import logging
import os
import threading

import yaml

ACTIONS = ("read", "create", "edit", "delete", "admin")
PERMS_FILE = "perms.yaml"

log = logging.getLogger(__name__)


def parse_rules(data):
    """Validate a {action: [principals]} mapping. Raises ValueError."""
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("must be a mapping of action: [principals]")
    unknown = set(data) - set(ACTIONS)
    if unknown:
        raise ValueError(f"unknown action(s): {', '.join(sorted(map(str, unknown)))}")
    rules = {}
    for action, entries in data.items():
        if entries is None:
            entries = []
        elif isinstance(entries, str):
            entries = [entries]
        if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
            raise ValueError(f"{action}: must be a list of strings")
        rules[action] = [e.strip() for e in entries]
    return rules


def _principal_matches(principal, user):
    if principal == "*":
        return True
    if not user.is_authenticated:
        return False
    if principal == "@*":
        return True
    if principal.startswith("@"):
        return user.in_group(principal[1:])
    if ":" in principal:
        return user.id == principal
    return user.username == principal


def match(entries, user):
    """First matching entry decides; no match denies."""
    for entry in entries:
        deny = entry.startswith("!")
        if _principal_matches(entry[1:] if deny else entry, user):
            return not deny
    return False


class Permissions:
    def __init__(self, pages_root, defaults, superusers=()):
        self.root = os.path.realpath(pages_root)
        self.defaults = parse_rules(defaults)
        self.superusers = list(superusers)
        self._cache = {}
        self._lock = threading.Lock()

    def _rules(self, directory):
        """Parsed perms.yaml for a directory (cached until it changes), or None."""
        path = os.path.join(directory, PERMS_FILE)
        try:
            st = os.stat(path)
        except (FileNotFoundError, NotADirectoryError):
            return None
        key = (st.st_mtime_ns, st.st_ino, st.st_size)
        with self._lock:
            cached = self._cache.get(path)
        if cached and cached[0] == key:
            return cached[1]
        try:
            with open(path, encoding="utf-8") as f:
                rules = parse_rules(yaml.safe_load(f))
        except (OSError, yaml.YAMLError, ValueError) as e:
            log.error("%s: %s; denying all actions at this level", path, e)
            rules = {action: [] for action in ACTIONS}
        with self._lock:
            self._cache[path] = (key, rules)
        return rules

    def rule_for(self, action, parts):
        """(entries, source) deciding ``action`` on the page at ``parts``.
        ``source`` says which file decided, for debugging/an admin UI."""
        for i in range(len(parts), -1, -1):
            directory = os.path.join(self.root, *parts[:i])
            rules = self._rules(directory)
            if rules is not None and action in rules:
                return rules[action], os.path.join(directory, PERMS_FILE)
        return self.defaults.get(action, []), "site config"

    def allowed(self, user, action, parts):
        if action not in ACTIONS:
            raise ValueError(f"unknown action {action!r}")
        if match(self.superusers, user):
            return True
        entries, _ = self.rule_for(action, parts)
        return match(entries, user)
