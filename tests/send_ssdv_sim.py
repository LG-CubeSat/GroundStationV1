#!/usr/bin/env python3
"""Send 214-byte SSDV packets to the GS_SIM_RF UDP downlink."""

import argparse
from pathlib import Path
import socket
import struct
import time
import zlib


PACKET_SIZE = 214
PROFILE_HEADER = struct.pack(">BB6xII", 1, 2, 1, PACKET_SIZE)


def make_frame(packet: bytes, sequence: int) -> bytes:
    body = PROFILE_HEADER + packet
    header = struct.pack(
        ">HHH",
        0x0803,
        0xC000 | (sequence & 0x3FFF),
        len(body) + 3,
    )
    frame = header + body
    return frame + struct.pack(">I", zlib.crc32(frame) & 0xFFFFFFFF)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packets", type=Path, help="214-byte SSDV packet stream")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5600)
    parser.add_argument("--interval", type=float, default=0.02)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or args.interval < 0:
        parser.error("port must be 1-65535 and interval must be nonnegative")

    stream = args.packets.read_bytes()
    if not stream or len(stream) % PACKET_SIZE != 0:
        parser.error(f"packet stream must be a nonempty multiple of {PACKET_SIZE} bytes")

    packet_count = len(stream) // PACKET_SIZE
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as radio:
        for sequence, offset in enumerate(range(0, len(stream), PACKET_SIZE)):
            radio.sendto(
                make_frame(stream[offset:offset + PACKET_SIZE], sequence),
                (args.host, args.port),
            )
            if args.interval:
                time.sleep(args.interval)
    print(f"Sent {packet_count} SSDV packets to {args.host}:{args.port}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
