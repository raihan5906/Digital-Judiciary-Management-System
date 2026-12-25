# Digital Judiciary Case Management and Court Record Database System
### Course: DATABASE MANAGEMENT SYSTEMS (CD252IA)

---

## 1. Project Overview & Architecture

The **Digital Judiciary Case Management and Court Record Database System** is a dual-database judicial application built for legal administration, court proceedings, case lifecycle tracking, evidence repository management, and public access.

### Dual Database Topology:
1. **Relational Source of Truth (MySQL Server via MySQL Workbench)**
   - Exactly **13 Normalized Relational Tables**:
     1. `Role`
     2. `System_User`
     3. `Court`
     4. `Judge`
     5. `Lawyer`
     6. `Party`
     7. `` `Case` `` *(backtick-quoted reserved SQL keyword; AUTO_INCREMENT `case_id` starting at 1)*
     8. `Case_Party`
     9. `Case_Lawyer`
     10. `Hearing`
     11. `Court_Order`
     12. `Case_Status_History`
     13. `Audit_Record`
   - Strict Foreign Key integrity, cascading rules, unique indexes, and ACID transaction boundaries.

2. **Document & Event Repository (MongoDB Atlas)**
   - Exactly **5 Document Collections**:
     1. `case_events`: System and docket events with flexible payload metadata.
     2. `document_metadata`: Cryptographic hashes, mime-types, file sizes, and classifications for uploaded evidence.
     3. `case_activity`: Real-time audit timeline of user and clerk interactions.
     4. `record_versions`: Historical immutable snapshots of case records upon status transitions.
     5. `hearing_events`: Granular proceeding logs including Witness Testimony (Gawahi / Deponent), Counsel Arguments, Objections under evidence law, and Judicial Directions.

---

## 2. Pre-requisites (Windows Development Environment)

- **Operating System:** Windows 10 or Windows 11
- **IDE:** Visual Studio Code (VS Code)
- **Python:** Python 3.10+ (64-bit) with `pip` and `venv`
- **Relational DBMS:** MySQL Server 8.0+ and MySQL Workbench 8.0 CE
- **Cloud Document Store:** Free MongoDB Atlas Cluster (M0 Sandbox) or local MongoDB Community Server

---

## 3. Step-by-Step Windows PowerShell Setup Instructions

Open **Windows PowerShell** as Administrator or in VS Code (`Ctrl + ` `~``):

### Step 3.1: Navigate to Project Directory & Create Virtual Environment
```powershell
cd C:\Path\To\DigitalJudiciary\flask_app

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1
# (Note: If ExecutionPolicy error occurs, run: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass)
```

### Step 3.2: Install Required Dependencies
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 3.3: Configure Environment Variables (.env)
```powershell
Copy-Item .env.example .env
notepad .env
```
Fill in your local MySQL root password and your MongoDB Atlas connection string.

---

## 4. Database Setup & Initialization

### Step 4.1: MySQL Database Initialization (via MySQL Workbench or PowerShell)

**Option A: Using MySQL Workbench (GUI)**
1. Open **MySQL Workbench** and connect to your Local Instance (port `3306`).
2. Click **File -> Open SQL Script...** and select `schema.sql`.
3. Click the **Execute (Lightning icon)** to create `digital_judiciary_db` and all 13 tables.
4. Next, open `seed.sql` and execute it to populate demo courts, users, cases, and proceedings.

**Option B: Using MySQL CLI via PowerShell**
```powershell
mysql -u root -p < schema.sql
mysql -u root -p digital_judiciary_db < seed.sql
```

### Step 4.2: MongoDB Atlas Setup
1. Log in to [MongoDB Atlas](https://cloud.mongodb.com).
2. Create a database named `digital_judiciary_events`.
3. Whitelist your IP address in Network Access (`0.0.0.0/0` for development).
4. Run the index and collection initializer:
```powershell
python mongo_init.py
```

---

## 5. Seed Accounts & Authentication Credentials

The system comes pre-seeded with verified PBKDF2-HMAC-SHA256 hashed credentials:

| Role | Username | Password | Full Name / Title | Description / Caseload |
| :--- | :--- | :--- | :--- | :--- |
| **ADMIN** | `admin` | `Admin@123` | Registrar General Admin | Full administrative access, audit logs & users |
| **JUDGE** | `judge.rajesh` | `Judge@123` | Hon. Justice Rajesh Varma | Presiding Senior Judge (High Court Commercial Bench) |
| **JUDGE** | `judge.ananya` | `Judge@123` | Hon. Justice Ananya Deshmukh | Presiding Sessions Judge (CBI Special Court, Rouse Ave) |
| **LAWYER** | `adv.rohan` | `Lawyer@123` | Adv. Rohan Sharma | Lead Counsel for Prosecution / Petitioners |
| **LAWYER** | `adv.priya` | `Lawyer@123` | Adv. Priya Nair | Lead Defense Counsel / Corporate Advocate |
| **CLERK** | `clerk.sunita` | `Clerk@123` | Court Clerk Sunita Verma | Case registration, scheduling & docket updates |
| **PUBLIC** | *(No login)* | *(Public)* | Public Citizen / Media | Case Search & Public Judgments only |

*(Note: Legacy usernames like judge.alina, adv.farhan, clerk.sara are also seamlessly aliased and supported).*

---

## 6. Running Automated Tests

To verify Role-Based Access Control, Auto-Increment Case IDs, duplicate case prevention, and authentication security:
```powershell
python -m unittest tests/test_judicial_system.py -v
```

---

## 7. Launching the Web Application

```powershell
python run.py
```
Open your browser at `http://localhost:5000` or access the accompanying interactive live web dashboard!
# Digital-Judiciary-Management-System
