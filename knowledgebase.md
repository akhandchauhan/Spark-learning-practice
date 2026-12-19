## How Spark decides which partition a row goes to

**The problem**
- To join two tables on `song_id`, rows with the same `song_id` must end up on the same machine, in the same task.
- Rows start out scattered across many partitions. Spark has to move them. That move is the **shuffle**.

**The rule Spark follows**

For every row, Spark works out a partition number from the join key:

1. **Hash the key.** Murmur3 turns `song_id` into a big number, which can be negative.
2. **Make it fit.** `partition = pmod(hash, number_of_partitions)`. `pmod` is "modulo, but never negative", so the answer is always between 0 and n-1.
3. **Send the row there.**

**Mail-sorting analogy**
- Each row is a letter. The `song_id` is the address.
- The hash is a code worked out from the address. The same address always gives the same code.
- The partition number is the sorting bin: code mod 8 means bin 0 to 7.
- Both tables use the same rule. A letter from table A and a letter from table B with the same address always land in the same bin, so the join can happen there.

**Tiny example with 8 partitions**

| song_id | hash (made up) | hash mod 8 | goes to partition |
|---|---|---|---|
| 101 | 29 | 5 | 5 |
| 102 | -14 | 2 | 2 |
| 101 (from the other table) | 29 | 5 | 5 |

Song 101 from either table always goes to partition 5, so the two rows meet.

**Why hash first, instead of just `key mod 8`?**
- Raw keys can be patterned. If most ids are multiples of 8, then `key mod 8` is always 0 and one partition gets everything.
- A good hash scrambles the keys so they spread out evenly.

**What this means for you**
- **Same key, same partition, always.** So one very popular `song_id` puts all its rows in one partition. That's **skew** (Task 4), and the hash can't fix it.
- **Different keys can share a partition.** That's a collision, and it's normal, especially with only 8 partitions.
- **More partitions mean smaller bins.** That's why `shuffle.partitions` matters in Task 2.
- **It's a different hash from Hive's.** Spark's bucketed tables don't match Hive's.

**One line for an interview**
> Spark takes a Murmur3 hash of the join key, does a positive modulo by the number of shuffle partitions, and sends the row there. Both sides use the same function, so equal keys always meet.
