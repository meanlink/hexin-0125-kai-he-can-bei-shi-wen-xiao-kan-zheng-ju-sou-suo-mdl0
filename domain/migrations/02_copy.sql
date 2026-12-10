CREATE TABLE rubbings (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "plate" TEXT REFERENCES stone_plates(record_id) NOT NULL,
    "matrix" TEXT CHECK (length(trim(matrix)) BETWEEN 2 AND 50) NOT NULL,
    "line_first" INTEGER CHECK ("line_first" BETWEEN 1 AND 200) NOT NULL,
    "line_last" INTEGER CHECK ("line_last" BETWEEN 1 AND 200) NOT NULL,
    "quality" INTEGER CHECK ("quality" BETWEEN 0 AND 100) NOT NULL,
    "state" TEXT CHECK ("state" IN ('public', 'recalled')) NOT NULL
);
CREATE INDEX rubbings_by_plate
    ON rubbings ("plate", record_id);

CREATE TABLE rubbings_revisions (
    record_id TEXT NOT NULL REFERENCES rubbings(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER rubbings_capture_insert
AFTER INSERT ON rubbings
BEGIN
    INSERT INTO rubbings_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('plate', new."plate", 'matrix', new."matrix", 'line_first', new."line_first", 'line_last', new."line_last", 'quality', new."quality", 'state', new."state"));
END;
CREATE TRIGGER rubbings_capture_revision
AFTER UPDATE ON rubbings
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO rubbings_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('plate', new."plate", 'matrix', new."matrix", 'line_first', new."line_first", 'line_last', new."line_last", 'quality', new."quality", 'state', new."state"));
END;
