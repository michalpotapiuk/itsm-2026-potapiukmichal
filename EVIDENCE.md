---
lab7_ai_draft:
  source: instructor
  verdict: refuted
  slice: practice
  slice_sha256: fd55ad9aaebfb382484d237f4bd49165ab0fcc35b466052f3db4cd7bb586c901
  scylla_yaml_sha256: 5806b13274cf2500f400e389d3280996e4797d7a83131a08925d5a6522f92766
  reason: "events_by_actor recorded on n1, n2 and n3 for github-actions[bot], with 10792 rows per replica"
lab7_stress:
  image: scylladb/cassandra-stress:3.21.1
  command: "write n=60000 cl=QUORUM -schema replication(strategy=NetworkTopologyStrategy,replication_factor=3) -rate threads=32 fixed=2000/s -node 172.28.70.11 -mode native cql3"
  op_rate: 1949
  p99_ms: 3.4
  p999_ms: 39.6
  max_ms: 70.2
---
<!-- ai-generated: 100% - Codex drafted the reasoning from the course specification and assembled the local transcripts. -->

# Lab 7 evidence

## AI draft

I used the supplied instructor schema as the draft. It creates the `instructor` keyspace with NetworkTopologyStrategy and replication factor 3. The partition keys are `repo` in `events_by_repo` and `actor` in `events_by_actor`. Both tables cluster by `created_at DESC, event_id ASC`. The unique event ID preserves simultaneous events and the leading timestamp supports a range scan. I kept those two clustering columns in my model and split the partitions by UTC day and event ID remainder.

The D-05 limits allow 12,000 rows for one actor and 1,500 rows for one repository. Both limits exceed the 1,000-row threshold with one partition per actor or repository. See the local replay below for the result on the practice window.

The draft was refuted. After the flush, ScyllaDB recorded the same 10,792-row bot partition on all three nodes in `instructor.events_by_actor`. The instructor draft and the calibration schema are byte-identical. The full replay appears in Guardrails.

## Guardrails

```text
$ docker compose -f ring/compose.yml exec -T n1 cqlsh < db/instructor-hot-partition.cql

Warnings :
Keyspace 'instructor' is not RF-rack-valid: the replication factor doesn't match the rack count in at least one datacenter. A rack failure may reduce availability. For more context, see: https://docs.scylladb.com/manual/stable/reference/glossary.html#term-RF-rack-valid-keyspace.

$ ./itsmlab.sh load 7 --keyspace-from db/instructor-hot-partition.cql
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "SELECT keyspace_name, table_name, partition_key, rows, partition_size FROM system.large_partitions WHERE keyspace_name = 'instructor' AND table_name = 'events_by_actor';"

 keyspace_name | table_name | partition_key | rows | partition_size
---------------+------------+---------------+------+----------------


(0 rows)
$ docker compose -f ring/compose.yml exec -T n1 nodetool flush instructor
$ docker compose -f ring/compose.yml exec -T n2 nodetool flush instructor
$ docker compose -f ring/compose.yml exec -T n3 nodetool flush instructor
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "SELECT keyspace_name, table_name, partition_key, rows, partition_size FROM system.large_partitions WHERE keyspace_name = 'instructor' AND table_name = 'events_by_actor';"

 keyspace_name | table_name      | partition_key       | rows  | partition_size
---------------+-----------------+---------------------+-------+----------------
    instructor | events_by_actor | github-actions[bot] | 10792 |         709062

(1 rows)
$ docker compose -f ring/compose.yml exec -T n2 cqlsh -e "SELECT keyspace_name, table_name, partition_key, rows, partition_size FROM system.large_partitions WHERE keyspace_name = 'instructor' AND table_name = 'events_by_actor';"

 keyspace_name | table_name      | partition_key       | rows  | partition_size
---------------+-----------------+---------------------+-------+----------------
    instructor | events_by_actor | github-actions[bot] | 10792 |         709062

(1 rows)
$ docker compose -f ring/compose.yml exec -T n3 cqlsh -e "SELECT keyspace_name, table_name, partition_key, rows, partition_size FROM system.large_partitions WHERE keyspace_name = 'instructor' AND table_name = 'events_by_actor';"

 keyspace_name | table_name      | partition_key       | rows  | partition_size
---------------+-----------------+---------------------+-------+----------------
    instructor | events_by_actor | github-actions[bot] | 10792 |         709062

(1 rows)
```

ScyllaDB records large partitions as it writes SSTables. An immediate read can be empty while all the writes are in memtables. RF 3 on this three-node ring gives each node a copy of the partition. Each node reports the rows in its own SSTable, so the results are local measurements of replicas of the same data.

## Model

`repo_events` returns the event IDs for one repository over `[from_ts, to_ts)`. `actor_events` returns the IDs for one actor over the same kind of window. Each query supplies the repository or actor, the UTC day and the full list of bucket IDs, so ScyllaDB can resolve the partition keys directly. It then restricts the first clustering column, `created_at`, to the half-open time window. `event_id` breaks ties when two or more events share a timestamp. `ticket_events` selects `at` and `phase` for one `ticket_id`. Clustering on both fields keeps phases recorded in the same millisecond in distinct rows. The stream supplies at most four phases per ticket.

| Table | Partition key | Clustering columns | Buckets | D-05 sizing per partition | Margin to 1,000 |
|---|---|---|---:|---|---|
| `events_by_repo` | `(repo, day, bucket)` | `created_at, event_id` | 4 | 1,500 / 4 = 375 expected. Standard deviation ≈ 16.77. | 625 above the mean. Mean + 6σ ≈ 476. |
| `events_by_actor` | `(actor, day, bucket)` | `created_at, event_id` | 32 | 12,000 / 32 = 375 expected. Standard deviation ≈ 19.06. | 625 above the mean. Mean + 6σ ≈ 490. |
| `events_by_ticket` | `ticket_id` | `at, phase` | 1 | At most 4 lifecycle rows. | At least 996. |

The spread uses √(n × (1/B) × (1 − 1/B)) as an estimate under approximately uniform event ID remainders. D-05 bounds the number of events. It places no limit on how many IDs share a remainder, so the estimate depends on the distribution of IDs in the archive. The day key separates history across UTC dates. Every event in a graded slice has the same day. The modulo bucket spreads those events within that day. A read fans out to four partitions for a repository or 32 for an actor. A ticket read touches one partition. Counting the verified practice file separately gives 294–367 rows across the 32 bot buckets. The largest repository bucket in that file holds 140 rows.

I loaded 66,249 practice events into each GitHub table. The guardrail check flushed all three nodes and found no records for the model keyspace. Ticket rows are tested separately by the checker.

```text
$ ./itsmlab.sh guardrails 7
itsmlab: keyspace gh (db/model.yaml; --keyspace for another)
guardrails 7: 3 nodes flushed (gh) and read in 2 s
n1 (172.28.70.11): 0 record(s)
n2 (172.28.70.12): 0 record(s)
n3 (172.28.70.13): 0 record(s)
convicted:     none
not convicted: gh.events_by_actor, gh.events_by_repo, gh.events_by_ticket
```

## CAP

```text
$ docker compose -f ring/compose.yml stop n2 n3
 Container itsm-lab7-n2-1 Stopping
 Container itsm-lab7-n3-1 Stopping
 Container itsm-lab7-n3-1 Stopped
 Container itsm-lab7-n2-1 Stopped
$ docker compose -f ring/compose.yml exec -T n1 nodetool status
Datacenter: datacenter1
=======================
Status=Up/Down/eXcluded
|/ State=Normal/Leaving/Joining/Moving
-- Address      Load     Tokens Owns Host ID                              Rack
UN 172.28.70.11 7.24 MiB 256    ?    984356d2-1b28-4272-96a3-5682af4df1bd rack1
DN 172.28.70.12 7.22 MiB 256    ?    ca01bd1b-425c-4ad6-ad89-05f8f1e55ef4 rack1
DN 172.28.70.13 7.24 MiB 256    ?    5511dce6-d376-4b9e-839b-6514a7b12d77 rack1

Note: Non-system keyspaces don't have the same replication settings, effective ownership information is meaningless
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "CONSISTENCY ONE; SELECT event_id FROM gh.events_by_actor WHERE actor = 'github-actions[bot]' AND day = '2025-01-15' AND bucket IN (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31) AND created_at >= '2025-01-15 15:00:00+0000' AND created_at < '2025-01-15 15:00:02+0000';"
Consistency level set to ONE.

 event_id
-------------
 45588038818
 45588039013
 45588038824
 45588038153
 45588039114
 45588038155
 45588038539
 45588038220
 45588038284
 45588038670
 45588038096
 45588038448
 45588038097
 45588038325
 45588038902
 45588038776
 45588038808
 45588039128
 45588039065
 45588038682
 45588038655

(21 rows)
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "CONSISTENCY QUORUM; SELECT event_id FROM gh.events_by_actor WHERE actor = 'github-actions[bot]' AND day = '2025-01-15' AND bucket IN (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31) AND created_at >= '2025-01-15 15:00:00+0000' AND created_at < '2025-01-15 15:00:02+0000';"
<stdin>:1:NoHostAvailable: ('Unable to complete the operation against any hosts', {<Host: 172.28.70.11:9042 datacenter1>: Unavailable('Error from server: code=1000 [Unavailable exception] message="Cannot achieve consistency level for cl QUORUM. Requires 2, alive 1" info={\'consistency\': \'QUORUM\', \'required_replicas\': 2, \'alive_replicas\': 1}')})
Consistency level set to QUORUM.
$ docker compose -f ring/compose.yml exec -T n1 cqlsh --request-timeout=90 -e "CREATE TABLE gh.cap_probe (pk int PRIMARY KEY);"
<stdin>:1:NoHostAvailable: ('Unable to complete the operation against any hosts', {<Host: 172.28.70.11:9042 datacenter1>: <Error from server: code=0000 [Server error] message="group [e29d1ed0-f615-11f1-b4cb-0407fd1daf69] raft operation [read_barrier] timed out, there is no raft quorum, total voters count 3, alive voters count 1, dead voters [5511dce6-d376-4b9e-839b-6514a7b12d77,ca01bd1b-425c-4ad6-ad89-05f8f1e55ef4]">})
$ docker compose -f ring/compose.yml start n2 n3
 Container itsm-lab7-n1-1 Waiting
 Container itsm-lab7-n1-1 Waiting
 Container itsm-lab7-n1-1 Healthy
 Container itsm-lab7-n1-1 Healthy
 Container itsm-lab7-n3-1 Starting
 Container itsm-lab7-n2-1 Starting
 Container itsm-lab7-n3-1 Started
 Container itsm-lab7-n2-1 Started
$ docker compose -f ring/compose.yml exec -T n1 nodetool status
Datacenter: datacenter1
=======================
Status=Up/Down/eXcluded
|/ State=Normal/Leaving/Joining/Moving
-- Address      Load      Tokens Owns Host ID                              Rack
UN 172.28.70.11 14.88 MiB 256    ?    984356d2-1b28-4272-96a3-5682af4df1bd rack1
UN 172.28.70.12 15.01 MiB 256    ?    ca01bd1b-425c-4ad6-ad89-05f8f1e55ef4 rack1
UN 172.28.70.13 15.01 MiB 256    ?    5511dce6-d376-4b9e-839b-6514a7b12d77 rack1

Note: Non-system keyspaces don't have the same replication settings, effective ownership information is meaningless
```

With RF 3, ONE needs one live replica and QUORUM needs two. After n2 and n3 stop, n1 can still serve the data-plane read at ONE. The schema operation needs two of the three Raft group 0 voters, regardless of the previous CQL read's consistency level. Its wait is for the control-plane quorum.

## Stress

```text
$ docker run --rm --network itsm-lab7_ring scylladb/cassandra-stress:3.21.1 write n=60000 cl=QUORUM -schema 'replication(strategy=NetworkTopologyStrategy,replication_factor=3)' -rate threads=32 fixed=2000/s -node 172.28.70.11 -mode native cql3

Results:
Op rate                   :    1,949 op/s  [WRITE: 1,949 op/s]
Partition rate            :    1,949 pk/s  [WRITE: 1,949 pk/s]
Row rate                  :    1,949 row/s [WRITE: 1,949 row/s]
Latency mean              :    0.7 ms [WRITE: 0.7 ms]
Latency median            :    0.4 ms [WRITE: 0.4 ms]
Latency 95th percentile   :    1.3 ms [WRITE: 1.3 ms]
Latency 99th percentile   :    3.4 ms [WRITE: 3.4 ms]
Latency 99.9th percentile :   39.6 ms [WRITE: 39.6 ms]
Latency max               :   70.2 ms [WRITE: 70.2 ms]
```

The fixed rate schedules writes independently of earlier responses and measures latency from each scheduled start, including any delay before the client can send the write. This accounts for coordinated omission. At QUORUM each write needs acknowledgments from two of the three replicas. The p99 marks the threshold for 99% of writes, while the maximum describes one write. Client queues, replica scheduling and storage delays can contribute to the tail.

At a target of 2,000 writes/s, the ring sustained 1949 operations/s. p99 was 3.4 ms, p99.9 was 39.6 ms, and the slowest write took 70.2 ms. Those measurements establish the size of the tail. A per-operation trace would be needed to attribute the slowest write to a particular queue or replica.
