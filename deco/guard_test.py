import pytest

from deco.errors import DecoError
from deco.guard import Guard


class Time:
    def __init__(self):
        self.now = 1000.0

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def build(directory):
    time = Time()
    return Guard(directory, time.clock, time.sleep)


def test_failed_login_blocks_until_unlocked(tmp_path):
    guard = build(tmp_path)
    guard.record_login_failure()
    with pytest.raises(DecoError):
        guard.check()
    guard.unlock()
    guard.check()


def test_waits_until_the_port_returns(tmp_path):
    guard = build(tmp_path)
    states = iter([True, False, False, True])
    guard.record_write()
    with pytest.raises(DecoError):
        guard.check()
    assert guard.wait_until_settled(lambda: next(states))
    guard.check()


def test_gives_up_when_the_port_stays_closed(tmp_path):
    guard = build(tmp_path)
    assert not guard.wait_until_settled(lambda: False)


def test_keeps_the_first_host_key(tmp_path):
    guard = build(tmp_path)
    guard.trust_host_key("aa")
    guard.trust_host_key("aa")
    with pytest.raises(DecoError):
        guard.trust_host_key("bb")
