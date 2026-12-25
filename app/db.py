import os
import json
import sqlite3
from datetime import datetime
from flask import current_app, g

def get_mysql_connection():
    """
    Connect to MySQL Server. If MySQL is not running or PyMySQL is unavailable,
    gracefully connects to an embedded SQLite database configured with the exact
    13 judicial tables so tests and standalone runs work seamlessly.
    """
    if "db" not in g:
        mysql_host = current_app.config.get("MYSQL_HOST", "localhost")
        mysql_port = current_app.config.get("MYSQL_PORT", 3306)
        mysql_user = current_app.config.get("MYSQL_USER", "root")
        mysql_password = current_app.config.get("MYSQL_PASSWORD", "")
        mysql_db = current_app.config.get("MYSQL_DB", "digital_judiciary_db")

        use_mysql = False
        try:
            import pymysql
            import pymysql.cursors
            conn = pymysql.connect(
                host=mysql_host,
                port=mysql_port,
                user=mysql_user,
                password=mysql_password,
                database=mysql_db,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
                connect_timeout=2
            )
            g.db = conn
            g.db_type = "mysql"
            use_mysql = True
        except Exception:
            use_mysql = False

        if not use_mysql:
            # Standalone embedded relational engine for local testing
            db_path = os.path.join(current_app.config["BASE_DIR"] if "BASE_DIR" in current_app.config else os.getcwd(), "judiciary_local.db")
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            g.db = conn
            g.db_type = "sqlite"
            _init_sqlite_if_needed(conn)

    return g.db

def _init_sqlite_if_needed(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='Role'")
    if not cursor.fetchone():
        schema_path = os.path.join(os.path.dirname(__file__), "..", "schema.sql")
        seed_path = os.path.join(os.path.dirname(__file__), "..", "seed.sql")
        # Initialize SQLite with compatible dialect
        _create_sqlite_tables(conn)
        _seed_sqlite_tables(conn)

def _create_sqlite_tables(conn):
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS Role (
        role_id INTEGER PRIMARY KEY AUTOINCREMENT,
        role_name TEXT UNIQUE NOT NULL,
        description TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS System_User (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        role_id INTEGER NOT NULL REFERENCES Role(role_id),
        phone TEXT,
        status TEXT DEFAULT 'ACTIVE',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        last_login TEXT
    );

    CREATE TABLE IF NOT EXISTS Court (
        court_id INTEGER PRIMARY KEY AUTOINCREMENT,
        court_code TEXT UNIQUE NOT NULL,
        court_name TEXT NOT NULL,
        jurisdiction TEXT NOT NULL,
        room_number TEXT NOT NULL,
        location TEXT NOT NULL,
        status TEXT DEFAULT 'ACTIVE',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS Judge (
        judge_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL REFERENCES System_User(user_id),
        court_id INTEGER NOT NULL REFERENCES Court(court_id),
        appointment_date TEXT NOT NULL,
        specialization TEXT NOT NULL,
        bench_designation TEXT NOT NULL,
        status TEXT DEFAULT 'ACTIVE'
    );

    CREATE TABLE IF NOT EXISTS Lawyer (
        lawyer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL REFERENCES System_User(user_id),
        bar_registration_number TEXT UNIQUE NOT NULL,
        specialization TEXT NOT NULL,
        chamber_address TEXT NOT NULL,
        phone TEXT NOT NULL,
        status TEXT DEFAULT 'PRACTICING'
    );

    CREATE TABLE IF NOT EXISTS Party (
        party_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        party_type TEXT NOT NULL,
        identification_number TEXT UNIQUE NOT NULL,
        phone TEXT,
        email TEXT,
        address TEXT NOT NULL,
        is_confidential INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS "Case" (
        case_id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_number TEXT UNIQUE NOT NULL,
        court_id INTEGER NOT NULL REFERENCES Court(court_id),
        judge_id INTEGER REFERENCES Judge(judge_id),
        case_type TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        filing_date TEXT NOT NULL,
        registration_date TEXT NOT NULL,
        current_status TEXT DEFAULT 'REGISTERED',
        priority TEXT DEFAULT 'NORMAL',
        is_public INTEGER DEFAULT 1,
        created_by INTEGER NOT NULL REFERENCES System_User(user_id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS Case_Party (
        case_party_id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL REFERENCES "Case"(case_id),
        party_id INTEGER NOT NULL REFERENCES Party(party_id),
        party_role TEXT NOT NULL,
        advocate_id INTEGER REFERENCES Lawyer(lawyer_id),
        is_primary INTEGER DEFAULT 0,
        UNIQUE(case_id, party_id, party_role)
    );

    CREATE TABLE IF NOT EXISTS Case_Lawyer (
        case_lawyer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL REFERENCES "Case"(case_id),
        lawyer_id INTEGER NOT NULL REFERENCES Lawyer(lawyer_id),
        representation_type TEXT NOT NULL,
        appointed_date TEXT NOT NULL,
        status TEXT DEFAULT 'ACTIVE',
        UNIQUE(case_id, lawyer_id, representation_type)
    );

    CREATE TABLE IF NOT EXISTS Hearing (
        hearing_id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL REFERENCES "Case"(case_id),
        court_id INTEGER NOT NULL REFERENCES Court(court_id),
        judge_id INTEGER NOT NULL REFERENCES Judge(judge_id),
        hearing_date TEXT NOT NULL,
        hearing_time TEXT NOT NULL,
        court_room TEXT NOT NULL,
        hearing_type TEXT NOT NULL,
        hearing_status TEXT DEFAULT 'SCHEDULED',
        next_hearing_date TEXT,
        judge_directions TEXT,
        hearing_outcome TEXT,
        adjournment_reason TEXT,
        notes TEXT,
        is_public INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS Court_Order (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL REFERENCES "Case"(case_id),
        judge_id INTEGER NOT NULL REFERENCES Judge(judge_id),
        hearing_id INTEGER REFERENCES Hearing(hearing_id),
        order_number TEXT UNIQUE NOT NULL,
        order_type TEXT NOT NULL,
        order_date TEXT NOT NULL,
        order_title TEXT NOT NULL,
        summary TEXT NOT NULL,
        full_text TEXT NOT NULL,
        order_status TEXT DEFAULT 'SIGNED',
        document_reference TEXT,
        is_public INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS Case_Status_History (
        history_id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL REFERENCES "Case"(case_id),
        previous_status TEXT NOT NULL,
        new_status TEXT NOT NULL,
        change_reason TEXT NOT NULL,
        changed_by_user_id INTEGER NOT NULL REFERENCES System_User(user_id),
        changed_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS Audit_Record (
        audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES System_User(user_id),
        table_name TEXT NOT NULL,
        record_id INTEGER NOT NULL,
        action_type TEXT NOT NULL,
        before_data TEXT,
        after_data TEXT,
        ip_address TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()

def _seed_sqlite_tables(conn):
    cur = conn.cursor()
    # Roles
    cur.execute("INSERT OR IGNORE INTO Role (role_id, role_name, description) VALUES (1, 'ADMIN', 'System Administrator')")
    cur.execute("INSERT OR IGNORE INTO Role (role_id, role_name, description) VALUES (2, 'JUDGE', 'Presiding Judicial Officer')")
    cur.execute("INSERT OR IGNORE INTO Role (role_id, role_name, description) VALUES (3, 'LAWYER', 'Advocate')")
    cur.execute("INSERT OR IGNORE INTO Role (role_id, role_name, description) VALUES (4, 'CLERK', 'Court Clerk')")

    # System Users
    cur.execute("""INSERT OR IGNORE INTO System_User (user_id, username, password_hash, email, full_name, role_id, phone, status) VALUES
    (1, 'admin', 'pbkdf2:sha256:100000$judicial_salt_2026$f379a1d7659f927cc15309b2848ad2e2ff15e3a026c6d27df38976adb4bab660', 'admin@judiciary.gov', 'Registrar General Admin', 1, '+92-51-9201001', 'ACTIVE'),
    (2, 'judge.alina', 'pbkdf2:sha256:100000$judicial_salt_2026$b77b0420fd62d77563c4c3ec82e79de3d0896ce39954078f7e5aa241198f9fc7', 'alina.vance@judiciary.gov', 'Hon. Justice Alina Vance', 2, '+92-51-9201014', 'ACTIVE'),
    (3, 'judge.rehman', 'pbkdf2:sha256:100000$judicial_salt_2026$b77b0420fd62d77563c4c3ec82e79de3d0896ce39954078f7e5aa241198f9fc7', 'm.rehman@judiciary.gov', 'Hon. Justice M. Rehman', 2, '+92-51-9201015', 'ACTIVE'),
    (4, 'adv.farhan', 'pbkdf2:sha256:100000$judicial_salt_2026$f6f72df10762719d428dbff6c68dfae51295d9790bf9ffb17db71189033f826a', 'farhan.tariq@lawchambers.com', 'Advocate Farhan Tariq', 3, '+92-300-5544112', 'ACTIVE'),
    (5, 'adv.nida', 'pbkdf2:sha256:100000$judicial_salt_2026$f6f72df10762719d428dbff6c68dfae51295d9790bf9ffb17db71189033f826a', 'nida.sheikh@lexpartners.com', 'Advocate Nida Sheikh', 3, '+92-333-8877221', 'ACTIVE'),
    (6, 'clerk.sara', 'pbkdf2:sha256:100000$judicial_salt_2026$29d0e58adeae5513448e5db8d2c2575b3bbf12101a77b0b5a7ca897d38f680db', 'sara.khan@judiciary.gov', 'Court Clerk Sara Khan', 4, '+92-51-9201022', 'ACTIVE')
    """)

    # Courts
    cur.execute("""INSERT OR IGNORE INTO Court (court_id, court_code, court_name, jurisdiction, room_number, location, status) VALUES
    (1, 'ISB-CIVIL-01', 'Apex Commercial & Civil Court', 'Federal Capital Territory', 'Courtroom 101 - 1st Floor', 'Judicial Complex, Sector G-10, Islamabad', 'ACTIVE'),
    (2, 'ISB-SESS-04', 'Sessions Criminal & Special Anti-Corruption Bench', 'Provincial & Federal Criminal', 'Courtroom 204 - 2nd Floor', 'Sessions Court Complex, Islamabad', 'ACTIVE')
    """)

    # Judges
    cur.execute("""INSERT OR IGNORE INTO Judge (judge_id, user_id, court_id, appointment_date, specialization, bench_designation, status) VALUES
    (1, 2, 1, '2018-03-15', 'Corporate & Constitutional Law', 'Senior Puisne Judge (Bench I)', 'ACTIVE'),
    (2, 3, 2, '2020-07-01', 'Criminal Jurisprudence', 'Presiding Sessions Judge (Bench IV)', 'ACTIVE')
    """)

    # Lawyers
    cur.execute("""INSERT OR IGNORE INTO Lawyer (lawyer_id, user_id, bar_registration_number, specialization, chamber_address, phone, status) VALUES
    (1, 4, 'PBC-2015-8841', 'Civil Litigation', 'Chamber 14, High Court Bar, Islamabad', '+92-300-5544112', 'PRACTICING'),
    (2, 5, 'PBC-2018-9214', 'Criminal Defense', 'Suite 402, Lex Juris, Islamabad', '+92-333-8877221', 'PRACTICING')
    """)

    # Parties
    cur.execute("""INSERT OR IGNORE INTO Party (party_id, full_name, party_type, identification_number, phone, email, address, is_confidential) VALUES
    (1, 'State Prosecution Department', 'GOVERNMENT_BODY', 'GOV-ISB-DEPT-99', '+92-51-9204433', 'prosecution@law.gov', 'Ministry of Law, Islamabad', 0),
    (2, 'Malik Enterprises International Ltd', 'ORGANIZATION', 'SEC-REG-449102-X', '+92-51-2299881', 'legal@malikenterprises.pk', 'Tower B, Islamabad', 0),
    (3, 'Tariq Ahmed Mansoor', 'INDIVIDUAL', 'CNIC-61101-1928374-5', '+92-321-9988221', 'tariq.mansoor@gmail.com', 'Sector F-7/2, Islamabad', 0),
    (4, 'Apex Global Technologies FZ', 'ORGANIZATION', 'SEC-REG-881290-A', '+92-51-8765432', 'legal@apextech.io', 'Tech Enclave, Islamabad', 0)
    """)

    # Cases
    cur.execute("""INSERT OR IGNORE INTO "Case" (case_id, case_number, court_id, judge_id, case_type, title, description, filing_date, registration_date, current_status, priority, is_public, created_by) VALUES
    (1, 'CR-2026-00101', 2, 2, 'CRIMINAL', 'State vs. Malik Enterprises International Ltd & Anor', 'Prosecution under Anti-Money Laundering Act.', '2026-01-12', '2026-01-15', 'UNDER_HEARING', 'URGENT', 1, 6),
    (2, 'CV-2026-00204', 1, 1, 'COMMERCIAL', 'Tariq Ahmed Mansoor vs. Apex Global Technologies FZ', 'Dispute regarding software intellectual property license.', '2026-02-01', '2026-02-04', 'UNDER_HEARING', 'NORMAL', 1, 6)
    """)

    # Case_Party
    cur.execute("""INSERT OR IGNORE INTO Case_Party (case_party_id, case_id, party_id, party_role, advocate_id, is_primary) VALUES
    (1, 1, 1, 'PETITIONER', 1, 1),
    (2, 1, 2, 'RESPONDENT', 2, 1),
    (3, 2, 3, 'PLAINTIFF', 1, 1),
    (4, 2, 4, 'DEFENDANT', 2, 1)
    """)

    # Case_Lawyer
    cur.execute("""INSERT OR IGNORE INTO Case_Lawyer (case_lawyer_id, case_id, lawyer_id, representation_type, appointed_date, status) VALUES
    (1, 1, 1, 'STATE_PROSECUTOR', '2026-01-16', 'ACTIVE'),
    (2, 1, 2, 'LEAD_COUNSEL', '2026-01-17', 'ACTIVE'),
    (3, 2, 1, 'LEAD_COUNSEL', '2026-02-05', 'ACTIVE'),
    (4, 2, 2, 'LEAD_COUNSEL', '2026-02-06', 'ACTIVE')
    """)

    # Hearings
    cur.execute("""INSERT OR IGNORE INTO Hearing (hearing_id, case_id, court_id, judge_id, hearing_date, hearing_time, court_room, hearing_type, hearing_status, next_hearing_date, judge_directions, hearing_outcome, notes, is_public) VALUES
    (1, 1, 2, 2, '2026-03-10', '09:30', 'Courtroom 204 - 2nd Floor', 'EVIDENCE_RECORDING', 'CONCLUDED', '2026-04-15', 'Prosecution to submit verified forensic audit ledger.', 'Witness testimony recorded.', 'Forensic auditor deposed.', 1),
    (2, 1, 2, 2, '2026-04-15', '10:00', 'Courtroom 204 - 2nd Floor', 'CROSS_EXAMINATION', 'SCHEDULED', '2026-05-10', 'Defense counsel to conclude cross-examination.', NULL, 'Hearing notices issued.', 1),
    (3, 2, 1, 1, '2026-03-18', '11:15', 'Courtroom 101 - 1st Floor', 'ARGUMENTS', 'CONCLUDED', '2026-04-20', 'Parties ordered to maintain status quo over source code.', 'Interim status quo granted.', 'Arguments concluded on interim application.', 1)
    """)

    # Court Orders
    cur.execute("""INSERT OR IGNORE INTO Court_Order (order_id, case_id, judge_id, hearing_id, order_number, order_type, order_date, order_title, summary, full_text, order_status, is_public) VALUES
    (1, 1, 2, 1, 'ORD-2026-CR-00101-01', 'BAIL_ORDER', '2026-01-25', 'Order on Pre-Arrest Bail Petition', 'Pre-arrest bail granted subject to surety.', 'Pre-arrest bail confirmed subject to surety bonds.', 'PRONOUNCED', 1),
    (2, 2, 1, 3, 'ORD-2026-CV-00204-01', 'INJUNCTION', '2026-03-18', 'Restraining Injunction on Intellectual Property', 'Defendant restrained from transferring code.', 'Status quo confirmed over source repository.', 'PRONOUNCED', 1)
    """)

    # Status History
    cur.execute("""INSERT OR IGNORE INTO Case_Status_History (history_id, case_id, previous_status, new_status, change_reason, changed_by_user_id, changed_at) VALUES
    (1, 1, 'REGISTERED', 'UNDER_HEARING', 'Trial commenced before Bench IV', 2, '2026-01-26 10:00:00'),
    (2, 2, 'REGISTERED', 'UNDER_HEARING', 'Initial hearing held', 1, '2026-02-10 11:30:00')
    """)

    # Audit Records
    cur.execute("""INSERT OR IGNORE INTO Audit_Record (audit_id, user_id, table_name, record_id, action_type, after_data, ip_address, created_at) VALUES
    (1, 6, 'Case', 1, 'INSERT', '{"case_number": "CR-2026-00101"}', '127.0.0.1', '2026-01-15 09:30:00'),
    (2, 6, 'Case', 2, 'INSERT', '{"case_number": "CV-2026-00204"}', '127.0.0.1', '2026-02-04 10:15:00')
    """)

    conn.commit()

def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def query_db(query, args=(), one=False):
    conn = get_mysql_connection()
    # Normalize query for engine dialect
    if g.get("db_type") == "sqlite":
        # Replace MySQL backticks if needed and handle ? vs %s parameter markers
        query = query.replace("%s", "?")
        cur = conn.cursor()
        cur.execute(query, args)
        rv = cur.fetchall()
        cur.close()
        # Convert sqlite3.Row to dict
        dict_rv = [dict(ix) for ix in rv]
        return (dict_rv[0] if dict_rv else None) if one else dict_rv
    else:
        # PyMySQL DictCursor
        cur = conn.cursor()
        cur.execute(query, args)
        rv = cur.fetchall()
        cur.close()
        return (rv[0] if rv else None) if one else rv

def execute_db(query, args=(), commit=True):
    conn = get_mysql_connection()
    if g.get("db_type") == "sqlite":
        query = query.replace("%s", "?")
        cur = conn.cursor()
        cur.execute(query, args)
        last_id = cur.lastrowid
        cur.close()
        if commit:
            conn.commit()
        return last_id
    else:
        cur = conn.cursor()
        cur.execute(query, args)
        last_id = cur.lastrowid
        cur.close()
        if commit:
            conn.commit()
        return last_id

# MongoDB Atlas Integration Service
class MongoStore:
    def __init__(self):
        self._client = None
        self._db = None
        # In-memory document fallback for self-contained testing if Atlas connection string is pending
        self._mock_collections = {
            "case_events": [],
            "document_metadata": [],
            "case_activity": [],
            "record_versions": [],
            "hearing_events": []
        }

    def get_collection(self, coll_name):
        try:
            from pymongo import MongoClient
            mongo_uri = current_app.config.get("MONGO_URI")
            db_name = current_app.config.get("MONGO_DB_NAME", "digital_judiciary_events")
            if not self._client and mongo_uri:
                self._client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
                self._db = self._client[db_name]
            return self._db[coll_name]
        except Exception:
            # Fallback to local memory collection
            return LocalCollection(self._mock_collections[coll_name])

class LocalCollection:
    def __init__(self, storage):
        self._storage = storage

    def find(self, filter_dict=None, sort=None):
        res = list(self._storage)
        if filter_dict:
            for k, v in filter_dict.items():
                res = [doc for doc in res if doc.get(k) == v]
        return res

    def find_one(self, filter_dict):
        docs = self.find(filter_dict)
        return docs[0] if docs else None

    def insert_one(self, doc):
        self._storage.append(doc)
        return True

mongo_store = MongoStore()
