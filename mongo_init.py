#!/usr/bin/env python3
"""
==============================================================================
DATABASE MANAGEMENT SYSTEMS (CD252IA)
PROJECT: Digital Judiciary Case Management and Court Record Database System
SCRIPT: mongo_init.py - MongoDB Atlas Collections & Index Initializer
==============================================================================
This script connects to MongoDB Atlas using the MONGO_URI environment variable
and verifies/creates the exact 5 required collections with optimal indexes:
  1. case_events
  2. document_metadata
  3. case_activity
  4. record_versions
  5. hearing_events

Usage:
  python mongo_init.py
==============================================================================
"""

import os
import sys
from datetime import datetime

SAMPLE_DOCUMENT_METADATA = [
    {
        "document_id": "DOC-EVD-2026-001",
        "case_id": 1,
        "hearing_id": 1,
        "title": "Forensic Ledger & Foreign Wire Remittance Ledger",
        "document_type": "FINANCIAL_FORENSIC_EXHIBIT",
        "filename": "forensic_remittances_exhibit_a.pdf",
        "mime_type": "application/pdf",
        "file_size": 2457812,
        "storage_path": "uploads/evidence/case_1/forensic_remittances_exhibit_a.pdf",
        "uploader_user_id": 4,
        "upload_timestamp": "2026-03-08T10:15:00Z",
        "checksum": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "access_classification": "JUDICIAL_RESTRICTED",
        "description": "Certified ledger printouts authenticated by the Directorate of Forensic Financial Audit, New Delhi."
    },
    {
        "document_id": "DOC-EVD-2026-002",
        "case_id": 2,
        "hearing_id": 3,
        "title": "Master Software Architecture Licensing Agreement (2024)",
        "document_type": "CONTRACT_EXHIBIT",
        "filename": "software_licensing_contract_p1.pdf",
        "mime_type": "application/pdf",
        "file_size": 1184920,
        "storage_path": "uploads/evidence/case_2/software_licensing_contract_p1.pdf",
        "uploader_user_id": 4,
        "upload_timestamp": "2026-03-12T14:20:00Z",
        "checksum": "a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e",
        "access_classification": "CONFIDENTIAL",
        "description": "Executed intellectual property and non-compete instrument with digital certificate stamps under IT Act."
    }
]

SAMPLE_HEARING_EVENTS = [
    {
        "event_id": "HE-2026-001-A",
        "hearing_id": 1,
        "case_id": 1,
        "event_type": "PROCEEDING_ENTRY",
        "proceedings_entry": {
            "entry_type": "WITNESS_TESTIMONY",
            "witness_name": "Dr. Suresh Sharma, FCA (Senior Forensic Auditor)",
            "witness_title": "Director Forensic Audit, Central Audit Wing, New Delhi",
            "party_presenting": "Directorate of Prosecution, Govt. of NCT of Delhi",
            "testimony_summary": "Witness deposed that audited bank accounts 0091-1082-99 revealed 14 split offshore transactions bypassing normal interbank reporting thresholds between Nov 2024 and Dec 2025.",
            "objections_raised": "Defense counsel objected under Section 65B of Indian Evidence Act citing digital certificate verification requirements.",
            "judicial_ruling_on_objection": "Objection noted on record; witness directed to produce Section 65B verification certificate on next hearing.",
            "counsel_arguments": [
                {"counsel": "Advocate Rohan Deshmukh", "party": "State Prosecution", "argument": "Bank transcripts are certified under Banker's Books Evidence Act, 1891 (India)."},
                {"counsel": "Advocate Priya Nair", "party": "Defense", "argument": "Remittances constituted legitimate vendor advance disbursements for software imports."}
            ]
        },
        "timestamp": "2026-03-10T10:45:00Z"
    },
    {
        "event_id": "HE-2026-002-A",
        "hearing_id": 3,
        "case_id": 2,
        "event_type": "PROCEEDING_ENTRY",
        "proceedings_entry": {
            "entry_type": "ARGUMENTS",
            "witness_name": "Vikram Aditya Malhotra (Complainant)",
            "party_presenting": "Plaintiff",
            "testimony_summary": "Plaintiff confirmed sole authorship and git commit history of neural indexing algorithms prior to incorporation.",
            "objections_raised": "None.",
            "counsel_arguments": [
                {"counsel": "Advocate Rohan Deshmukh", "party": "Plaintiff", "argument": "Section 14 Copyright Act, 1957 creates statutory presumption in favor of registered author; interim injunction essential."},
                {"counsel": "Advocate Priya Nair", "party": "Defendant", "argument": "Agreement clause 18 mandates arbitration; municipal civil court lacks territorial jurisdiction."}
            ],
            "judge_directions": "Status quo confirmed over source repository. Defendant to file reply on jurisdiction by April 10."
        },
        "timestamp": "2026-03-18T12:15:00Z"
    }
]

SAMPLE_CASE_EVENTS = [
    {
        "event_id": "EVT-2026-0001",
        "case_id": 1,
        "event_type": "CASE_REGISTERED",
        "payload": {"case_number": "CR-2026-00101", "bench": "Sessions Court 04", "priority": "URGENT"},
        "actor_id": 6,
        "timestamp": "2026-01-15T09:30:00Z",
        "metadata": {"system_version": "v1.0", "source": "Clerk Registration Desk"}
    },
    {
        "event_id": "EVT-2026-0002",
        "case_id": 1,
        "event_type": "HEARING_CONCLUDED",
        "payload": {"hearing_id": 1, "next_hearing_date": "2026-04-15", "judge_id": 2},
        "actor_id": 2,
        "timestamp": "2026-03-10T11:30:00Z",
        "metadata": {"court_room": "Courtroom 204"}
    }
]

SAMPLE_CASE_ACTIVITY = [
    {
        "activity_id": "ACT-2026-0001",
        "case_id": 1,
        "actor_id": 6,
        "activity_type": "CASE_FILING",
        "summary": "Case record formally registered in Judicial Docket System",
        "details": "Filing verified by Clerk Sunita Verma under FIR 12/2026.",
        "created_at": "2026-01-15T09:30:00Z"
    },
    {
        "activity_id": "ACT-2026-0002",
        "case_id": 1,
        "actor_id": 2,
        "activity_type": "ORDER_PRONOUNCEMENT",
        "summary": "Pre-arrest bail order pronounced in open court",
        "details": "Surety bond amount fixed at ₹50,00,000.",
        "created_at": "2026-01-25T15:40:00Z"
    }
]

SAMPLE_RECORD_VERSIONS = [
    {
        "version_id": "VER-CASE-1-V1",
        "entity_type": "Case",
        "entity_id": 1,
        "version_number": 1,
        "snapshot": {
            "case_number": "CR-2026-00101",
            "current_status": "REGISTERED",
            "priority": "URGENT"
        },
        "modified_by": 6,
        "timestamp": "2026-01-15T09:30:00Z"
    },
    {
        "version_id": "VER-CASE-1-V2",
        "entity_type": "Case",
        "entity_id": 1,
        "version_number": 2,
        "snapshot": {
            "case_number": "CR-2026-00101",
            "current_status": "UNDER_HEARING",
            "priority": "URGENT"
        },
        "modified_by": 2,
        "timestamp": "2026-01-26T10:00:00Z"
    }
]

def init_mongo():
    mongo_uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
    db_name = os.environ.get("MONGO_DB_NAME", "digital_judiciary_events")
    print(f"Connecting to MongoDB: {mongo_uri} (Database: {db_name})")

    try:
        from pymongo import MongoClient
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=4000)
        client.server_info() # verify connection
        db = client[db_name]

        # 1. case_events
        db.case_events.create_index([("case_id", 1), ("timestamp", -1)])
        db.case_events.create_index([("event_type", 1)])

        # 2. document_metadata
        db.document_metadata.create_index([("case_id", 1)])
        db.document_metadata.create_index([("hearing_id", 1)])
        db.document_metadata.create_index([("document_id", 1)], unique=True)

        # 3. case_activity
        db.case_activity.create_index([("case_id", 1), ("created_at", -1)])

        # 4. record_versions
        db.record_versions.create_index([("entity_type", 1), ("entity_id", 1), ("version_number", 1)], unique=True)

        # 5. hearing_events
        db.hearing_events.create_index([("hearing_id", 1), ("timestamp", 1)])
        db.hearing_events.create_index([("case_id", 1)])

        print("Created indexes for all 5 MongoDB collections.")

        # Seed sample documents if empty
        if db.document_metadata.count_documents({}) == 0:
            db.document_metadata.insert_many(SAMPLE_DOCUMENT_METADATA)
        if db.hearing_events.count_documents({}) == 0:
            db.hearing_events.insert_many(SAMPLE_HEARING_EVENTS)
        if db.case_events.count_documents({}) == 0:
            db.case_events.insert_many(SAMPLE_CASE_EVENTS)
        if db.case_activity.count_documents({}) == 0:
            db.case_activity.insert_many(SAMPLE_CASE_ACTIVITY)
        if db.record_versions.count_documents({}) == 0:
            db.record_versions.insert_many(SAMPLE_RECORD_VERSIONS)

        print("MongoDB Atlas 5 collections successfully initialized with sample judicial data.")
    except Exception as e:
        print(f"MongoDB Atlas notice: {e}")
        print("Note: In environments without a live MongoDB instance, the application operates in resilient hybrid mode.")

if __name__ == "__main__":
    init_mongo()
