import struct
import zlib

import pytest

from deco import protocol
from deco.errors import DecoError


class Channel:
    def __init__(self, incoming):
        self.incoming = bytearray(incoming)
        self.sent = []

    def recv(self, size):
        chunk = bytes(self.incoming[:size])
        del self.incoming[:size]
        return chunk

    def sendall(self, data):
        self.sent.append(data)


def test_transport_checksum_is_computed_over_the_placeholder():
    packet = protocol.transport_packet(b"abc", 7)
    placeholder = struct.pack(">I", protocol.CHECKSUM_PLACEHOLDER)
    assert struct.unpack(">I", packet[12:16])[0] == zlib.crc32(packet[:12] + placeholder + b"abc")


def test_business_packet_round_trip():
    packet = protocol.parse_business(protocol.business_packet(0x4012, 2, b"{}", 3))
    assert (packet.opcode, packet.transaction, packet.body) == (0x4012, 3, b"{}")


def test_read_payload_answers_heartbeats():
    channel = Channel(bytes([1, 1, 4, 0]) + protocol.transport_packet(b"data", 1))
    assert protocol.read_payload(channel) == b"data"
    assert channel.sent == [protocol.HEARTBEAT_REPLY]


def test_closed_channel_is_reported():
    with pytest.raises(DecoError):
        protocol.read_payload(Channel(b""))
