-- ==============================================================================
-- DATABASE MANAGEMENT SYSTEMS (CD252IA)
-- PROJECT: Digital Judiciary Case Management and Court Record Database System
-- TARGET: MySQL Server (Managed via MySQL Workbench)
-- ==============================================================================
-- DESCRIPTION:
-- Complete DDL script preserving all 13 required relational tables, foreign key
-- constraints, indexes, and auto-increment sequences.
-- Note: The `Case` table is backtick-quoted as CASE is a reserved SQL keyword.
-- case_id starts at 1 and auto-increments automatically.
-- ==============================================================================

CREATE DATABASE IF NOT EXISTS `digital_judiciary_db`
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE `digital_judiciary_db`;

-- ------------------------------------------------------------------------------
-- 1. Role Table
-- ------------------------------------------------------------------------------
DROP TABLE IF EXISTS `Audit_Record`;
DROP TABLE IF EXISTS `Case_Status_History`;
DROP TABLE IF EXISTS `Court_Order`;
DROP TABLE IF EXISTS `Hearing`;
DROP TABLE IF EXISTS `Case_Lawyer`;
DROP TABLE IF EXISTS `Case_Party`;
DROP TABLE IF EXISTS `Case`;
DROP TABLE IF EXISTS `Party`;
DROP TABLE IF EXISTS `Lawyer`;
DROP TABLE IF EXISTS `Judge`;
DROP TABLE IF EXISTS `Court`;
DROP TABLE IF EXISTS `System_User`;
DROP TABLE IF EXISTS `Role`;

CREATE TABLE `Role` (
    `role_id` INT AUTO_INCREMENT PRIMARY KEY,
    `role_name` VARCHAR(50) NOT NULL UNIQUE,
    `description` VARCHAR(255) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------------------------
-- 2. System_User Table
-- ------------------------------------------------------------------------------
CREATE TABLE `System_User` (
    `user_id` INT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(50) NOT NULL UNIQUE,
    `password_hash` VARCHAR(255) NOT NULL,
    `email` VARCHAR(100) NOT NULL UNIQUE,
    `full_name` VARCHAR(100) NOT NULL,
    `role_id` INT NOT NULL,
    `phone` VARCHAR(20) NULL,
    `status` ENUM('ACTIVE', 'INACTIVE', 'SUSPENDED') NOT NULL DEFAULT 'ACTIVE',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `last_login` DATETIME NULL,
    CONSTRAINT `fk_user_role` FOREIGN KEY (`role_id`)
        REFERENCES `Role` (`role_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_user_role` ON `System_User` (`role_id`);
CREATE INDEX `idx_user_status` ON `System_User` (`status`);

-- ------------------------------------------------------------------------------
-- 3. Court Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Court` (
    `court_id` INT AUTO_INCREMENT PRIMARY KEY,
    `court_code` VARCHAR(20) NOT NULL UNIQUE,
    `court_name` VARCHAR(150) NOT NULL,
    `jurisdiction` VARCHAR(100) NOT NULL,
    `room_number` VARCHAR(30) NOT NULL,
    `location` VARCHAR(255) NOT NULL,
    `status` ENUM('ACTIVE', 'UNDER_MAINTENANCE', 'CLOSED') NOT NULL DEFAULT 'ACTIVE',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------------------------
-- 4. Judge Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Judge` (
    `judge_id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL UNIQUE,
    `court_id` INT NOT NULL,
    `appointment_date` DATE NOT NULL,
    `specialization` VARCHAR(100) NOT NULL,
    `bench_designation` VARCHAR(100) NOT NULL,
    `status` ENUM('ACTIVE', 'ON_LEAVE', 'RETIRED') NOT NULL DEFAULT 'ACTIVE',
    CONSTRAINT `fk_judge_user` FOREIGN KEY (`user_id`)
        REFERENCES `System_User` (`user_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_judge_court` FOREIGN KEY (`court_id`)
        REFERENCES `Court` (`court_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_judge_court` ON `Judge` (`court_id`);

-- ------------------------------------------------------------------------------
-- 5. Lawyer Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Lawyer` (
    `lawyer_id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL UNIQUE,
    `bar_registration_number` VARCHAR(50) NOT NULL UNIQUE,
    `specialization` VARCHAR(100) NOT NULL,
    `chamber_address` VARCHAR(255) NOT NULL,
    `phone` VARCHAR(20) NOT NULL,
    `status` ENUM('PRACTICING', 'SUSPENDED', 'INACTIVE') NOT NULL DEFAULT 'PRACTICING',
    CONSTRAINT `fk_lawyer_user` FOREIGN KEY (`user_id`)
        REFERENCES `System_User` (`user_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ------------------------------------------------------------------------------
-- 6. Party Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Party` (
    `party_id` INT AUTO_INCREMENT PRIMARY KEY,
    `full_name` VARCHAR(150) NOT NULL,
    `party_type` ENUM('INDIVIDUAL', 'ORGANIZATION', 'GOVERNMENT_BODY') NOT NULL,
    `identification_number` VARCHAR(50) NOT NULL UNIQUE,
    `phone` VARCHAR(20) NULL,
    `email` VARCHAR(100) NULL,
    `address` TEXT NOT NULL,
    `is_confidential` TINYINT(1) NOT NULL DEFAULT 0,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_party_type` ON `Party` (`party_type`);

-- ------------------------------------------------------------------------------
-- 7. `Case` Table (Reserved keyword backtick-quoted; auto-increments from 1)
-- ------------------------------------------------------------------------------
CREATE TABLE `Case` (
    `case_id` INT AUTO_INCREMENT PRIMARY KEY,
    `case_number` VARCHAR(50) NOT NULL UNIQUE,
    `court_id` INT NOT NULL,
    `judge_id` INT NULL,
    `case_type` ENUM('CRIMINAL', 'CIVIL', 'CONSTITUTIONAL', 'FAMILY', 'COMMERCIAL', 'APPELLATE') NOT NULL,
    `title` VARCHAR(255) NOT NULL,
    `description` TEXT NOT NULL,
    `filing_date` DATE NOT NULL,
    `registration_date` DATE NOT NULL,
    `current_status` ENUM('REGISTERED', 'UNDER_HEARING', 'RESERVED_FOR_JUDGMENT', 'DISPOSED', 'ADJOURNED', 'DISMISSED', 'APPEALED') NOT NULL DEFAULT 'REGISTERED',
    `priority` ENUM('NORMAL', 'URGENT', 'EXPEDITED') NOT NULL DEFAULT 'NORMAL',
    `is_public` TINYINT(1) NOT NULL DEFAULT 1,
    `created_by` INT NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_case_court` FOREIGN KEY (`court_id`)
        REFERENCES `Court` (`court_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_case_judge` FOREIGN KEY (`judge_id`)
        REFERENCES `Judge` (`judge_id`)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT `fk_case_creator` FOREIGN KEY (`created_by`)
        REFERENCES `System_User` (`user_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_case_court` ON `Case` (`court_id`);
CREATE INDEX `idx_case_judge` ON `Case` (`judge_id`);
CREATE INDEX `idx_case_status` ON `Case` (`current_status`);
CREATE INDEX `idx_case_type` ON `Case` (`case_type`);
CREATE INDEX `idx_case_public` ON `Case` (`is_public`);

-- ------------------------------------------------------------------------------
-- 8. Case_Party Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Case_Party` (
    `case_party_id` INT AUTO_INCREMENT PRIMARY KEY,
    `case_id` INT NOT NULL,
    `party_id` INT NOT NULL,
    `party_role` ENUM('PETITIONER', 'RESPONDENT', 'PLAINTIFF', 'DEFENDANT', 'APPELLANT', 'INTERVENER') NOT NULL,
    `advocate_id` INT NULL,
    `is_primary` TINYINT(1) NOT NULL DEFAULT 0,
    CONSTRAINT `fk_cp_case` FOREIGN KEY (`case_id`)
        REFERENCES `Case` (`case_id`)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT `fk_cp_party` FOREIGN KEY (`party_id`)
        REFERENCES `Party` (`party_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_cp_lawyer` FOREIGN KEY (`advocate_id`)
        REFERENCES `Lawyer` (`lawyer_id`)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT `uq_case_party_role` UNIQUE (`case_id`, `party_id`, `party_role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_cp_case` ON `Case_Party` (`case_id`);
CREATE INDEX `idx_cp_party` ON `Case_Party` (`party_id`);
CREATE INDEX `idx_cp_lawyer` ON `Case_Party` (`advocate_id`);

-- ------------------------------------------------------------------------------
-- 9. Case_Lawyer Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Case_Lawyer` (
    `case_lawyer_id` INT AUTO_INCREMENT PRIMARY KEY,
    `case_id` INT NOT NULL,
    `lawyer_id` INT NOT NULL,
    `representation_type` ENUM('LEAD_COUNSEL', 'CO_COUNSEL', 'AMICUS_CURIAE', 'STATE_PROSECUTOR') NOT NULL,
    `appointed_date` DATE NOT NULL,
    `status` ENUM('ACTIVE', 'WITHDRAWN', 'DISCHARGED') NOT NULL DEFAULT 'ACTIVE',
    CONSTRAINT `fk_cl_case` FOREIGN KEY (`case_id`)
        REFERENCES `Case` (`case_id`)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT `fk_cl_lawyer` FOREIGN KEY (`lawyer_id`)
        REFERENCES `Lawyer` (`lawyer_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `uq_case_lawyer` UNIQUE (`case_id`, `lawyer_id`, `representation_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_cl_case` ON `Case_Lawyer` (`case_id`);
CREATE INDEX `idx_cl_lawyer` ON `Case_Lawyer` (`lawyer_id`);

-- ------------------------------------------------------------------------------
-- 10. Hearing Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Hearing` (
    `hearing_id` INT AUTO_INCREMENT PRIMARY KEY,
    `case_id` INT NOT NULL,
    `court_id` INT NOT NULL,
    `judge_id` INT NOT NULL,
    `hearing_date` DATE NOT NULL,
    `hearing_time` TIME NOT NULL,
    `court_room` VARCHAR(50) NOT NULL,
    `hearing_type` ENUM('INITIAL_HEARING', 'EVIDENCE_RECORDING', 'ARGUMENTS', 'CROSS_EXAMINATION', 'ORDER_PRONOUNCEMENT', 'BAIL_HEARING') NOT NULL,
    `hearing_status` ENUM('SCHEDULED', 'IN_PROGRESS', 'CONCLUDED', 'ADJOURNED', 'CANCELLED') NOT NULL DEFAULT 'SCHEDULED',
    `next_hearing_date` DATE NULL,
    `judge_directions` TEXT NULL,
    `hearing_outcome` TEXT NULL,
    `adjournment_reason` VARCHAR(255) NULL,
    `notes` TEXT NULL,
    `is_public` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_hearing_case` FOREIGN KEY (`case_id`)
        REFERENCES `Case` (`case_id`)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT `fk_hearing_court` FOREIGN KEY (`court_id`)
        REFERENCES `Court` (`court_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_hearing_judge` FOREIGN KEY (`judge_id`)
        REFERENCES `Judge` (`judge_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_hearing_case` ON `Hearing` (`case_id`);
CREATE INDEX `idx_hearing_judge` ON `Hearing` (`judge_id`);
CREATE INDEX `idx_hearing_date` ON `Hearing` (`hearing_date`);
CREATE INDEX `idx_hearing_status` ON `Hearing` (`hearing_status`);

-- ------------------------------------------------------------------------------
-- 11. Court_Order Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Court_Order` (
    `order_id` INT AUTO_INCREMENT PRIMARY KEY,
    `case_id` INT NOT NULL,
    `judge_id` INT NOT NULL,
    `hearing_id` INT NULL,
    `order_number` VARCHAR(50) NOT NULL UNIQUE,
    `order_type` ENUM('INTERIM_ORDER', 'FINAL_JUDGMENT', 'BAIL_ORDER', 'INJUNCTION', 'DISMISSAL_ORDER', 'SUMMONS', 'WARRANT') NOT NULL,
    `order_date` DATE NOT NULL,
    `order_title` VARCHAR(255) NOT NULL,
    `summary` TEXT NOT NULL,
    `full_text` LONGTEXT NOT NULL,
    `order_status` ENUM('DRAFT', 'SIGNED', 'PRONOUNCED', 'STAYED') NOT NULL DEFAULT 'SIGNED',
    `document_reference` VARCHAR(255) NULL,
    `is_public` TINYINT(1) NOT NULL DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_order_case` FOREIGN KEY (`case_id`)
        REFERENCES `Case` (`case_id`)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT `fk_order_judge` FOREIGN KEY (`judge_id`)
        REFERENCES `Judge` (`judge_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_order_hearing` FOREIGN KEY (`hearing_id`)
        REFERENCES `Hearing` (`hearing_id`)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_order_case` ON `Court_Order` (`case_id`);
CREATE INDEX `idx_order_judge` ON `Court_Order` (`judge_id`);
CREATE INDEX `idx_order_date` ON `Court_Order` (`order_date`);

-- ------------------------------------------------------------------------------
-- 12. Case_Status_History Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Case_Status_History` (
    `history_id` INT AUTO_INCREMENT PRIMARY KEY,
    `case_id` INT NOT NULL,
    `previous_status` VARCHAR(50) NOT NULL,
    `new_status` VARCHAR(50) NOT NULL,
    `change_reason` VARCHAR(255) NOT NULL,
    `changed_by_user_id` INT NOT NULL,
    `changed_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_csh_case` FOREIGN KEY (`case_id`)
        REFERENCES `Case` (`case_id`)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT `fk_csh_user` FOREIGN KEY (`changed_by_user_id`)
        REFERENCES `System_User` (`user_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_csh_case` ON `Case_Status_History` (`case_id`);
CREATE INDEX `idx_csh_date` ON `Case_Status_History` (`changed_at`);

-- ------------------------------------------------------------------------------
-- 13. Audit_Record Table
-- ------------------------------------------------------------------------------
CREATE TABLE `Audit_Record` (
    `audit_id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `table_name` VARCHAR(50) NOT NULL,
    `record_id` INT NOT NULL,
    `action_type` ENUM('INSERT', 'UPDATE', 'DELETE', 'STATUS_CHANGE', 'ACCESS') NOT NULL,
    `before_data` JSON NULL,
    `after_data` JSON NULL,
    `ip_address` VARCHAR(45) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_audit_user` FOREIGN KEY (`user_id`)
        REFERENCES `System_User` (`user_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_audit_user` ON `Audit_Record` (`user_id`);
CREATE INDEX `idx_audit_table` ON `Audit_Record` (`table_name`, `record_id`);
CREATE INDEX `idx_audit_created` ON `Audit_Record` (`created_at`);
