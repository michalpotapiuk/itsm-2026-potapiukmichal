-- ai-generated: 100% - Codex adapted the course's index example to events_by_repo.
CREATE KEYSPACE IF NOT EXISTS gh_vnodes
  WITH replication = {'class': 'NetworkTopologyStrategy', 'datacenter1': 3}
  AND tablets = {'enabled': false};

-- buckets: 4
CREATE TABLE IF NOT EXISTS gh_vnodes.events_by_repo (
  repo text,
  day date,
  bucket int,
  created_at timestamp,
  event_id bigint,
  type text,
  actor text,
  org text,
  PRIMARY KEY ((repo, day, bucket), created_at, event_id)
);

CREATE INDEX IF NOT EXISTS events_by_repo_actor_idx ON gh_vnodes.events_by_repo (actor);
