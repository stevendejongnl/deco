import os
from dataclasses import dataclass, field
from pathlib import Path

from deco.errors import DecoError


@dataclass(frozen=True)
class Config:
    host: str
    email: str
    password: str = field(repr=False)
    host_key: str
    state_directory: Path


def read_environment_file(path):
    if not path.exists():
        return {}
    pairs = (line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)
    return {name.strip(): value.strip().strip("\"'") for name, value in pairs
            if name.startswith("DECO_")}


def load(environment=os.environ, path=Path.home() / ".env"):
    values = {**read_environment_file(path), **environment}
    required = ("DECO_HOST", "DECO_TPLINK_EMAIL", "DECO_PASSWORD")
    missing = [name for name in required if not values.get(name)]
    if missing:
        raise DecoError(f"missing settings: {', '.join(missing)}")
    directory = values.get("DECO_STATE_DIRECTORY") or Path.home() / ".local/state/deco"
    return Config(values["DECO_HOST"], values["DECO_TPLINK_EMAIL"], values["DECO_PASSWORD"],
                  values.get("DECO_HOST_KEY", ""), Path(directory))
