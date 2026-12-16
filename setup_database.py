"""Creates all tables and fills them with demo data (only if empty).
Run once:  python setup_database.py   (safe to re-run)"""
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from Database import get_connection

SCHEMA = [
"""CREATE TABLE IF NOT EXISTS admin (id INT AUTO_INCREMENT PRIMARY KEY,
   username VARCHAR(100) UNIQUE NOT NULL, password VARCHAR(255) NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS gov_users (id INT AUTO_INCREMENT PRIMARY KEY,
   full_name VARCHAR(100), email VARCHAR(120), department VARCHAR(80), role VARCHAR(80),
   status VARCHAR(20) DEFAULT 'Active', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
"""CREATE TABLE IF NOT EXISTS gov_databases (id INT AUTO_INCREMENT PRIMARY KEY,
   db_name VARCHAR(100), engine VARCHAR(40), owner VARCHAR(100), sensitivity VARCHAR(20))""",
"""CREATE TABLE IF NOT EXISTS gov_requests (id INT AUTO_INCREMENT PRIMARY KEY,
   user_id INT, database_id INT, access_level VARCHAR(20), duration_days INT DEFAULT 0,
   reason VARCHAR(255), status VARCHAR(20) DEFAULT 'Pending',
   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, decided_at DATETIME NULL)""",
"""CREATE TABLE IF NOT EXISTS gov_grants (id INT AUTO_INCREMENT PRIMARY KEY,
   request_id INT, user_id INT, database_id INT, access_level VARCHAR(20),
   granted_at DATETIME, expires_at DATETIME NULL, status VARCHAR(20) DEFAULT 'Active')""",
"""CREATE TABLE IF NOT EXISTS gov_risks (id INT AUTO_INCREMENT PRIMARY KEY,
   user_id INT, database_id INT, description VARCHAR(255), severity VARCHAR(20),
   status VARCHAR(20) DEFAULT 'Open', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
"""CREATE TABLE IF NOT EXISTS gov_audit (id INT AUTO_INCREMENT PRIMARY KEY,
   actor VARCHAR(100), action VARCHAR(60), details VARCHAR(255),
   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
]

USERS = [("Aarav Sharma","aarav@corp.com","Engineering","Backend Developer"),
 ("Priya Verma","priya@corp.com","Data Science","Data Analyst"),
 ("Rohan Mehta","rohan@corp.com","Finance","Accountant"),
 ("Sneha Kapoor","sneha@corp.com","HR","HR Manager"),
 ("Vikram Singh","vikram@corp.com","IT Ops","DBA"),
 ("Ananya Iyer","ananya@corp.com","Engineering","QA Engineer"),
 ("Karan Malhotra","karan@corp.com","Sales","Sales Lead"),
 ("Meera Nair","meera@corp.com","Security","Security Analyst")]
DBS = [("customer_db","MySQL","Vikram Singh","Critical"),
 ("payroll_db","MySQL","Sneha Kapoor","Critical"),
 ("finance_db","PostgreSQL","Rohan Mehta","High"),
 ("analytics_db","PostgreSQL","Priya Verma","Medium"),
 ("inventory_db","MySQL","Vikram Singh","Low"),
 ("logs_db","MongoDB","Meera Nair","Medium")]
# user_id, db_id, level, days, reason, status
REQS = [(1,1,"READ",7,"Debug customer ticket #4821","Approved"),
 (2,4,"WRITE",30,"Build churn model tables","Approved"),
 (3,3,"READ",0,"Quarterly audit reporting","Approved"),
 (6,5,"WRITE",14,"Test data refresh","Approved"),
 (7,1,"ALL",0,"Need full access for campaign export","Pending"),
 (1,2,"READ",3,"Verify salary API output","Pending"),
 (8,6,"READ",10,"Incident investigation","Pending"),
 (4,3,"WRITE",5,"Bonus payout entries","Rejected")]

def main():
    db = get_connection()
    if db is None:
        print("Database connection failed."); return
    c = db.cursor()
    for s in SCHEMA: c.execute(s)
    c.execute("SELECT COUNT(*) FROM gov_users")
    if c.fetchone()[0] == 0:
        c.executemany("INSERT INTO gov_users(full_name,email,department,role) VALUES(%s,%s,%s,%s)", USERS)
        c.executemany("INSERT INTO gov_databases(db_name,engine,owner,sensitivity) VALUES(%s,%s,%s,%s)", DBS)
        now = datetime.now()
        for i,(u,d,l,days,r,st) in enumerate(REQS):
            made = now - timedelta(days=10-i)
            dec = made + timedelta(hours=3) if st != "Pending" else None
            c.execute("INSERT INTO gov_requests(user_id,database_id,access_level,duration_days,reason,status,created_at,decided_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",(u,d,l,days,r,st,made,dec))
            rid = c.lastrowid
            if st == "Approved":
                exp = dec + timedelta(days=days) if days else None
                c.execute("INSERT INTO gov_grants(request_id,user_id,database_id,access_level,granted_at,expires_at) VALUES(%s,%s,%s,%s,%s,%s)",(rid,u,d,l,dec,exp))
            c.execute("INSERT INTO gov_audit(actor,action,details,created_at) VALUES(%s,%s,%s,%s)",("system","REQUEST_CREATED",f"Request #{rid} created for {l} access",made))
            if dec: c.execute("INSERT INTO gov_audit(actor,action,details,created_at) VALUES(%s,%s,%s,%s)",("admin","REQUEST_"+st.upper(),f"Request #{rid} {st.lower()}",dec))
        c.executemany("INSERT INTO gov_risks(user_id,database_id,description,severity,status) VALUES(%s,%s,%s,%s,%s)",[
         (7,1,"Full (ALL) access requested on a Critical database","Critical","Open"),
         (3,3,"Permanent access granted with no expiry on High-sensitivity data","High","Open"),
         (2,4,"Write access held for 30 days","Medium","Resolved"),
         (1,2,"Cross-department request to payroll data","High","Open")])
        print("Demo data inserted.")
    c.execute("SELECT COUNT(*) FROM admin")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO admin(username,password) VALUES(%s,%s)",("admin",generate_password_hash("admin123")))
        print("Default admin created -> username: admin  password: admin123")
    db.commit(); c.close(); db.close()
    print("Database ready.")

if __name__ == "__main__":
    main()
