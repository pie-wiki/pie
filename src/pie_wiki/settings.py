"""Site configuration, loaded from <data dir>/config.yaml (or $PIE_CONFIG)."""
import copy
import os

import yaml

DEFAULTS = {
    "site_name": "Pie Wiki",
    "theme": "default",
    "pages_dir": "pages",
    "superusers": ["@admin"],
    "permissions": {
        "read": ["*"],
        "create": ["@*"],
        "edit": ["@*"],
        "delete": ["@admin"],
        "admin": ["@admin"],
    },
}


def load(path):
    cfg = copy.deepcopy(DEFAULTS)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        if not isinstance(data, dict):
            raise ValueError(f"{path}: must be a mapping")
        unknown = set(data) - set(DEFAULTS)
        if unknown:
            raise ValueError(f"{path}: unknown setting(s): {', '.join(sorted(unknown))}")
        perms = data.pop("permissions", None) or {}
        cfg.update(data)
        cfg["permissions"].update(perms)  # per-action override of the defaults
    return cfg
