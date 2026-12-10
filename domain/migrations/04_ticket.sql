CREATE TABLE glyph_tickets (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "plate" TEXT REFERENCES stone_plates(record_id) NOT NULL,
    "line" INTEGER CHECK ("line" BETWEEN 1 AND 200) NOT NULL,
    "column_no" INTEGER CHECK ("column_no" BETWEEN 1 AND 200) NOT NULL,
    "mask" TEXT CHECK (length(trim(mask)) BETWEEN 1 AND 4) NOT NULL,
    "minimum_quality" INTEGER CHECK ("minimum_quality" BETWEEN 1 AND 100) NOT NULL
);
CREATE INDEX glyph_tickets_by_plate
    ON glyph_tickets ("plate", record_id);

CREATE TABLE glyph_tickets_revisions (
    record_id TEXT NOT NULL REFERENCES glyph_tickets(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER glyph_tickets_capture_insert
AFTER INSERT ON glyph_tickets
BEGIN
    INSERT INTO glyph_tickets_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('plate', new."plate", 'line', new."line", 'column_no', new."column_no", 'mask', new."mask", 'minimum_quality', new."minimum_quality"));
END;
CREATE TRIGGER glyph_tickets_capture_revision
AFTER UPDATE ON glyph_tickets
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO glyph_tickets_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('plate', new."plate", 'line', new."line", 'column_no', new."column_no", 'mask', new."mask", 'minimum_quality', new."minimum_quality"));
END;
