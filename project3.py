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


# ===================== SESSION 3 =====================
def split_child(f, h, x, i):
    """Split x's full child i. Holds at most x, y, z (3 nodes)."""
    t = MIN_DEGREE
    y = read_node(f, x.children[i])
    z = alloc_node(f, h, parent=x.block_id)

    # top t-1 keys/values of y move to z
    z.num = t - 1
    for j in range(t - 1):
        z.keys[j] = y.keys[j + t]
        z.values[j] = y.values[j + t]
    if not y.is_leaf():
        for j in range(t):
            z.children[j] = y.children[j + t]

    mid_key, mid_val = y.keys[t - 1], y.values[t - 1]

    # clear the moved slots in y
    for j in range(t - 1, MAX_KEYS):
        y.keys[j] = 0
        y.values[j] = 0
    for j in range(t, MAX_CHILDREN):
        y.children[j] = 0
    y.num = t - 1

    # make room in x for z and the middle key
    for j in range(x.num, i, -1):
        x.children[j + 1] = x.children[j]
    x.children[i + 1] = z.block_id
    for j in range(x.num - 1, i - 1, -1):
        x.keys[j + 1] = x.keys[j]
        x.values[j + 1] = x.values[j]
    x.keys[i] = mid_key
    x.values[i] = mid_val
    x.num += 1

    write_node(f, y)
    write_node(f, z)
    write_node(f, x)

    # children that moved to z need their parent pointer updated
    moved = [c for c in z.children[:z.num + 1] if c != 0]
    z_id = z.block_id
    del y, z                                    # back down to just x
    for cid in moved:
        c = read_node(f, cid)
        c.parent = z_id
        write_node(f, c)


def insert_nonfull(f, h, x, key, value):
    while True:
        i = x.num - 1
        if x.is_leaf():
            while i >= 0 and key < x.keys[i]:
                x.keys[i + 1] = x.keys[i]
                x.values[i + 1] = x.values[i]
                i -= 1
            x.keys[i + 1] = key
            x.values[i + 1] = value
            x.num += 1
            write_node(f, x)
            return

        while i >= 0 and key < x.keys[i]:
            i -= 1
        i += 1
        child = read_node(f, x.children[i])
        if child.num == MAX_KEYS:
            del child
            split_child(f, h, x, i)
            if key > x.keys[i]:
                i += 1
            child = read_node(f, x.children[i])
        x = child                               # old x is dropped


def btree_insert(f, h, key, value):
    """Returns False if the key already exists."""
    if btree_search(f, h, key) is not None:
        return False

    if h.root == 0:
        root = alloc_node(f, h)
        root.num = 1
        root.keys[0] = key
        root.values[0] = value
        write_node(f, root)
        h.root = root.block_id
        write_header(f, h)
        return True

    root = read_node(f, h.root)
    if root.num == MAX_KEYS:
        s = alloc_node(f, h)
        s.children[0] = root.block_id
        root.parent = s.block_id
        write_node(f, root)
        del root
        h.root = s.block_id
        write_header(f, h)
        split_child(f, h, s, 0)
        insert_nonfull(f, h, s, key, value)
    else:
        insert_nonfull(f, h, root, key, value)
    return True


def cmd_insert(args):
    if len(args) != 3:
        die("usage: project3 insert <index file> <key> <value>")
    f, h = open_index(args[0])
    key = to_u64(args[1], "key")
    value = to_u64(args[2], "value")
    ok = btree_insert(f, h, key, value)
    f.close()
    if not ok:
        die(f"key {key} already exists")


# ===================== SESSION 4 =====================
def traverse(f, block_id, visit):
    """In-order walk. Re-reads the node each step so only 1 node is held at a time."""
    node = read_node(f, block_id)
    num, leaf = node.num, node.is_leaf()
    del node
    for i in range(num + 1):
        if not leaf:
            child_id = read_node(f, block_id).children[i]
            traverse(f, child_id, visit)
        if i < num:
            n = read_node(f, block_id)
            k, v = n.keys[i], n.values[i]
            del n
            visit(k, v)


def cmd_print(args):
    if len(args) != 1:
        die("usage: project3 print <index file>")
    f, h = open_index(args[0])
    if h.root != 0:
        traverse(f, h.root, lambda k, v: print(f"{k},{v}"))
    f.close()


def cmd_extract(args):
    if len(args) != 2:
        die("usage: project3 extract <index file> <output csv>")
    f, h = open_index(args[0])
    out_path = args[1]
    if os.path.exists(out_path):
        f.close()
        die(f"'{out_path}' already exists")
    with open(out_path, "x", newline="") as out:
        if h.root != 0:
            traverse(f, h.root, lambda k, v: out.write(f"{k},{v}\n"))
    f.close()


def cmd_load(args):
    if len(args) != 2:
        die("usage: project3 load <index file> <csv file>")
    f, h = open_index(args[0])
    csv_path = args[1]
    if not os.path.isfile(csv_path):
        f.close()
        die(f"csv file '{csv_path}' does not exist")
    with open(csv_path) as csv:
        for line_no, line in enumerate(csv, 1):
            line = line.strip()
            if not line:
                continue
            parts = line.split(",")
            if len(parts) != 2:
                f.close()
                die(f"line {line_no} of '{csv_path}' is not a key,value pair")
            key = to_u64(parts[0].strip(), "key")
            value = to_u64(parts[1].strip(), "value")
            if not btree_insert(f, h, key, value):
                print(f"Warning: key {key} already exists, skipped (line {line_no})", file=sys.stderr)
    f.close()


# ===================== DISPATCH =====================
COMMANDS = {
    "create": cmd_create,
    "search": cmd_search,
    "insert": cmd_insert,
    "load": cmd_load,
    "print": cmd_print,
    "extract": cmd_extract,
}


def main():
    if len(sys.argv) < 2:
        die("usage: project3 <create|insert|search|load|print|extract> ...")
    cmd = sys.argv[1]
    if cmd not in COMMANDS:
        die(f"unknown command '{cmd}'")
    COMMANDS[cmd](sys.argv[2:])


if __name__ == "__main__":
    main()
