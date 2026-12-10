CREATE TABLE glyph_readings (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "copy" TEXT REFERENCES rubbings(record_id) NOT NULL,
    "line" INTEGER CHECK ("line" BETWEEN 1 AND 200) NOT NULL,
    "column_no" INTEGER CHECK ("column_no" BETWEEN 1 AND 200) NOT NULL,
    "glyph" TEXT CHECK (length(trim(glyph)) BETWEEN 1 AND 4) NOT NULL,
    "certainty" INTEGER CHECK ("certainty" BETWEEN 0 AND 100) NOT NULL,
    "orientation" TEXT CHECK ("orientation" IN ('upright', 'mirror')) NOT NULL
);
CREATE INDEX glyph_readings_by_copy
    ON glyph_readings ("copy", record_id);

CREATE TABLE glyph_readings_revisions (
    record_id TEXT NOT NULL REFERENCES glyph_readings(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER glyph_readings_capture_insert
AFTER INSERT ON glyph_readings
BEGIN
    INSERT INTO glyph_readings_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('copy', new."copy", 'line', new."line", 'column_no', new."column_no", 'glyph', new."glyph", 'certainty', new."certainty", 'orientation', new."orientation"));
END;
CREATE TRIGGER glyph_readings_capture_revision
AFTER UPDATE ON glyph_readings
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO glyph_readings_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('copy', new."copy", 'line', new."line", 'column_no', new."column_no", 'glyph', new."glyph", 'certainty', new."certainty", 'orientation', new."orientation"));
END;
