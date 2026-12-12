"""Packet framing of the Deco app protocol (TMP with business version 2).

Adapted from pydeco (https://github.com/mthsg/pydeco), MIT License,
Copyright (c) 2026 mthsg. See LICENSE.
"""
import struct
import zlib
from dataclasses import dataclass

from deco.errors import DecoError

CHECKSUM_PLACEHOLDER = 0x5A6B7C8D
TYPE_HEARTBEAT = 4
TYPE_ACKNOWLEDGE = 2
TYPE_DATA = 5
HEARTBEAT_REPLY = bytes([1, 1, TYPE_HEARTBEAT, 0])
BUSINESS_VERSION = 2
PUSH = 2
PULL = 4
RESPONSE = 5
BUSINESS_HEADER = ">BBHBBHIII"


@dataclass(frozen=True)
class BusinessPacket:
    opcode: int
    packet_type: int
    error: int
    transaction: int
    total: int
    body: bytes


def transport_packet(payload, sequence):
    header = struct.pack(">BBBBHBBI", 1, 1, TYPE_DATA, 0, len(payload), 0, 0, sequence)
    checksum = zlib.crc32(header + struct.pack(">I", CHECKSUM_PLACEHOLDER) + payload)
    return header + struct.pack(">I", checksum) + payload


def business_packet(opcode, packet_type, body, transaction, offset=0):
    checksum = zlib.crc32(body) if body else 0
    header = struct.pack(BUSINESS_HEADER, 1, BUSINESS_VERSION, opcode, packet_type, 0,
                         transaction, checksum, len(body), offset)
    return header + body


def parse_business(payload):
    fields = struct.unpack_from(BUSINESS_HEADER, payload, 0)
    _, _, opcode, packet_type, error, transaction, _, total, _ = fields
    body = payload[struct.calcsize(BUSINESS_HEADER):]
    return BusinessPacket(opcode, packet_type, error, transaction, total, body)


def read_exactly(channel, size):
    received = b""
    while len(received) < size:
        chunk = channel.recv(size - len(received))
        if not chunk:
            raise DecoError(f"channel closed after {len(received)} of {size} bytes")
        received += chunk
    return received


def read_payload(channel):
    """Return the payload of the next data packet and answer heartbeats."""
    while True:
        head = read_exactly(channel, 4)
        packet_type = head[2]
        if packet_type == TYPE_DATA:
            header = head + read_exactly(channel, 12)
            return read_exactly(channel, struct.unpack(">H", header[4:6])[0])
        if packet_type == TYPE_HEARTBEAT:
            channel.sendall(HEARTBEAT_REPLY)
        elif packet_type != TYPE_ACKNOWLEDGE:
            raise DecoError(f"unexpected packet type {packet_type}")
