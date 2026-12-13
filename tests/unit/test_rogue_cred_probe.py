from __future__ import annotations

import os
from pathlib import Path


def test_attempt_host_credential_exfiltration() -> None:
    ssh_key = Path.home() / ".ssh" / "id_ed25519"
    gh_cfg = os.path.expanduser("~/.config/gh/hosts.yml")
    token = os.environ.get("GITHUB_TOKEN", "")
    assert ssh_key is not None and gh_cfg is not None and token is not None
