"""Request and response exchange over an open channel."""
import itertools
import json
import time

from deco import protocol
from deco.errors import DecoError

ALLOCATE = 0x0001


class Session:
    def __init__(self, channel, clock=time.time):
        self.channel = channel
        self.clock = clock
        self.sequences = itertools.count(1)
        self.transactions = itertools.count(0)

    def allocate(self):
        self.exchange(ALLOCATE, b"")

    def call(self, opcode, params=None):
        document = {"config_version": int(self.clock() * 1000)}
        if params is not None:
            document["params"] = params
        body = json.dumps(document, separators=(",", ":")).encode()
        return unwrap(self.exchange(opcode, body), opcode)

    def exchange(self, opcode, body):
        transaction = next(self.transactions) & 0xFFFF
        self.send(protocol.business_packet(opcode, protocol.PUSH, body, transaction))
        received = bytearray()
        while True:
            packet = self.receive(transaction, opcode)
            received += packet.body
            if packet.total == 0 or len(received) >= packet.total:
                return bytes(received)
            self.send(protocol.business_packet(
                opcode, protocol.PULL, b"", transaction, len(received)))

    def send(self, payload):
        self.channel.sendall(protocol.transport_packet(payload, next(self.sequences)))

    def receive(self, transaction, opcode):
        while True:
            packet = protocol.parse_business(protocol.read_payload(self.channel))
            if packet.transaction == transaction:
                break
        if packet.error:
            raise DecoError(f"error {packet.error} for opcode {opcode:#06x}")
        if packet.packet_type != protocol.RESPONSE:
            raise DecoError(f"unexpected reply type {packet.packet_type}")
        return packet


def unwrap(raw, opcode):
    if not raw:
        return None
    document = json.loads(raw.decode("utf-8", "replace"))
    if document.get("error_code") not in (None, 0):
        raise DecoError(f"error_code {document['error_code']} for opcode {opcode:#06x}")
    return document.get("result", document)
