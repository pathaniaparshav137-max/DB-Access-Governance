
import secrets
import threading
import webbrowser

from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, session, flash
)

from werkzeug.security import check_password_hash
from Database import get_connection


app = Flask(
    __name__,
    static_folder="static",
    static_url_path="/static"
)

app.secret_key = secrets.token_hex(32)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.config["TEMPLATES_AUTO_RELOAD"] = True


# DATABASE READ FUNCTION
def q(sql, a=(), one=False):
    db = get_connection()

    if db is None:
        raise Exception("Database connection failed")

    try:
        c = db.cursor(dictionary=True)
        c.execute(sql, a)

        r = c.fetchone() if one else c.fetchall()

        c.close()
        return r

    finally:
        db.close()


# DATABASE WRITE FUNCTION
def ex(sql, a=()):
    db = get_connection()

    if db is None:
        raise Exception("Database connection failed")

    try:
        c = db.cursor()
        c.execute(sql, a)
        db.commit()

        i = c.lastrowid
        c.close()

        return i

    finally:
        db.close()


# AUDIT LOG
def log(action, details):
    ex(
        "INSERT INTO gov_audit(actor,action,details) VALUES(%s,%s,%s)",
        (session.get("admin", "system"), action, details)
    )


# LOGIN PROTECTION
def auth(f):
    @wraps(f)
    def w(*a, **k):
        if "admin" not in session:
            return redirect("/login")

        return f(*a, **k)

    return w


# GLOBAL TEMPLATE DATA
@app.context_processor
def inject():

    if "admin" not in session:
        return {}

    try:
        n = q(
            "SELECT COUNT(*) n FROM gov_requests WHERE status='Pending'",
            one=True
        )["n"]

    except Exception:
        app.logger.exception("Context processor error")
        n = 0

    return {
        "pending_count": n,
        "now": datetime.now().strftime("%d %b %Y")
    }


# DASHBOARD TEMPLATE
def show(page, **ctx):
    return render_template(
        "dashboard.html",
        page=page,
        username=session["admin"],
        **ctx
    )


# HOME
@app.route("/")
def home():
    return redirect("/login")


# ADMIN LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")

        try:
            admin = q(
                "SELECT * FROM admin WHERE username=%s",
                (u,),
                one=True
            )

            if admin and check_password_hash(admin["password"], p):

                session["admin"] = admin["username"]

                log("LOGIN", "Admin signed in")

                return redirect("/dashboard")

            error = "Invalid username or password!"

        except Exception:
            app.logger.exception("LOGIN DATABASE ERROR")
            error = "Database connection failed."

    # LOGIN PAGE ERROR LOGGING
    try:
        return render_template("login.html", error=error)

    except Exception:
        app.logger.exception("LOGIN PAGE RENDERING ERROR")
        raise


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# DASHBOARD
@app.route("/dashboard")
@auth
def dashboard():

    s = q("""
        SELECT
        (SELECT COUNT(*) FROM gov_users) users,
        (SELECT COUNT(*) FROM gov_databases) dbs,
        (SELECT COUNT(*) FROM gov_requests WHERE status='Pending') pending,
        (SELECT COUNT(*) FROM gov_grants WHERE status='Active') grants,
        (SELECT COUNT(*) FROM gov_risks WHERE status='Open') risks
    """, one=True)

    pend = q("""
        SELECT r.*, u.full_name, d.db_name
        FROM gov_requests r
        JOIN gov_users u ON u.id=r.user_id
        JOIN gov_databases d ON d.id=r.database_id
        WHERE r.status='Pending'
        ORDER BY r.id DESC
        LIMIT 5
    """)

    recent = q(
        "SELECT * FROM gov_audit ORDER BY id DESC LIMIT 7"
    )

    g = lambda sql, k: {
        r[k]: r["n"] for r in q(sql)
    }

    st = g(
        "SELECT status, COUNT(*) n FROM gov_requests GROUP BY status",
        "status"
    )

    lv = g(
        "SELECT access_level, COUNT(*) n FROM gov_requests GROUP BY access_level",
        "access_level"
    )

    sv = g(
        "SELECT severity, COUNT(*) n FROM gov_risks WHERE status='Open' GROUP BY severity",
        "severity"
    )

    top = q("""
        SELECT d.db_name, d.sensitivity, COUNT(*) n
        FROM gov_grants g
        JOIN gov_databases d ON d.id=g.database_id
        WHERE g.status='Active'
        GROUP BY d.db_name, d.sensitivity
        ORDER BY n DESC
        LIMIT 5
    """)

    score = max(
        5,
        min(100, 100 - s["risks"] * 9 - s["pending"] * 3)
    )

    return show(
        "dashboard",
        s=s,
        pend=pend,
        recent=recent,
        st=st,
        lv=lv,
        sv=sv,
        top=top,
        score=score
    )


# USERS
@app.route("/users", methods=["GET", "POST"])
@auth
def users():

    if request.method == "POST":

        f = request.form

        ex("""
            INSERT INTO gov_users(full_name,email,department,role)
            VALUES(%s,%s,%s,%s)
        """, (
            f["full_name"],
            f["email"],
            f["department"],
            f["role"]
        ))

        log("USER_ADDED", f["full_name"])

        flash("User added.", "ok")

        return redirect("/users")

    return show(
        "users",
        rows=q("SELECT * FROM gov_users ORDER BY id DESC")
    )


@app.route("/users/<int:i>/toggle", methods=["POST"])
@auth
def toggle_user(i):

    u = q(
        "SELECT * FROM gov_users WHERE id=%s",
        (i,),
        one=True
    )

    if not u:
        return redirect("/users")

    new = "Inactive" if u["status"] == "Active" else "Active"

    ex(
        "UPDATE gov_users SET status=%s WHERE id=%s",
        (new, i)
    )

    log("USER_STATUS", f"{u['full_name']} set {new}")

    return redirect("/users")


# DATABASES
@app.route("/databases", methods=["GET", "POST"])
@auth
def databases():

    if request.method == "POST":

        f = request.form

        ex("""
            INSERT INTO gov_databases(db_name,engine,owner,sensitivity)
            VALUES(%s,%s,%s,%s)
        """, (
            f["db_name"],
            f["engine"],
            f["owner"],
            f["sensitivity"]
        ))

        log("DATABASE_ADDED", f["db_name"])

        flash("Database registered.", "ok")

        return redirect("/databases")

    return show(
        "databases",
        rows=q("SELECT * FROM gov_databases ORDER BY id DESC")
    )


# ACCESS REQUESTS
@app.route("/requests", methods=["GET", "POST"])
@auth
def requests_page():

    if request.method == "POST":

        f = request.form

        uid = int(f["user_id"])
        did = int(f["database_id"])
        lvl = f["access_level"]
        days = int(f.get("duration_days") or 0)

        rid = ex("""
            INSERT INTO gov_requests
            (user_id,database_id,access_level,duration_days,reason)
            VALUES(%s,%s,%s,%s,%s)
        """, (
            uid, did, lvl, days, f["reason"]
        ))

        d = q(
            "SELECT * FROM gov_databases WHERE id=%s",
            (did,),
            one=True
        )

        crit = d["sensitivity"] in ("High", "Critical")

        if lvl == "ALL" or (crit and lvl != "READ") or (crit and days == 0):

            sev = "Critical" if lvl == "ALL" and crit else "High"

            ex("""
                INSERT INTO gov_risks
                (user_id,database_id,description,severity)
                VALUES(%s,%s,%s,%s)
            """, (
                uid,
                did,
                f"{lvl} access requested on {d['sensitivity']} database {d['db_name']}",
                sev
            ))

        log("REQUEST_CREATED", f"Request #{rid} created for {lvl} access")

        flash("Access request submitted.", "ok")

        return redirect("/requests")

    rows = q("""
        SELECT r.*, u.full_name, d.db_name, d.sensitivity
        FROM gov_requests r
        JOIN gov_users u ON u.id=r.user_id
        JOIN gov_databases d ON d.id=r.database_id
        ORDER BY r.id DESC
    """)

    return show(
        "requests",
        rows=rows,
        users=q("SELECT id,full_name FROM gov_users WHERE status='Active'"),
        dbs=q("SELECT id,db_name FROM gov_databases")
    )


# APPROVE OR REJECT REQUEST
@app.route("/requests/<int:i>/<action>", methods=["POST"])
@auth
def decide(i, action):

    r = q(
        "SELECT * FROM gov_requests WHERE id=%s AND status='Pending'",
        (i,),
        one=True
    )

    if r and action in ("approve", "reject"):

        now = datetime.now()

        if action == "approve":

            exp = (
                now + timedelta(days=r["duration_days"])
                if r["duration_days"] else None
            )

            ex("""
                INSERT INTO gov_grants
                (request_id,user_id,database_id,access_level,granted_at,expires_at)
                VALUES(%s,%s,%s,%s,%s,%s)
            """, (
                i,
                r["user_id"],
                r["database_id"],
                r["access_level"],
                now,
                exp
            ))

        status = "Approved" if action == "approve" else "Rejected"

        ex(
            "UPDATE gov_requests SET status=%s, decided_at=%s WHERE id=%s",
            (status, now, i)
        )

        log("REQUEST_" + status.upper(), f"Request #{i} {status.lower()}")

        flash(f"Request #{i} {status.lower()}.", "ok")

    return redirect(request.referrer or "/requests")


# ACCESS GRANTS
@app.route("/grants")
@auth
def grants():

    rows = q("""
        SELECT g.*, u.full_name, d.db_name
        FROM gov_grants g
        JOIN gov_users u ON u.id=g.user_id
        JOIN gov_databases d ON d.id=g.database_id
        ORDER BY g.id DESC
    """)

    return show("grants", rows=rows)


@app.route("/grants/<int:i>/revoke", methods=["POST"])
@auth
def revoke(i):

    ex(
        "UPDATE gov_grants SET status='Revoked' WHERE id=%s AND status='Active'",
        (i,)
    )

    log("GRANT_REVOKED", f"Grant #{i} revoked")

    flash("Access revoked.", "ok")

    return redirect("/grants")


@app.route("/grants/expire", methods=["POST"])
@auth
def expire():

    db = get_connection()

    if db is None:
        raise Exception("Database connection failed")

    try:
        c = db.cursor()

        c.execute("""
            UPDATE gov_grants
            SET status='Expired'
            WHERE status='Active'
            AND expires_at IS NOT NULL
            AND expires_at < NOW()
        """)

        n = c.rowcount
        db.commit()
        c.close()

    finally:
        db.close()

    log("EXPIRY_CHECK", f"{n} temporary grant(s) expired")

    flash(f"{n} grant(s) expired.", "ok")

    return redirect("/grants")


# SECURITY RISKS
@app.route("/risks")
@auth
def risks():

    rows = q("""
        SELECT k.*, u.full_name, d.db_name
        FROM gov_risks k
        JOIN gov_users u ON u.id=k.user_id
        JOIN gov_databases d ON d.id=k.database_id
        ORDER BY k.status='Resolved', k.id DESC
    """)

    return show("risks", rows=rows)


@app.route("/risks/<int:i>/resolve", methods=["POST"])
@auth
def resolve(i):

    ex(
        "UPDATE gov_risks SET status='Resolved' WHERE id=%s",
        (i,)
    )

    log("RISK_RESOLVED", f"Risk #{i} resolved")

    return redirect("/risks")


# AUDIT LOGS
@app.route("/audit")
@auth
def audit():

    return show(
        "audit",
        rows=q("SELECT * FROM gov_audit ORDER BY id DESC LIMIT 200")
    )


# RUN APPLICATION
if __name__ == "__main__":

    threading.Timer(
        1.5,
        lambda: webbrowser.open_new(
            "http://127.0.0.1:5000/login"
        )
    ).start()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )

