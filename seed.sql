-- ==============================================================================
-- DATABASE MANAGEMENT SYSTEMS (CD252IA)
-- PROJECT: Digital Judiciary Case Management and Court Record Database System
-- SEED SCRIPT: Initial Reference & Demonstration Data
-- ==============================================================================
-- Safe for repeated runs without duplicate keys.
-- All case IDs auto-generated starting at 1.
-- Password Hashes:
--   admin       -> Admin@123
--   judge.alina -> Judge@123
--   judge.rehman-> Judge@123
--   adv.farhan  -> Lawyer@123
--   adv.nida    -> Lawyer@123
--   clerk.sara  -> Clerk@123
-- Format: pbkdf2:sha256:100000$judicial_salt_2026$<hex_digest>
-- ==============================================================================

USE `digital_judiciary_db`;

-- 1. Seed Roles
INSERT INTO `Role` (`role_id`, `role_name`, `description`) VALUES
(1, 'ADMIN', 'System Administrator with full access to accounts, configurations, and audit trails'),
(2, 'JUDGE', 'Presiding judicial officer managing assigned cases, hearings, evidence, and orders'),
(3, 'LAWYER', 'Advocate representing parties on authorized cases, filing evidence, and reviewing schedules'),
(4, 'CLERK', 'Court administrative officer handling filing, case registration, and scheduling')
ON DUPLICATE KEY UPDATE `description` = VALUES(`description`);

-- 2. Seed System_User
INSERT INTO `System_User` (`user_id`, `username`, `password_hash`, `email`, `full_name`, `role_id`, `phone`, `status`) VALUES
(1, 'admin', 'pbkdf2:sha256:100000$judicial_salt_2026$f379a1d7659f927cc15309b2848ad2e2ff15e3a026c6d27df38976adb4bab660', 'admin@ecourts.gov.in', 'Registrar General Admin', 1, '+91-11-23381001', 'ACTIVE'),
(2, 'judge.rajesh', 'pbkdf2:sha256:100000$judicial_salt_2026$b77b0420fd62d77563c4c3ec82e79de3d0896ce39954078f7e5aa241198f9fc7', 'rajesh.bindal@ecourts.gov.in', 'Hon. Justice Rajesh Bindal', 2, '+91-11-23381014', 'ACTIVE'),
(3, 'judge.ananya', 'pbkdf2:sha256:100000$judicial_salt_2026$b77b0420fd62d77563c4c3ec82e79de3d0896ce39954078f7e5aa241198f9fc7', 'ananya.deshmukh@ecourts.gov.in', 'Hon. Justice Ananya Deshmukh', 2, '+91-11-23381015', 'ACTIVE'),
(4, 'adv.rohan', 'pbkdf2:sha256:100000$judicial_salt_2026$f6f72df10762719d428dbff6c68dfae51295d9790bf9ffb17db71189033f826a', 'rohan.deshmukh@delhibar.in', 'Advocate Rohan Deshmukh', 3, '+91-98101-23456', 'ACTIVE'),
(5, 'adv.priya', 'pbkdf2:sha256:100000$judicial_salt_2026$f6f72df10762719d428dbff6c68dfae51295d9790bf9ffb17db71189033f826a', 'priya.nair@lexchambers.in', 'Advocate Priya Nair', 3, '+91-98202-34567', 'ACTIVE'),
(6, 'clerk.sunita', 'pbkdf2:sha256:100000$judicial_salt_2026$29d0e58adeae5513448e5db8d2c2575b3bbf12101a77b0b5a7ca897d38f680db', 'sunita.verma@ecourts.gov.in', 'Court Clerk Sunita Verma', 4, '+91-11-23381022', 'ACTIVE')
ON DUPLICATE KEY UPDATE `email` = VALUES(`email`), `status` = VALUES(`status`);

-- 3. Seed Courts
INSERT INTO `Court` (`court_id`, `court_code`, `court_name`, `jurisdiction`, `room_number`, `location`, `status`) VALUES
(1, 'DEL-HC-COMM-01', 'High Court of Delhi - Commercial Division', 'National Capital Territory of Delhi', 'Courtroom 101 - 1st Floor', 'High Court Complex, Sher Shah Road, New Delhi - 110003', 'ACTIVE'),
(2, 'DEL-SESS-CBI-04', 'Sessions Criminal & Special CBI Anti-Corruption Court', 'Delhi State & Central CBI Jurisdiction', 'Courtroom 204 - 2nd Floor', 'Rouse Avenue District Court Complex, New Delhi - 110002', 'ACTIVE'),
(3, 'DEL-FAM-02', 'Principal Family Court & Appellate Division', 'Territorial Civil & Family Division', 'Courtroom 302 - 3rd Floor', 'Patiala House Courts Complex, New Delhi - 110001', 'ACTIVE')
ON DUPLICATE KEY UPDATE `court_name` = VALUES(`court_name`), `status` = VALUES(`status`);

-- 4. Seed Judges
INSERT INTO `Judge` (`judge_id`, `user_id`, `court_id`, `appointment_date`, `specialization`, `bench_designation`, `status`) VALUES
(1, 2, 1, '2018-03-15', 'Corporate, Commercial & Constitutional Law', 'Senior Puisne Judge (Division Bench I)', 'ACTIVE'),
(2, 3, 2, '2020-07-01', 'Criminal Jurisprudence & White Collar Crimes', 'Presiding Sessions & Special Judge (Bench IV)', 'ACTIVE')
ON DUPLICATE KEY UPDATE `specialization` = VALUES(`specialization`), `bench_designation` = VALUES(`bench_designation`);

-- 5. Seed Lawyers
INSERT INTO `Lawyer` (`lawyer_id`, `user_id`, `bar_registration_number`, `specialization`, `chamber_address`, `phone`, `status`) VALUES
(1, 4, 'D/1482/2015', 'Civil Litigation & Constitutional Writs', 'Chamber 42, High Court Bar Association, New Delhi', '+91-98101-23456', 'PRACTICING'),
(2, 5, 'MAH/2914/2018', 'Criminal Defense & Corporate Compliance', 'Suite 402, Lex Juris Chambers, Nariman Point, Mumbai', '+91-98202-34567', 'PRACTICING')
ON DUPLICATE KEY UPDATE `chamber_address` = VALUES(`chamber_address`);

-- 6. Seed Parties
INSERT INTO `Party` (`party_id`, `full_name`, `party_type`, `identification_number`, `phone`, `email`, `address`, `is_confidential`) VALUES
(1, 'Directorate of Prosecution, Govt. of NCT of Delhi', 'GOVERNMENT_BODY', 'GOV-DEL-PROS-09', '+91-11-23384433', 'prosecution@delhi.gov.in', 'Delhi Secretariat, Players Building, IP Estate, New Delhi - 110002', 0),
(2, 'Sharma Infotech & Real Estate Pvt Ltd', 'ORGANIZATION', 'CIN-U72200DL2018PTC334102', '+91-11-45678901', 'legal@sharmainfotech.co.in', 'Statesman House, Barakhamba Road, Connaught Place, New Delhi', 0),
(3, 'Vikram Aditya Malhotra', 'INDIVIDUAL', 'PAN-ABCDE1234F', '+91-98112-99882', 'vikram.malhotra@gmail.com', 'B-44, Greater Kailash Part 1, New Delhi - 110048', 0),
(4, 'TechNova Cloud Solutions India Pvt Ltd', 'ORGANIZATION', 'CIN-U72900MH2019PTC881290', '+91-22-67895432', 'counsel@technovacloud.in', 'Floor 9, Maker Maxity, Bandra Kurla Complex (BKC), Mumbai - 400051', 0),
(5, 'Kamla Devi & Legal Heirs', 'INDIVIDUAL', 'AADHAAR-XXXX-XXXX-7654', '+91-98765-43210', 'kamla.devi.heirs@gmail.com', '14 Civil Lines, Rajpur Road, Delhi - 110054', 0),
(6, 'Rajesh Kumar Sharma', 'INDIVIDUAL', 'PAN-BKPS8842K', '+91-99580-12345', 'rajesh.sharma@outlook.com', 'Plot 10, Okhla Industrial Area Phase-II, New Delhi', 0)
ON DUPLICATE KEY UPDATE `full_name` = VALUES(`full_name`);

-- 7. Seed Cases (`Case` backtick-quoted; auto-incremented IDs)
INSERT INTO `Case` (`case_id`, `case_number`, `court_id`, `judge_id`, `case_type`, `title`, `description`, `filing_date`, `registration_date`, `current_status`, `priority`, `is_public`, `created_by`) VALUES
(1, 'CR-2026-00101', 2, 2, 'CRIMINAL', 'State (Govt. of NCT of Delhi) vs. Sharma Infotech & Real Estate Pvt Ltd & Anor', 'Prosecution initiated under Prevention of Money Laundering Act (PMLA) & Indian Penal Code concerning undisclosed foreign remittances totaling ₹42 Crores (INR 420 Million).', '2026-01-12', '2026-01-15', 'UNDER_HEARING', 'URGENT', 1, 6),
(2, 'CV-2026-00204', 1, 1, 'COMMERCIAL', 'Vikram Aditya Malhotra vs. TechNova Cloud Solutions India Pvt Ltd', 'Commercial dispute seeking damages of ₹8.5 Crores (INR 85 Million) and specific performance under Indian Contract Act for proprietary enterprise cloud IP agreement.', '2026-02-01', '2026-02-04', 'UNDER_HEARING', 'NORMAL', 1, 6),
(3, 'FA-2026-00089', 3, 1, 'FAMILY', 'In re: Kamla Devi Estate Succession & Partition of Ancestral Property', 'Succession petition under Indian Succession Act, 1925 for partition of ancestral residential assets valued at ₹12 Crores among seven legal heirs.', '2026-01-20', '2026-01-22', 'RESERVED_FOR_JUDGMENT', 'NORMAL', 1, 6),
(4, 'CR-2026-00142', 2, 2, 'CRIMINAL', 'State (Govt. of NCT of Delhi) vs. Rajesh Kumar Sharma (Cyber Intrusion & Banking Fraud)', 'Trial under Information Technology Act, 2000 (Section 66C/D) and Section 420 IPC concerning unauthorized payment gateway bypass.', '2026-02-18', '2026-02-20', 'UNDER_HEARING', 'EXPEDITED', 1, 6),
(5, 'CV-2026-00315', 1, 1, 'CIVIL', 'Delhi Residents Welfare Association vs. Green Horizon Builders', 'Public interest writ seeking permanent injunction restraining unauthorized construction on demarcated green-belt zone in Delhi Ridge Forest.', '2026-03-01', '2026-03-03', 'REGISTERED', 'NORMAL', 1, 6)
ON DUPLICATE KEY UPDATE `title` = VALUES(`title`), `current_status` = VALUES(`current_status`);

-- 8. Seed Case_Party
INSERT INTO `Case_Party` (`case_party_id`, `case_id`, `party_id`, `party_role`, `advocate_id`, `is_primary`) VALUES
(1, 1, 1, 'PETITIONER', 1, 1),
(2, 1, 2, 'RESPONDENT', 2, 1),
(3, 2, 3, 'PLAINTIFF', 1, 1),
(4, 2, 4, 'DEFENDANT', 2, 1),
(5, 3, 5, 'PETITIONER', 1, 1),
(6, 4, 1, 'PETITIONER', 1, 1),
(7, 4, 6, 'DEFENDANT', 2, 1)
ON DUPLICATE KEY UPDATE `party_role` = VALUES(`party_role`);

-- 9. Seed Case_Lawyer
INSERT INTO `Case_Lawyer` (`case_lawyer_id`, `case_id`, `lawyer_id`, `representation_type`, `appointed_date`, `status`) VALUES
(1, 1, 1, 'STATE_PROSECUTOR', '2026-01-16', 'ACTIVE'),
(2, 1, 2, 'LEAD_COUNSEL', '2026-01-17', 'ACTIVE'),
(3, 2, 1, 'LEAD_COUNSEL', '2026-02-05', 'ACTIVE'),
(4, 2, 2, 'LEAD_COUNSEL', '2026-02-06', 'ACTIVE'),
(5, 3, 1, 'LEAD_COUNSEL', '2026-01-23', 'ACTIVE'),
(6, 4, 1, 'STATE_PROSECUTOR', '2026-02-21', 'ACTIVE'),
(7, 4, 2, 'LEAD_COUNSEL', '2026-02-22', 'ACTIVE')
ON DUPLICATE KEY UPDATE `status` = VALUES(`status`);

-- 10. Seed Hearings
INSERT INTO `Hearing` (`hearing_id`, `case_id`, `court_id`, `judge_id`, `hearing_date`, `hearing_time`, `court_room`, `hearing_type`, `hearing_status`, `next_hearing_date`, `judge_directions`, `hearing_outcome`, `adjournment_reason`, `notes`, `is_public`) VALUES
(1, 1, 2, 2, '2026-03-10', '09:30:00', 'Courtroom 204 - 2nd Floor', 'EVIDENCE_RECORDING', 'CONCLUDED', '2026-04-15', 'Prosecution directed to submit verified forensic audit ledger of foreign remittances with Section 65B Certificate by 2026-04-05.', 'Senior Forensic Auditor testified; 3 financial exhibits formally marked into evidence.', NULL, 'Key witness Dr. Suresh Sharma, FCA (Senior Forensic Auditor) deposed and was cross-examined by defense counsel.', 1),
(2, 1, 2, 2, '2026-04-15', '10:00:00', 'Courtroom 204 - 2nd Floor', 'CROSS_EXAMINATION', 'SCHEDULED', '2026-05-10', 'Defense counsel to conclude cross-examination of banking compliance officers.', NULL, NULL, 'Both parties served with hearing reminders via judicial registry.', 1),
(3, 2, 1, 1, '2026-03-18', '11:15:00', 'Courtroom 101 - 1st Floor', 'ARGUMENTS', 'CONCLUDED', '2026-04-20', 'Parties ordered to maintain status quo over disputed GitHub source code repository.', 'Interim status quo granted in favor of Plaintiff.', NULL, 'Plaintiff counsel argued risk of irreparable software asset dilution.', 1),
(4, 2, 1, 1, '2026-04-20', '11:30:00', 'Courtroom 101 - 1st Floor', 'INITIAL_HEARING', 'SCHEDULED', NULL, 'Defendant to file counter-affidavit on technical inspection report.', NULL, NULL, 'Specialized technical commissioner appointed.', 1),
(5, 3, 3, 1, '2026-03-25', '12:00:00', 'Courtroom 302 - 3rd Floor', 'ORDER_PRONOUNCEMENT', 'SCHEDULED', NULL, 'Final judgment on preliminary partition decree reserved.', NULL, NULL, 'All legal heirs present and verified by court registrar.', 1)
ON DUPLICATE KEY UPDATE `hearing_status` = VALUES(`hearing_status`);

-- 11. Seed Court_Order
INSERT INTO `Court_Order` (`order_id`, `case_id`, `judge_id`, `hearing_id`, `order_number`, `order_type`, `order_date`, `order_title`, `summary`, `full_text`, `order_status`, `document_reference`, `is_public`) VALUES
(1, 1, 2, 1, 'ORD-2026-CR-00101-01', 'BAIL_ORDER', '2026-01-25', 'Order on Pre-Arrest Bail Petition', 'Pre-arrest bail granted to Managing Director subject to furnishing surety bond of ₹50,00,000 (INR 50 Lakhs) and depositing passport with court registry.', 'IN THE COURT OF SESSIONS & SPECIAL JUDGE (BENCH IV), ROUSE AVENUE DISTRICT COURTS, NEW DELHI.\nCase No: CR-2026-00101\nState (Govt. of NCT of Delhi) vs. Sharma Infotech & Real Estate Pvt Ltd\n\nORDER:\n1. The applicant/accused has moved application seeking pre-arrest interim bail.\n2. Having examined the preliminary investigation record and hearing learned counsel for the parties, the interim pre-arrest bail is confirmed subject to surety bonds of ₹50,00,000 with two local solvent sureties.', 'PRONOUNCED', 'DOC-EVD-2026-001.pdf', 1),
(2, 2, 1, 3, 'ORD-2026-CV-00204-01', 'INJUNCTION', '2026-03-18', 'Restraining Injunction on Intellectual Property Transfer', 'Defendant restrained from transferring, sublicensing, or deleting source repositories and database schemas until final determination.', 'IN THE HIGH COURT OF DELHI AT NEW DELHI (COMMERCIAL DIVISION).\nCase No: CV-2026-00204\nVikram Aditya Malhotra vs. TechNova Cloud Solutions India Pvt Ltd\n\nORDER:\nUpon hearing learned counsel Advocate Rohan Deshmukh for the Plaintiff and Advocate Priya Nair for the Defendant, this Court is satisfied that a prima facie case exists. The Defendant is restrained from assigning or transferring disputed proprietary codebase until the next date of hearing.', 'PRONOUNCED', 'DOC-EVD-2026-002.pdf', 1),
(3, 3, 1, NULL, 'ORD-2026-FA-00089-01', 'SUMMONS', '2026-01-28', 'Public Citation & Summons to Legal Heirs', 'Public notice ordered in leading national dailies inviting claims or objections against estate administration within 30 days.', 'Citation issued under seal of the Family & Succession Division. Notice published on national court bulletin.', 'SIGNED', 'DOC-EVD-2026-003.pdf', 1)
ON DUPLICATE KEY UPDATE `order_title` = VALUES(`order_title`);

-- 12. Seed Case_Status_History
INSERT INTO `Case_Status_History` (`history_id`, `case_id`, `previous_status`, `new_status`, `change_reason`, `changed_by_user_id`, `changed_at`) VALUES
(1, 1, 'REGISTERED', 'UNDER_HEARING', 'Formal charge framed and trial commenced before Bench IV', 2, '2026-01-26 10:00:00'),
(2, 2, 'REGISTERED', 'UNDER_HEARING', 'Summons served on Defendant company; initial injunction argued', 1, '2026-02-10 11:30:00'),
(3, 3, 'REGISTERED', 'UNDER_HEARING', 'Heirs identified; preliminary commissioner report submitted', 1, '2026-02-05 14:00:00'),
(4, 3, 'UNDER_HEARING', 'RESERVED_FOR_JUDGMENT', 'All surviving legal heirs recorded concurrence; judgment reserved', 2, '2026-03-25 12:45:00')
ON DUPLICATE KEY UPDATE `change_reason` = VALUES(`change_reason`);

-- 13. Seed Audit_Record
INSERT INTO `Audit_Record` (`audit_id`, `user_id`, `table_name`, `record_id`, `action_type`, `before_data`, `after_data`, `ip_address`, `created_at`) VALUES
(1, 6, 'Case', 1, 'INSERT', NULL, '{"case_number": "CR-2026-00101", "type": "CRIMINAL", "title": "State vs. Malik Enterprises"}', '127.0.0.1', '2026-01-15 09:30:00'),
(2, 6, 'Case', 2, 'INSERT', NULL, '{"case_number": "CV-2026-00204", "type": "COMMERCIAL", "title": "Tariq Mansoor vs. Apex Global"}', '127.0.0.1', '2026-02-04 10:15:00'),
(3, 2, 'Case_Status_History', 1, 'STATUS_CHANGE', '{"status": "REGISTERED"}', '{"status": "UNDER_HEARING", "case_id": 1}', '192.168.1.104', '2026-01-26 10:00:00'),
(4, 2, 'Court_Order', 1, 'INSERT', NULL, '{"order_number": "ORD-2026-CR-00101-01", "order_type": "BAIL_ORDER"}', '192.168.1.104', '2026-01-25 15:40:00'),
(5, 1, 'Court_Order', 2, 'INSERT', NULL, '{"order_number": "ORD-2026-CV-00204-01", "order_type": "INJUNCTION"}', '192.168.1.102', '2026-03-18 12:00:00')
ON DUPLICATE KEY UPDATE `action_type` = VALUES(`action_type`);
