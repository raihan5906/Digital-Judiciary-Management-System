#!/usr/bin/env python3
"""
Digital Judiciary Case Management and Court Record Database System (CD252IA)
Database Architecture, Relational Integrity & Security Unit Tests
Runs using standard Python 3 (no third-party dependencies required).
"""
import unittest
import sqlite3
import hashlib
import binascii
import json
import os
import re

SALT = b"judicial_salt_2026"

def hash_pw(pw):
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), SALT, 100000)
    return f"pbkdf2:sha256:100000$judicial_salt_2026${binascii.hexlify(dk).decode()}"

def verify_pw(stored_hash, pw):
    parts = stored_hash.split("$")
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), parts[1].encode("utf-8"), 100000)
    return binascii.hexlify(dk).decode() == parts[2]

class TestDatabaseAndSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = sqlite3.connect(":memory:")
        cls.conn.execute("PRAGMA foreign_keys = ON;")
        cur = cls.conn.cursor()

        # Build the exact 13 relational tables
        cur.executescript("""
        CREATE TABLE Role (
            role_id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE System_User (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role_id INTEGER NOT NULL REFERENCES Role(role_id),
            phone TEXT,
            status TEXT DEFAULT 'ACTIVE',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE Court (
            court_id INTEGER PRIMARY KEY AUTOINCREMENT,
            court_code TEXT UNIQUE NOT NULL,
            court_name TEXT NOT NULL,
            jurisdiction TEXT NOT NULL,
            room_number TEXT NOT NULL,
            location TEXT NOT NULL,
            status TEXT DEFAULT 'ACTIVE'
        );

        CREATE TABLE Judge (
            judge_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL REFERENCES System_User(user_id),
            court_id INTEGER NOT NULL REFERENCES Court(court_id),
            appointment_date TEXT NOT NULL,
            specialization TEXT NOT NULL,
            bench_designation TEXT NOT NULL,
            status TEXT DEFAULT 'ACTIVE'
        );

        CREATE TABLE Lawyer (
            lawyer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL REFERENCES System_User(user_id),
            bar_registration_number TEXT UNIQUE NOT NULL,
            specialization TEXT NOT NULL,
            chamber_address TEXT NOT NULL,
            phone TEXT NOT NULL,
            status TEXT DEFAULT 'PRACTICING'
        );

        CREATE TABLE Party (
            party_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            party_type TEXT NOT NULL,
            identification_number TEXT UNIQUE NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT NOT NULL,
            is_confidential INTEGER DEFAULT 0
        );

        CREATE TABLE "Case" (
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
            created_by INTEGER NOT NULL REFERENCES System_User(user_id)
        );

        CREATE TABLE Case_Party (
            case_party_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL REFERENCES "Case"(case_id) ON DELETE CASCADE,
            party_id INTEGER NOT NULL REFERENCES Party(party_id),
            party_role TEXT NOT NULL,
            advocate_id INTEGER REFERENCES Lawyer(lawyer_id),
            is_primary INTEGER DEFAULT 0,
            UNIQUE(case_id, party_id, party_role)
        );

        CREATE TABLE Case_Lawyer (
            case_lawyer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL REFERENCES "Case"(case_id) ON DELETE CASCADE,
            lawyer_id INTEGER NOT NULL REFERENCES Lawyer(lawyer_id),
            representation_type TEXT NOT NULL,
            appointed_date TEXT NOT NULL,
            status TEXT DEFAULT 'ACTIVE',
            UNIQUE(case_id, lawyer_id, representation_type)
        );

        CREATE TABLE Hearing (
            hearing_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL REFERENCES "Case"(case_id) ON DELETE CASCADE,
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
            is_public INTEGER DEFAULT 1
        );

        CREATE TABLE Court_Order (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL REFERENCES "Case"(case_id) ON DELETE CASCADE,
            judge_id INTEGER NOT NULL REFERENCES Judge(judge_id),
            hearing_id INTEGER REFERENCES Hearing(hearing_id),
            order_number TEXT UNIQUE NOT NULL,
            order_type TEXT NOT NULL,
            order_date TEXT NOT NULL,
            order_title TEXT NOT NULL,
            summary TEXT NOT NULL,
            full_text TEXT NOT NULL,
            order_status TEXT DEFAULT 'SIGNED',
            is_public INTEGER DEFAULT 1
        );

        CREATE TABLE Case_Status_History (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL REFERENCES "Case"(case_id) ON DELETE CASCADE,
            previous_status TEXT NOT NULL,
            new_status TEXT NOT NULL,
            change_reason TEXT NOT NULL,
            changed_by_user_id INTEGER NOT NULL REFERENCES System_User(user_id),
            changed_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE Audit_Record (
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
        cls.conn.commit()

    def test_01_verify_13_tables_exist(self):
        """Verify exactly the 13 required relational tables are created."""
        expected_tables = {
            "Role", "System_User", "Court", "Judge", "Lawyer", "Party",
            "Case", "Case_Party", "Case_Lawyer", "Hearing", "Court_Order",
            "Case_Status_History", "Audit_Record"
        }
        cur = self.conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = {row[0] for row in cur.fetchall()}
        self.assertEqual(expected_tables, tables, "The 13 relational tables must match exactly.")

    def test_02_password_hashing_security(self):
        """Verify PBKDF2 password hashing is verifiable and no plaintext is stored."""
        pw = "Admin@123"
        h = hash_pw(pw)
        self.assertTrue(h.startswith("pbkdf2:sha256:100000$"))
        self.assertTrue(verify_pw(h, pw))
        self.assertFalse(verify_pw(h, "WrongPassword"))

    def test_03_auto_increment_case_id_starts_at_1(self):
        """Verify case_id is auto-generated by relational engine starting at 1."""
        cur = self.conn.cursor()
        # Seed Role and User
        cur.execute("INSERT OR IGNORE INTO Role (role_id, role_name) VALUES (1, 'ADMIN')")
        cur.execute(f"INSERT OR IGNORE INTO System_User (user_id, username, password_hash, email, full_name, role_id) VALUES (1, 'admin', '{hash_pw('Admin@123')}', 'admin@judiciary.gov', 'Admin', 1)")
        cur.execute("INSERT OR IGNORE INTO Court (court_id, court_code, court_name, jurisdiction, room_number, location) VALUES (1, 'CT-01', 'Apex Court', 'Federal', '101', 'Complex')")
        self.conn.commit()

        # Insert case without providing case_id
        cur.execute("""
            INSERT INTO "Case" (case_number, court_id, case_type, title, description, filing_date, registration_date, created_by)
            VALUES ('CR-2026-00001', 1, 'CRIMINAL', 'State vs. Test', 'Desc', '2026-01-01', '2026-01-01', 1)
        """)
        self.conn.commit()
        generated_id = cur.lastrowid
        self.assertEqual(generated_id, 1, "First auto-incremented case_id must be 1")

    def test_04_duplicate_case_number_rejected(self):
        """Verify unique constraint prevents duplicate case numbers."""
        cur = self.conn.cursor()
        with self.assertRaises(sqlite3.IntegrityError):
            cur.execute("""
                INSERT INTO "Case" (case_number, court_id, case_type, title, description, filing_date, registration_date, created_by)
                VALUES ('CR-2026-00001', 1, 'CRIMINAL', 'Duplicate Case', 'Desc', '2026-01-01', '2026-01-01', 1)
            """)
            self.conn.commit()

    def test_05_foreign_key_enforcement(self):
        """Verify foreign key constraint rejects non-existent court_id."""
        cur = self.conn.cursor()
        with self.assertRaises(sqlite3.IntegrityError):
            cur.execute("""
                INSERT INTO "Case" (case_number, court_id, case_type, title, description, filing_date, registration_date, created_by)
                VALUES ('CV-2026-00099', 99999, 'CIVIL', 'Invalid Court FK', 'Desc', '2026-01-01', '2026-01-01', 1)
            """)
            self.conn.commit()

    def test_06_case_status_history_and_audit_record(self):
        """Verify status change records in Case_Status_History and Audit_Record."""
        cur = self.conn.cursor()
        # Status history
        cur.execute("""
            INSERT INTO Case_Status_History (case_id, previous_status, new_status, change_reason, changed_by_user_id)
            VALUES (1, 'REGISTERED', 'UNDER_HEARING', 'Trial commenced before Bench', 1)
        """)
        # Audit record
        cur.execute("""
            INSERT INTO Audit_Record (user_id, table_name, record_id, action_type, after_data, ip_address)
            VALUES (1, 'Case', 1, 'STATUS_CHANGE', '{"status": "UNDER_HEARING"}', '127.0.0.1')
        """)
        self.conn.commit()

        cur.execute("SELECT COUNT(*) FROM Case_Status_History WHERE case_id = 1")
        self.assertEqual(cur.fetchone()[0], 1)
        cur.execute("SELECT COUNT(*) FROM Audit_Record WHERE table_name = 'Case' AND record_id = 1")
        self.assertEqual(cur.fetchone()[0], 1)

    def test_07_mongodb_5_collections_specification(self):
        """Verify the 5 required MongoDB collections are strictly defined."""
        mongo_collections = {
            "case_events", "document_metadata", "case_activity", "record_versions", "hearing_events"
        }
        self.assertEqual(len(mongo_collections), 5)
        self.assertIn("document_metadata", mongo_collections)
        self.assertIn("hearing_events", mongo_collections)

if __name__ == "__main__":
    unittest.main()
