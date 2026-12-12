"""Operations that each use one connection to the router."""
import functools

from deco import config as settings
from deco import mesh, ssh
from deco.guard import Guard


class Service:
    def __init__(self, config, guard, open_session=ssh.open_session,
                 is_open=ssh.port_is_open):
        self.config = config
        self.guard = guard
        self.open_session = open_session
        self.is_open = is_open

    def run(self, operation, *arguments):
        with self.open_session(self.config, self.guard) as session:
            return operation(session.call, *arguments)

    def nodes(self):
        return self.run(mesh.list_nodes)

    def clients(self):
        return self.run(mesh.list_clients)

    def client(self, mac):
        return self.run(mesh.find_client, mac)

    def settle(self):
        return self.guard.wait_until_settled(
            functools.partial(self.is_open, self.config.host))

    def rename(self, mac, name):
        """Rename a client, wait for the router, then read the name back."""
        with self.open_session(self.config, self.guard) as session:
            result = mesh.rename_clients(session.call, {mac: name}, self.guard.record_write)[0]
        settled = self.settle()
        stored = mesh.decode_name(self.client(mac).get("name")) if settled else None
        return {**result, "settled": settled, "stored": stored}

    def prefer(self, mac, node=None):
        """Change the preferred node, wait for the router, then read the result back."""
        with self.open_session(self.config, self.guard) as session:
            result = mesh.set_preference(session.call, mac, node, self.guard.record_write)
        settled = self.settle()
        stored = self.client(mac).get("link_priority") if settled else None
        return {**result, "settled": settled, "stored": stored}


def default_service():
    config = settings.load()
    return Service(config, Guard(config.state_directory))
