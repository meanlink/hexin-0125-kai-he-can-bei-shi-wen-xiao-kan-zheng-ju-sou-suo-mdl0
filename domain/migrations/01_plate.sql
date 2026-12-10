CREATE TABLE stone_plates (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "serial" TEXT CHECK (length(trim(serial)) BETWEEN 3 AND 40) NOT NULL,
    "lines" INTEGER CHECK ("lines" BETWEEN 1 AND 200) NOT NULL,
    "columns" INTEGER CHECK ("columns" BETWEEN 1 AND 200) NOT NULL,
    "period" TEXT CHECK ("period" IN ('song', 'ming', 'qing')) NOT NULL,
    "state" TEXT CHECK ("state" IN ('open', 'hidden')) NOT NULL,
    UNIQUE(serial)
);
CREATE INDEX stone_plates_by_serial
    ON stone_plates ("serial", record_id);

CREATE TABLE stone_plates_revisions (
    record_id TEXT NOT NULL REFERENCES stone_plates(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER stone_plates_capture_insert
AFTER INSERT ON stone_plates
BEGIN
    INSERT INTO stone_plates_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('serial', new."serial", 'lines', new."lines", 'columns', new."columns", 'period', new."period", 'state', new."state"));
END;
CREATE TRIGGER stone_plates_capture_revision
AFTER UPDATE ON stone_plates
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO stone_plates_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('serial', new."serial", 'lines', new."lines", 'columns', new."columns", 'period', new."period", 'state', new."state"));
END;
