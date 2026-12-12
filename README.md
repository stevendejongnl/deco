# deco

Client, command line and MCP server for a TP-Link Deco mesh. It talks to the router on the local
network with the protocol of the Android app, so it can do things the web portal cannot, such as
choosing the preferred Deco of a client.

## Status

Offline tests pass. Login, listing, pinning, renaming and removing have been run against one mesh
in access point mode.

- A pin is stored at once, but a client moves only when it reconnects, and some still do not.
- The client list is the same for every node: the `device_mac` filter is ignored.
- The router stops reading a large request. Renames are sent five at a time.
- Reads can time out for a while after a write. Run the command again.
- A rebooted Deco can present a new SSH host key. If you know it rebooted, delete the `host-key`
  file in the state directory.

## Protocol

1. SSH to port 20001 of the main Deco. The user name is the SHA-1 (hex) of the TP-Link account
   email, the password is the account password.
2. A `direct-tcpip` channel to `127.0.0.1:20002`.
3. Numbered requests with a JSON body.

| Opcode | Use |
|--------|-----|
| 0x400F | Deco units in the mesh |
| 0x4012 | Client list |
| 0x4013 | Change clients: name, `link_priority` (the preferred Deco) |
| 0x4090 | Remove offline clients from the list |

## Setup

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Set these in the environment or in `~/.env`:

| Setting | Meaning |
|---------|---------|
| `DECO_HOST` | Address of the main Deco |
| `DECO_TPLINK_EMAIL` | Email of the TP-Link account |
| `DECO_PASSWORD` | Password of the TP-Link account |
| `DECO_HOST_KEY` | Optional SHA-256 (hex) of the SSH host key; otherwise the first one seen is kept |

## Use

```
.venv/bin/python -m deco.cli nodes
.venv/bin/python -m deco.cli clients
.venv/bin/python -m deco.cli pin AA-BB-CC-00-00-01 "Attic"
.venv/bin/python -m deco.cli unpin AA-BB-CC-00-00-01
.venv/bin/python -m deco.cli rename AA-BB-CC-00-00-01 "Attic lamp"
.venv/bin/python -m deco.cli rename-file names.json   # {"MAC": "name", ...}
.venv/bin/python -m deco.cli remove AA-BB-CC-00-00-01
claude mcp add -s user deco -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

MCP tools: `deco_nodes`, `deco_clients`, `deco_client`, `deco_pin_client`, `deco_unpin_client`, `deco_rename_client`, `deco_remove_clients`.

## Safety

- One login attempt. The router reportedly locks SSH after repeated failures, so after a refused
  login nothing connects until you run `python -m deco.cli unlock`.
- After a write the router can close the port for a minute or more. The write tools wait for it
  to return and then read the value back.
- TP-Link can change or close this interface in a firmware update.

## Tests

```
.venv/bin/pip install pytest
.venv/bin/python -m pytest
```

## License

Copyright (c) 2026 Steven de Jong. GNU Affero General Public License v3.0 only, see `LICENSE`.
The borrowed parts keep their MIT notices in `THIRD_PARTY_LICENSES`.

## Credits

The framing is adapted from [pydeco](https://github.com/mthsg/pydeco) (MIT, mthsg). The handling
of the pause after a write follows [deco-local](https://github.com/ukbodypilot/deco-local)
(MIT, ukbodypilot). Not affiliated with TP-Link.
