# Durable KV

## Problem

- single machine durable kv store with the usual 4 crud ops
- durable: once a write op succeeds it MUST NOT be lost by any means
- consistent: ops are linearizable, go for strong consistency
- it must still be efficient

## Elements of a solution

- You can's `fsync` on each request else throughput will suffer.
  - why is `fsync` slow vs a file write? A simple write will written once the req is acknowledged by kernel. An `fsync` will block till the io device acks to the kernel that it is written so it's write + ack for the write by hardware.
  - solution then is to have a queue and then do "group commit" ( this is the common term )
  - a writer thread commits on first of timeout or ops threshold. We need to block acks to writers till a "group commit" is done
- WAL (Write-ahead-log) for durability
  - what serialisation format? length prefixed binary records solve it cleverly
  - checkpointing? there are adhoc ways but the cleanest is segmentation approach
    - as WAL increases beyond a certain threshold, segment it and have a background checpointing job, so the current active WAL is a new file and you materialise all changes of the older WAL to a snapshot via another thread
- use RW lock so high reads are possible
- durable: append to WAL first and perform `fsync`, only update in memmoryu
  - how to make it even faster then for handling high writes?
    - lock striping => partition the key spaces, basically shard the lock
- crash halfway through a WAL write?
  - we have not acked in this case, detect incomplete writes using length and checksum
- crash safe segment checkpointing?
  - let's say you checkpoint to a file called `snapshot` and have the async worker write it but it crashes mid write for some reason, we need to handle it
  - idea is do the slow write in a new file, so that the older snapshot is not touched at all.
  - so write a temp snapshot. fsync to persist that to disc. Do an atomic rename, fscyn the directory too to persist the rename. Only now you can delete the older WAL segments.

**Followups**

## **Followups**

What if hashmap exceeds RAM?

- disk based index (keep keys and disk locations in RAM, actual values on disk)
  - just have key -> filename, this is enough if you just have large values per key
    - would need to wait on MULTIPLE fsyncs to succeed if writing directly to files
    - can avoid this using WAL + asynchronous materialization
    - filesystem overhead for a large number of small files
    - no compaction needed
  - instead of storing a value for a key, store the (FileId, ByteOffset, RecordLength) => Bitcask. New writes go to the same file so just one fsync is needed
    - GET is a hashmap lookup followed by a direct disk read
    - need compaction to remove stale values and update disk pointers
    - can keep an LRU cache for frequently accessed values
- if even the keys cannot be in memory?
  - B+ trees for disk based indexing (keep frequently accessed tree nodes in RAM, entire index and data on disk)
    - what are B trees and what do they offer over a binary tree?
      - they go wide than deep, per node too you store a lot more keys
      - each node fits a disk page, so a shallower tree means fewer disk reads
    - disadvantage: random disk writes and page splits
    - supports range queries
  - alternative to B+ trees => LSM tree (keep recent writes, sparse indexes and Bloom filters in RAM or cache; persistent data on disk)
    - WAL + MemTable for recent writes
      - MemTable is just in memory log till for reading fast till we flush to sync. Note that we are still durable as we till wait for WAL flush.
    - freeze MemTable on reaching a threshold and flush it into an SSTable
    - SSTables are sorted, immutable key-value files
      - sorted so binary search? but values are variable sized
        - you NEED a sparse index to be able to search, so pick a few keys in that sorted keys list and index those separately. This sparse index lives in RAM ( remember that we can't keep all keys in RAM ), once you land somewhere close you do a linear scan, idea is to reduce disk io as much as we can.
    - GET searches MemTables and SSTables newest first
    - Bloom filters avoid unnecessary SSTable lookups
    - compaction merges SSTables to remove stale values
    - tombstones for deletes, removed during compaction when safe

## Impl pieces

- start with the basic `DurableKV`, realise you need a `Wal` first
- for `WAL` seril/deseril is first. The format needs to be decided here
- now `append` can work, naturally you need a `sync` too
- now `replay` as a generator
- wire it into the ctor for wal, replay on start and wal write first on modifications
- this is all single threaded so far
- simplest thing next is to handle "correctness", lock it all under a lock, so all is serialised
- for group commit, you need a queue and an internal worker thread with the two commit triggers
- blocking modification, use future but only internally. Can also let the caller handle it as an alternative design
- do the "commit" first instead group commit so impl the worker loop and queue
- exception handling for failures
- once it all works non batched, batching is trivial.

A partial impl just after the non-q impl is in [kv-partial](./kv_partial.py).
The desing in [kv](./kv.py) relies on throwing `KeyError` for deletes on missing keys, that adds needless complexity.

For interviews, drop that req to get a simpler impl as in [kv2](./kv2.py)

what this lacks

- storage corruption, you can't do anything about it. If an acked write gets corrupted then we can't do anything about it. You need fs redundancy here.
- multiple instances open of the same kv will break things
