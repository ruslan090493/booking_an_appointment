SCHEMA = """
CREATE TABLE IF NOT EXISTS slots (
    id SERIAL PRIMARY KEY,
    starts_at TIMESTAMPTZ NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS bookings (
    id SERIAL PRIMARY KEY,
    slot_id INTEGER NOT NULL REFERENCES slots(id) ON DELETE CASCADE,
    student_name TEXT NOT NULL,
    cancelled_at TIMESTAMPTZ
);

CREATE UNIQUE INDEX IF NOT EXISTS bookings_active_slot_uq
ON bookings(slot_id) WHERE cancelled_at IS NULL;
"""

def init_db(conn):
    with conn.cursor() as cur:
        cur.execute(SCHEMA)
    conn.commit()