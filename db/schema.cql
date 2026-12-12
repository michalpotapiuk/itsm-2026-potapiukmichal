-- ai-generated: 100% - Codex drafted the CQL from the course's loader and query contracts.
CREATE KEYSPACE IF NOT EXISTS gh
  WITH replication = {'class': 'NetworkTopologyStrategy', 'datacenter1': 3};

CREATE TABLE IF NOT EXISTS gh.events_by_repo (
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

CREATE TABLE IF NOT EXISTS gh.events_by_actor (
  actor text,
  day date,
  bucket int,
  created_at timestamp,
  event_id bigint,
  type text,
  repo text,
  org text,
  PRIMARY KEY ((actor, day, bucket), created_at, event_id)
);

CREATE TABLE IF NOT EXISTS gh.events_by_ticket (
  ticket_id text,
  at timestamp,
  phase text,
  priority text,
  state text,
  PRIMARY KEY (ticket_id, at, phase)
);
