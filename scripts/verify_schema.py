import sqlite3

conn = sqlite3.connect("backend/drishti.db")
tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("tables:", tables)

# test insert
conn.execute("INSERT OR REPLACE INTO conversations(id,status,started_at) VALUES ('conv_test','unknown','2026-12-24T10:00:00Z')")
conn.execute(
    "INSERT OR REPLACE INTO spans(id,conversation_id,parent_span_id,span_type,name,status,duration_ms,attributes) "
    "VALUES ('s1','conv_test',NULL,'tool','lookup_order','timeout',6200,?)",
    ('{"retry_count":2}',)
)
conn.commit()
rows = list(conn.execute("SELECT id,status,duration_ms FROM spans"))
print("spans:", rows)
conn.close()
