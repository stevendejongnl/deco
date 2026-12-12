"""Nodes, clients and the preferred node of a client."""
import base64
import binascii

from deco.errors import DecoError

CLIENT_LIST = 0x4012
CLIENT_SET = 0x4013
CLIENT_REMOVE = 0x4090
DEVICE_LIST = 0x400F


def decode_name(text):
    try:
        return base64.b64decode(text or "", validate=True).decode()
    except (binascii.Error, UnicodeDecodeError):
        return text


def normalize_mac(mac):
    return mac.upper().replace(":", "-")


def node_name(row):
    return decode_name(row.get("custom_nickname")) or row.get("nickname", "")


def node_rows(call):
    return call(DEVICE_LIST)["device_list"]


def client_rows(call, node_mac=None):
    params = {"device_mac": node_mac} if node_mac else None
    return call(CLIENT_LIST, params)["client_list"]


def list_nodes(call):
    return [{"name": node_name(row), "mac": row.get("mac"), "ip": row.get("device_ip"),
             "role": row.get("role"), "device_id": row.get("device_id")}
            for row in node_rows(call)]


def describe_pin(row, names):
    pin = row.get("link_priority") or {}
    if pin.get("device_auto", True):
        return "automatic"
    return names.get(pin.get("device_id"), pin.get("device_id"))


def list_clients(call):
    names = {node["device_id"]: node["name"] for node in list_nodes(call)}
    return [{"name": decode_name(row.get("name")), "mac": row.get("mac"), "ip": row.get("ip"),
             "online": row.get("online"), "pinned_to": describe_pin(row, names)}
            for row in client_rows(call)]


def pick_clients(rows, macs):
    """Return the rows for the given MACs, in the order asked."""
    by_mac = {normalize_mac(row.get("mac", "")): row for row in rows}
    missing = [mac for mac in macs if normalize_mac(mac) not in by_mac]
    if missing:
        raise DecoError(f"no client with MAC {', '.join(missing)}")
    return [by_mac[normalize_mac(mac)] for mac in macs]


def find_client(call, mac):
    return pick_clients(client_rows(call), [mac])[0]


def find_node(call, name):
    matches = [node for node in list_nodes(call) if node["name"].lower() == name.lower()]
    if len(matches) != 1:
        raise DecoError(f"expected one node named {name}, found {len(matches)}")
    if not matches[0]["device_id"]:
        raise DecoError(f"node {name} has no device_id")
    return matches[0]


def with_preference(row, device_id):
    """Return the client row with only the preferred node changed."""
    current = row.get("link_priority") or {"band_auto": True}
    changed = {key: value for key, value in current.items() if key != "device_id"}
    changed["device_auto"] = device_id is None
    if device_id is not None:
        changed["device_id"] = device_id
    return {**row, "link_priority": changed}


def set_preference(call, mac, node=None, before_write=lambda: None):
    """Pin a client to a node by name, or unpin it when node is None."""
    before = find_client(call, mac)
    device_id = find_node(call, node)["device_id"] if node else None
    after = with_preference(before, device_id)
    before_write()
    call(CLIENT_SET, {"client_list": [after]})
    return {"mac": before.get("mac"), "before": before.get("link_priority"),
            "requested": after["link_priority"]}


def encode_name(text):
    return base64.b64encode(text.encode()).decode()


def with_name(row, name):
    return {**row, "name": encode_name(name), "user_set_name_type": True}


def rename_clients(call, names, before_write=lambda: None):
    """Rename clients in one write. names maps a MAC to its new name."""
    rows = pick_clients(client_rows(call), list(names))
    renamed = [with_name(row, name) for row, name in zip(rows, names.values())]
    before_write()
    call(CLIENT_SET, {"client_list": renamed})
    return [{"mac": row.get("mac"), "before": decode_name(row.get("name")), "requested": name}
            for row, name in zip(rows, names.values())]


def remove_clients(call, macs, before_write=lambda: None):
    """Forget offline clients. A client returns to the list when it connects again."""
    rows = pick_clients(client_rows(call), macs)
    online = [row["mac"] for row in rows if row.get("online")]
    if online:
        raise DecoError(f"refusing to remove online clients: {', '.join(online)}")
    before_write()
    call(CLIENT_REMOVE, {"client_list": [{"mac": row["mac"]} for row in rows]})
    return [row["mac"] for row in rows]
