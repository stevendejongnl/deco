"""Operations that each use one connection to the router."""
import functools

from deco import config as settings
from deco import mesh, ssh
from deco.guard import Guard

RENAME_BATCH = 5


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

    def change(self, operation, *arguments):
        """Run one write, wait for the router, then read the client list back."""
        with self.open_session(self.config, self.guard) as session:
            result = operation(session.call, *arguments, self.guard.record_write)
        settled = self.settle()
        rows = self.run(mesh.client_rows) if settled else []
        return result, settled, rows

    def rename_batch(self, names):
        result, settled, rows = self.change(mesh.rename_clients, names)
        stored = {mesh.normalize_mac(row["mac"]): mesh.decode_name(row.get("name"))
                  for row in rows}
        wrong = [item["mac"] for item in result
                 if stored.get(mesh.normalize_mac(item["mac"])) != item["requested"]]
        return {"renamed": result, "settled": settled, "not_stored": wrong}

    def rename(self, names):
        """Rename clients. names maps a MAC to its new name.

        The router stops reading a large request, so this writes a few clients
        at a time and stops at the first batch that does not stick.
        """
        total = {"renamed": [], "settled": True, "not_stored": []}
        items = list(names.items())
        for start in range(0, len(items), RENAME_BATCH):
            batch = self.rename_batch(dict(items[start:start + RENAME_BATCH]))
            total["renamed"] += batch["renamed"]
            total["settled"] = batch["settled"]
            total["not_stored"] += batch["not_stored"]
            if total["not_stored"] or not total["settled"]:
                break
        return total

    def remove(self, macs):
        result, settled, rows = self.change(mesh.remove_clients, macs)
        left = {mesh.normalize_mac(row["mac"]) for row in rows}
        return {"removed": result, "settled": settled,
                "still_listed": [mac for mac in result if mesh.normalize_mac(mac) in left]}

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
