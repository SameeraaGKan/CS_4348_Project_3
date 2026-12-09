# Devlog

## Entry 1 - 2026-12-07 - 5:30pm

I started the project by writing the SESSION 1 section of project3.py: the constants, the `die` and `to_u64` helpers, a `Header` class, `write_header`, `open_index`, and `cmd_create`. I also added the DISPATCH block at the bottom with just `"create": cmd_create` in `COMMANDS`, and I'll add each new command to it as I write it. The idea is that the index file is a series of 512-byte blocks, and every number in it is stored as 8 big-endian bytes (`to_bytes(8, "big")`). Block 0 is the header, which holds the magic number, the root block ID, and the next free block ID, so `next_block` starts at 1. `open_index` reads the magic number to decide whether a file is a valid index.

To test it, I ran `python3 project3.py create t.idx` twice. The first run made a 512-byte file. The second printed `Error: 't.idx' already exists`, exited with 1, and left the file untouched, which is what I wanted.

## Entry 2 - 2026-12-7 - 7pm

I did the SESSION 2 section of project3.py: a `Node` class, `read_node` and `write_node`, `alloc_node`, `btree_search`, and a `cmd_search` command. A node is 3 fields (block ID, parent, key count), then 19 keys, 19 values, and 20 children. That is 61 numbers × 8 = 488 bytes, padded out to 512. `alloc_node` adds new nodes at the end of the file by taking `next_block` from the header and saving the header again. Search reads one node at a time and walks down the tree, so only one node is ever in memory. While wiring it up I found that the SESSION 2 code had been pasted below the `main()` call, so it would not have been defined when the script ran. I moved the DISPATCH block to the very bottom and added `"search": cmd_search` to `COMMANDS`.

For the test, I created an empty index and ran `search t.idx 5`. It reported `Error: key 5 not found` and exited with 1. A bad key (`abc`) and an unknown command were also rejected with clear errors. I can't test more than that until insert exists, so a real search of a filled tree has to wait for the next session.

## Entry 3 - 2026-12-07 - 10:30pm

I wrote the SESSION 3 section of project3.py: `split_child`, `insert_nonfull`, `btree_insert`, and a `cmd_insert` command, which I added to `COMMANDS`. With minimum degree t = 10, a full node holds 19 keys. When a node is full, `split_child` sends the middle key up to the parent and moves the top 9 keys into a new node. If the root is full, `btree_insert` makes a new root first and splits the old root under it, which is the only way the tree grows taller. The spec limits how many nodes can be in memory at once, so I designed around it. `split_child` holds at most three: the parent, the full child, and the new node. To fix the parent pointers of the children that move to the new node, it reads and rewrites them one at a time before the new node is created, so it never holds a fourth. `insert_nonfull` walks down with a loop instead of recursion and drops the parent at each step, so nodes don't pile up in memory. `cmd_insert` also checks for a duplicate key first and refuses to insert it.

To test it, I inserted 3000 random keys into a fresh index, which is far more than 19, so many splits and several root growths happened. Every key searched back to the right value, and a missing key was not found. I also walked the whole tree and checked that keys were sorted and within their parents' bounds, that every parent pointer was correct, that all leaves were at the same depth (2), and that no non-root node had fewer than 9 keys. From the command line, inserting key 2 a second time printed `Error: key 2 already exists` and left the original value in place.

## Entry 4 - 2026-12-08 - 9am

I wrote the SESSION 4 section of project3.py: `traverse`, `cmd_print`, `cmd_extract`, and `cmd_load`, and added `load`, `print` and `extract` to `COMMANDS`. `print` and `extract` walk the tree in order, so the output comes out sorted by key. The traversal re-reads the current node at each step instead of keeping a copy, so even deep recursion doesn't hold more than one node per level open. `extract` writes the same `key,value` lines to a CSV and refuses to overwrite a file that already exists, and `load` calls the same `btree_insert` for each CSV line, warning about and skipping duplicate keys. While cleaning up, I found the file had two copies of the SESSION 3 code and the DISPATCH block sitting above the SESSION 4 code, so `print`, `extract` and `load` would never have been defined when the script ran. I removed the older copy of SESSION 3, kept the version that never holds more than three nodes, and moved DISPATCH to the very bottom with all six commands.

To test it, I made a CSV of 5000 random keys plus one repeated key at the end, loaded it, and ran `print`. The output matched the CSV sorted by key, byte for byte. `extract` produced an identical file, and running it again onto the same file name was refused with `Error: 'out.csv' already exists`. The repeated key was skipped with a warning on line 5001.

## Entry 5 - 2026-12-08 - 8pm

For the last session I focused on testing and wrapping up. There is no reference build or grader `testing.sh` in this folder, so I couldn't compare against the reference. I tested the edge cases by hand instead. Printing an empty tree gives no output and exits cleanly. I loaded the keys 1 to 2000 in order, which forces a lot of splits down the right edge of the tree, and `print` matched the input exactly, with `search` finding both ends. Bad input is rejected with a clear error each time: a non-integer key, a negative key, a value over 64 bits, a missing argument, a missing index file, a missing CSV, a malformed CSV line, a file that isn't an index, and an unknown command.

One thing still needs checking. I reject duplicate keys with an error, and `load` warns and skips them. If the reference overwrites the value instead, `btree_insert` needs to change to match. I haven't been able to confirm that, so it's the main open risk. The remaining steps are the final reflection, a commit, `git status`, and zipping the folder with `.git`.
