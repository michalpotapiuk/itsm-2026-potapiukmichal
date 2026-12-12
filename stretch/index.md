<!-- ai-generated: 100% - Codex drafted the explanation and assembled the local CQL transcript. -->

# Secondary index on actor

`gh_vnodes.events_by_repo` uses the same columns and primary key as `gh.events_by_repo`. This stretch keyspace uses vnodes so the global secondary index can run on the lab's one-rack RF 3 ring.

```text
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "SELECT keyspace_name, view_name, base_table_name FROM system_schema.views WHERE keyspace_name = 'gh_vnodes';"

 keyspace_name | view_name | base_table_name
---------------+-----------+-----------------


(0 rows)
$ docker compose -f ring/compose.yml exec -T n1 cqlsh < stretch/index.cql
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "SELECT keyspace_name, view_name, base_table_name FROM system_schema.views WHERE keyspace_name = 'gh_vnodes';"

 keyspace_name | view_name                      | base_table_name
---------------+--------------------------------+-----------------
     gh_vnodes | events_by_repo_actor_idx_index |  events_by_repo

(1 rows)
$ docker compose -f ring/compose.yml exec -T n1 cqlsh -e "SELECT column_name, kind, position, type FROM system_schema.columns WHERE keyspace_name = 'gh_vnodes' AND table_name = 'events_by_repo_actor_idx_index';"

 column_name | kind          | position | type
-------------+---------------+----------+-----------
       actor | partition_key |        0 |      text
      bucket |    clustering |        3 |       int
  created_at |    clustering |        4 | timestamp
         day |    clustering |        2 |      date
    event_id |    clustering |        5 |    bigint
   idx_token |    clustering |        0 |    bigint
        repo |    clustering |        1 |      text

(7 rows)
```

The backing view partitions on `actor`. Its clustering key starts with `idx_token` and continues with the full base key `(repo, day, bucket, created_at, event_id)`. The base table splits events by repository, day and bucket. In the backing view, one busy actor's index entries can accumulate in one partition across different base partitions, so an index can reintroduce the large-partition problem.
