'''
import sqlite3
conn = sqlite3.connect("applications.db")
cur = conn.cursor()
#job_id = db.Column(db.String(128), unique=True, nullable=True)
#cur.execute("ALTER TABLE application ADD COLUMN followedup INTEGER DEFAULT 0;")


cur.execute("ALTER TABLE job_listing ADD COLUMN links TEXT")
conn.commit()
conn.close()
