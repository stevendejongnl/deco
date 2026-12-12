import base64

import pytest

from deco import mesh
from deco.errors import DecoError

MAC = "AA-BB-CC-00-00-01"


def encode(text):
    return base64.b64encode(text.encode()).decode()


class Router:
    def __init__(self, *clients):
        self.clients = list(clients)
        self.writes = []

    def call(self, opcode, params=None):
        if opcode == mesh.DEVICE_LIST:
            return {"device_list": [{"nickname": "Attic", "device_id": "node-1"}]}
        if opcode == mesh.CLIENT_LIST:
            return {"client_list": self.clients}
        self.writes.append((opcode, params))


def test_pin_changes_only_the_preference():
    client = {"mac": MAC, "name": encode("lamp"), "online": True}
    router = Router(client)
    mesh.set_preference(router.call, MAC.lower().replace("-", ":"), "attic")
    sent = router.writes[0][1]["client_list"][0]
    assert sent == {**client, "link_priority": {
        "band_auto": True, "device_auto": False, "device_id": "node-1"}}


def test_unpin_keeps_the_band_choice():
    pin = {"band_auto": False, "band": ["x"], "device_auto": False, "device_id": "node-1"}
    changed = mesh.with_preference({"link_priority": pin}, None)
    assert changed["link_priority"] == {"band_auto": False, "band": ["x"], "device_auto": True}


def test_clients_show_names_and_pinned_node():
    pin = {"device_auto": False, "device_id": "node-1"}
    router = Router({"mac": MAC, "name": encode("lamp"), "link_priority": pin})
    listed = mesh.list_clients(router.call)[0]
    assert (listed["name"], listed["pinned_to"]) == ("lamp", "Attic")


def test_rename_sends_an_encoded_name():
    router = Router({"mac": MAC, "name": encode("lamp"), "ip": "x"})
    result = mesh.rename_clients(router.call, {MAC: "Attic lamp"})
    sent = router.writes[0][1]["client_list"][0]
    assert sent == {"mac": MAC, "name": encode("Attic lamp"), "ip": "x",
                    "user_set_name_type": True}
    assert result[0]["before"] == "lamp"


def test_remove_sends_only_addresses():
    router = Router({"mac": MAC, "online": False})
    mesh.remove_clients(router.call, [MAC])
    assert router.writes == [(mesh.CLIENT_REMOVE, {"client_list": [{"mac": MAC}]})]


def test_remove_refuses_an_online_client():
    router = Router({"mac": MAC, "online": True})
    with pytest.raises(DecoError):
        mesh.remove_clients(router.call, [MAC])
    assert router.writes == []
