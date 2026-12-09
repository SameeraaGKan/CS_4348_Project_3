# CS 4348 Project 3: B-Tree Index File

A command-line tool that stores key/value pairs in a B-tree kept in a single index file. Written in Python 3 with no dependencies.

## Usage

```
python3 project3.py create  <index file>
python3 project3.py insert  <index file> <key> <value>
python3 project3.py search  <index file> <key>
python3 project3.py load    <index file> <csv file>
python3 project3.py print   <index file>
python3 project3.py extract <index file> <output csv>
```

- `create` makes a new index file. It fails if the file already exists.
- `insert` adds one pair. It fails if the key already exists.
- `search` prints `key,value`, or an error if the key is not found.
- `load` inserts every `key,value` line of a CSV. Duplicate keys are skipped with a warning.
- `print` writes all pairs to stdout, sorted by key.
- `extract` writes all pairs to a new CSV file. It fails if the file already exists.

Keys and values are unsigned 64-bit integers.

## File format

- The file is made of 512-byte blocks. Every number is stored as 8 big-endian bytes.
- Block 0 is the header: the magic number `4348PRJ3`, the root block ID, and the next free block ID.
- Each node holds its block ID, parent ID, and key count, then 19 keys, 19 values, and 20 child IDs (minimum degree 10).
- A root ID of 0 means the tree is empty.

## Memory limit

At most 3 nodes are held in memory at once. Searches and traversals read one node at a time, and inserts walk down in a loop and split full nodes on the way.

## Files

- `project3.py`: the whole program
- `devlog.md`: development log
