import contextlib

import pytest

from deco.config import Config
from deco.errors import DecoError
from deco.guard import Guard
from deco.guard_test import Time
from deco.mesh_test import MAC, Router
from deco.service import Service


class Session:
    def __init__(self, router):
        self.call = router.call


def test_prefer_reads_back_after_the_router_settles(tmp_path):
    router = Router({"mac": MAC, "link_priority": {"device_auto": True}})
    time = Time()

    @contextlib.contextmanager
    def open_session(config, guard):
        guard.check()
        yield Session(router)

    service = Service(Config("router", "e", "p", "", tmp_path),
                      Guard(tmp_path, time.clock, time.sleep), open_session, lambda host: True)
    result = service.prefer(MAC, "Attic")
    assert result["settled"]
    assert result["requested"]["device_id"] == "node-1"


def test_a_failed_lookup_leaves_no_write_marker(tmp_path):
    router = Router({"mac": MAC})

    @contextlib.contextmanager
    def open_session(config, guard):
        yield Session(router)

    guard = Guard(tmp_path)
    service = Service(Config("router", "e", "p", "", tmp_path), guard, open_session)
    with pytest.raises(DecoError):
        service.prefer(MAC, "Cellar")
    guard.check()
    assert router.writes == []
