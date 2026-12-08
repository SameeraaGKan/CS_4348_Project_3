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


# ===================== SESSION 2 =====================
class Node:
    def __init__(self, block_id, parent=0):
        self.block_id = block_id
        self.parent = parent
        self.num = 0
        self.keys = [0] * MAX_KEYS
        self.values = [0] * MAX_KEYS
        self.children = [0] * MAX_CHILDREN

    def is_leaf(self):
        return self.children[0] == 0

    def to_bytes(self):
        out = bytearray()
        for n in [self.block_id, self.parent, self.num] + self.keys + self.values + self.children:
            out += n.to_bytes(8, "big")
        return bytes(out).ljust(BLOCK_SIZE, b"\x00")

    @staticmethod
    def from_bytes(data):
        total = 3 + 2 * MAX_KEYS + MAX_CHILDREN
        nums = [int.from_bytes(data[i * 8:i * 8 + 8], "big") for i in range(total)]
        node = Node(nums[0], nums[1])
        node.num = nums[2]
        k = 3
        node.keys = nums[k:k + MAX_KEYS]
        node.values = nums[k + MAX_KEYS:k + 2 * MAX_KEYS]
        node.children = nums[k + 2 * MAX_KEYS:]
        return node


def read_node(f, block_id):
    f.seek(block_id * BLOCK_SIZE)
    data = f.read(BLOCK_SIZE)
    if len(data) < BLOCK_SIZE:
        die(f"index file is corrupt (missing block {block_id})")
    return Node.from_bytes(data)


def write_node(f, node):
    f.seek(node.block_id * BLOCK_SIZE)
    f.write(node.to_bytes())


def alloc_node(f, h, parent=0):
    node = Node(h.next_block, parent)
    h.next_block += 1
    write_header(f, h)
    return node


def btree_search(f, h, key):
    block_id = h.root
    while block_id != 0:
        node = read_node(f, block_id)          # only 1 node in memory
        i = 0
        while i < node.num and key > node.keys[i]:
            i += 1
        if i < node.num and key == node.keys[i]:
            return node.values[i]
        if node.is_leaf():
            return None
        block_id = node.children[i]
    return None


def cmd_search(args):
    if len(args) != 2:
        die("usage: project3 search <index file> <key>")
    f, h = open_index(args[0])
    key = to_u64(args[1], "key")
    value = btree_search(f, h, key)
    f.close()
    if value is None:
        die(f"key {key} not found")
    print(f"{key},{value}")


# ===================== DISPATCH =====================
COMMANDS = {"create": cmd_create, "search": cmd_search}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        die("usage: project3 <" + "|".join(COMMANDS) + "> ...")
    COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
