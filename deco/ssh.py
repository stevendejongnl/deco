"""SSH tunnel to the protocol service on the router."""
import contextlib
import hashlib
import socket

import paramiko

from deco.errors import DecoError
from deco.session import Session

SSH_PORT = 20001
SERVICE = ("127.0.0.1", 20002)
ORIGIN = ("127.0.0.1", 54321)
TIMEOUT = 10


def port_is_open(host):
    try:
        socket.create_connection((host, SSH_PORT), timeout=3).close()
    except OSError:
        return False
    return True


def verify_host_key(transport, expected):
    actual = hashlib.sha256(transport.get_remote_server_key().asbytes()).hexdigest()
    if expected and actual != expected.lower():
        raise DecoError(f"unexpected host key: {actual}")


def authenticate(transport, config, guard):
    user = hashlib.sha1(config.email.encode()).hexdigest()
    try:
        transport.auth_password(user, config.password)
    except paramiko.AuthenticationException as error:
        guard.record_login_failure()
        raise DecoError("login refused; no new attempt until unlocked") from error


@contextlib.contextmanager
def open_session(config, guard):
    guard.check()
    transport = paramiko.Transport(socket.create_connection((config.host, SSH_PORT), TIMEOUT))
    try:
        transport.start_client(timeout=TIMEOUT)
        verify_host_key(transport, config.host_key)
        authenticate(transport, config, guard)
        channel = transport.open_channel("direct-tcpip", SERVICE, ORIGIN, timeout=TIMEOUT)
        channel.settimeout(TIMEOUT)
        session = Session(channel)
        session.allocate()
        yield session
    finally:
        transport.close()
