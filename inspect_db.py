
import os
os.add_dll_directory(r"C:\Program Files\PostgreSQL\19\bin")

import ladybug

db = ladybug.Database(os.path.abspath("studygraph.lbdb"))
conn = ladybug.Connection(db)

queries = [
    "CALL show_tables() RETURN *",
    "MATCH (n) RETURN labels(n), count(*)",
    "MATCH (c:Concept) RETURN count(c) AS total",
    "MATCH (c:Concept) RETURN c.* LIMIT 5",
    "MATCH (c:Concept) RETURN c.id, c.name, c.subject_id LIMIT 5",
]

for query in queries:
    print(f"\nQUERY: {query}")
    try:
        result = conn.execute(query)
        print(result.get_all())
        result.close()
    except Exception as e:
        print("ERROR:", e)

conn.close()
db.close()
