CREATE TABLE rubbing_reviews (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "ticket" TEXT REFERENCES glyph_tickets(record_id) NOT NULL,
    "compose" TEXT CHECK ("compose" IN ('literals', 'counts')) NOT NULL,
    "source_count" INTEGER CHECK ("source_count" BETWEEN 2 AND 8) NOT NULL,
    "reviewed_by" TEXT CHECK (length(trim(reviewed_by)) BETWEEN 2 AND 40) NOT NULL
);
CREATE INDEX rubbing_reviews_by_ticket
    ON rubbing_reviews ("ticket", record_id);

CREATE TABLE rubbing_reviews_revisions (
    record_id TEXT NOT NULL REFERENCES rubbing_reviews(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER rubbing_reviews_capture_insert
AFTER INSERT ON rubbing_reviews
BEGIN
    INSERT INTO rubbing_reviews_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('ticket', new."ticket", 'compose', new."compose", 'source_count', new."source_count", 'reviewed_by', new."reviewed_by"));
END;
CREATE TRIGGER rubbing_reviews_capture_revision
AFTER UPDATE ON rubbing_reviews
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO rubbing_reviews_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('ticket', new."ticket", 'compose', new."compose", 'source_count', new."source_count", 'reviewed_by', new."reviewed_by"));
END;
