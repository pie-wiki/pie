"""Built-in auth backend: a passwd-style flat file, no database.

One user per line, colon separated, like /etc/passwd or htpasswd:

    username:password_hash:groups

``password_hash`` is a werkzeug hash (scrypt by default), e.g.
``scrypt:32768:8:1$salt$hex``. The hash itself contains colons, so a line is
parsed as: everything before the first colon is the username, everything after
the last colon is the groups, and the middle is the hash (neither usernames nor
group names may contain a colon). ``groups`` is a comma-separated list
(e.g. ``admin,editors``) and may be empty. A hash starting with '!' marks a
disabled account, as in /etc/shadow. Blank lines and lines starting with '#'
are ignored.

The file is re-read whenever it changes (mtime, inode or size), so edits made
by the CLI (``pie-wiki user ...``) or by hand take effect without a restart.
Writes go to a temp file that is then renamed over the original, so readers
never see a half-written file.
"""
import logging
import os
import re
import tempfile
import threading

from werkzeug.security import check_password_hash, generate_password_hash

from . import AuthBackend, User

log = logging.getLogger(__name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
GROUP_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")

# Checked against when the username is unknown, so a failed login takes the
# same time whether or not the user exists (no username enumeration).
_DUMMY_HASH = generate_password_hash("pie-dummy-password")


class PasswdEntry:
    __slots__ = ("username", "pw_hash", "groups")

    def __init__(self, username, pw_hash, groups):
        self.username = username
        self.pw_hash = pw_hash
        self.groups = groups

    @property
    def disabled(self):
        return self.pw_hash.startswith("!")

    def to_line(self):
        return f"{self.username}:{self.pw_hash}:{','.join(sorted(self.groups))}"


class PasswdFileBackend(AuthBackend):
    name = "local"

    def __init__(self, path):
        self.path = path
        self._lock = threading.Lock()
        self._mtime = None
        self._entries = {}

    # --- reading -----------------------------------------------------------

    def _load(self):
        """Return the user table, re-reading the file if it has changed."""
        try:
            st = os.stat(self.path)
            mtime = (st.st_mtime_ns, st.st_ino, st.st_size)
        except FileNotFoundError:
            self._mtime, self._entries = None, {}
            return self._entries
        if mtime != self._mtime:
            entries = {}
            with open(self.path, encoding="utf-8") as f:
                for lineno, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    username, _, rest = line.partition(":")
                    pw_hash, _, groups = rest.rpartition(":")
                    if not USERNAME_RE.match(username) or not pw_hash:
                        log.warning("%s:%d: malformed entry, skipped", self.path, lineno)
                        continue
                    groups = {g for g in groups.split(",") if g}
                    entries[username] = PasswdEntry(username, pw_hash, groups)
            self._mtime, self._entries = mtime, entries
        return self._entries

    def _user(self, entry):
        return User(entry.username, self.name, entry.groups)

    def authenticate(self, username, password):
        with self._lock:
            entry = self._load().get(username)
        if entry is None or entry.disabled:
            check_password_hash(_DUMMY_HASH, password)
            return None
        if not check_password_hash(entry.pw_hash, password):
            return None
        return self._user(entry)

    def get_user(self, username):
        with self._lock:
            entry = self._load().get(username)
        if entry is None or entry.disabled:
            return None
        return self._user(entry)

    def list_users(self):
        with self._lock:
            return sorted(self._load().values(), key=lambda e: e.username)

    # --- writing (used by the CLI; could back an admin UI later) ------------

    def _save(self, entries):
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, prefix=".passwd.")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("# Pie passwd file: username:hash:groups\n")
                f.write("# Manage with `pie-wiki user ...`; do not commit to git.\n")
                for entry in sorted(entries.values(), key=lambda e: e.username):
                    f.write(entry.to_line() + "\n")
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except BaseException:
            os.unlink(tmp)
            raise
        self._mtime = None  # force a re-read on next access

    def _modify(self, fn):
        with self._lock:
            entries = dict(self._load())
            fn(entries)
            self._save(entries)

    def add_user(self, username, password, groups=()):
        if not USERNAME_RE.match(username):
            raise ValueError("username may only contain letters, digits, '_', '.', '-'")
        groups = set(groups)
        bad = [g for g in groups if not GROUP_RE.match(g)]
        if bad:
            raise ValueError(f"invalid group name(s): {', '.join(bad)}")

        def fn(entries):
            if username in entries:
                raise ValueError(f"user {username!r} already exists")
            entries[username] = PasswdEntry(
                username, generate_password_hash(password), groups)
        self._modify(fn)

    def set_password(self, username, password):
        def fn(entries):
            self._require(entries, username).pw_hash = generate_password_hash(password)
        self._modify(fn)

    def set_groups(self, username, groups):
        def fn(entries):
            self._require(entries, username).groups = set(groups)
        self._modify(fn)

    def set_disabled(self, username, disabled):
        def fn(entries):
            entry = self._require(entries, username)
            if disabled and not entry.disabled:
                entry.pw_hash = "!" + entry.pw_hash
            elif not disabled and entry.disabled:
                entry.pw_hash = entry.pw_hash[1:]
        self._modify(fn)

    def delete_user(self, username):
        def fn(entries):
            self._require(entries, username)
            del entries[username]
        self._modify(fn)

    @staticmethod
    def _require(entries, username):
        if username not in entries:
            raise KeyError(f"no such user {username!r}")
        return entries[username]
