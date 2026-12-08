#!/usr/bin/env python3
import sys
import os

# ===================== SESSION 1 =====================
BLOCK_SIZE = 512
MAGIC = b"4348PRJ3"
MIN_DEGREE = 10
MAX_KEYS = 2 * MIN_DEGREE - 1      # 19
MAX_CHILDREN = 2 * MIN_DEGREE      # 20
MAX_U64 = 2**64 - 1


def die(msg):
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def to_u64(s, what):
    try:
        n = int(s)
    except ValueError:
        die(f"{what} '{s}' is not an integer")
    if n < 0 or n > MAX_U64:
        die(f"{what} '{s}' must be an unsigned 64-bit integer")
    return n


class Header:
    def __init__(self, root=0, next_block=1):
        self.root = root
        self.next_block = next_block

    def to_bytes(self):
        data = MAGIC + self.root.to_bytes(8, "big") + self.next_block.to_bytes(8, "big")
        return data.ljust(BLOCK_SIZE, b"\x00")

    @staticmethod
    def from_bytes(data):
        root = int.from_bytes(data[8:16], "big")
        next_block = int.from_bytes(data[16:24], "big")
        return Header(root, next_block)


def write_header(f, h):
    f.seek(0)
    f.write(h.to_bytes())


def open_index(path):
    if not os.path.isfile(path):
        die(f"index file '{path}' does not exist")
    f = open(path, "r+b")
    data = f.read(BLOCK_SIZE)
    if len(data) < BLOCK_SIZE or data[:8] != MAGIC:
        f.close()
        die(f"'{path}' is not a valid index file")
    return f, Header.from_bytes(data)


def cmd_create(args):
    if len(args) != 1:
        die("usage: project3 create <index file>")
    path = args[0]
    if os.path.exists(path):
        die(f"'{path}' already exists")
    with open(path, "xb") as f:
        f.write(Header().to_bytes())


# ===================== DISPATCH =====================
COMMANDS = {"create": cmd_create}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        die("usage: project3 <" + "|".join(COMMANDS) + "> ...")
    COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
