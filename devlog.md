# Devlog

## Entry 1 - 2026-12-07 - 5:30pm

I started the project by writing the SESSION 1 section of project3.py: the constants, the `die` and `to_u64` helpers, a `Header` class, `write_header`, `open_index`, and `cmd_create`. I also added the DISPATCH block at the bottom with just `"create": cmd_create` in `COMMANDS`, and I'll add each new command to it as I write it. The idea is that the index file is a series of 512-byte blocks, and every number in it is stored as 8 big-endian bytes (`to_bytes(8, "big")`). Block 0 is the header, which holds the magic number, the root block ID, and the next free block ID, so `next_block` starts at 1. `open_index` reads the magic number to decide whether a file is a valid index.

To test it, I ran `python3 project3.py create t.idx` twice. The first run made a 512-byte file. The second printed `Error: 't.idx' already exists`, exited with 1, and left the file untouched, which is what I wanted.
