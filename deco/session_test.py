import json

from deco import protocol
from deco.protocol_test import Channel
from deco.session import Session


def reply(body, total, transaction=0):
    header = protocol.business_packet(0x4012, protocol.RESPONSE, body, transaction)
    patched = header[:12] + total.to_bytes(4, "big") + header[16:]
    return protocol.transport_packet(patched, 1)


def test_call_wraps_params_and_joins_fragments():
    document = json.dumps({"error_code": 0, "result": {"value": 1}}).encode()
    first, rest = document[:10], document[10:]
    channel = Channel(reply(first, len(document)) + reply(rest, len(document)))
    result = Session(channel, clock=lambda: 2.0).call(0x4012, {"a": 1})
    request = protocol.parse_business(channel.sent[0][16:])
    assert result == {"value": 1}
    assert json.loads(request.body) == {"config_version": 2000, "params": {"a": 1}}
    assert protocol.parse_business(channel.sent[1][16:]).packet_type == protocol.PULL
