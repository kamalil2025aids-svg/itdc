-- ITDC Professional Quotation Generator - MySQL Database Schema
-- Database: itdc_quotations

CREATE DATABASE IF NOT EXISTS `itdc_quotations` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `itdc_quotations`;

-- 1. Company Settings Table
CREATE TABLE IF NOT EXISTS `company_settings` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `company_name` VARCHAR(100) NOT NULL DEFAULT 'ITDC',
    `full_name` VARCHAR(200) NOT NULL DEFAULT 'Information Technology Distribution Company',
    `address_line1` VARCHAR(200) NOT NULL DEFAULT 'No. 11, 2nd Street, Tatabad',
    `address_line2` VARCHAR(200) NOT NULL DEFAULT 'Sivananda Colony',
    `city` VARCHAR(100) NOT NULL DEFAULT 'Coimbatore',
    `pincode` VARCHAR(20) NOT NULL DEFAULT '641012',
    `state` VARCHAR(100) NOT NULL DEFAULT 'Tamil Nadu',
    `country` VARCHAR(100) NOT NULL DEFAULT 'India',
    `state_code` VARCHAR(10) NOT NULL DEFAULT '33',
    `gstin` VARCHAR(50) NOT NULL DEFAULT '33ECEPR2227C1Z0',
    `phone1` VARCHAR(30) NOT NULL DEFAULT '9384248383',
    `phone2` VARCHAR(30) NOT NULL DEFAULT '9585123475',
    `email` VARCHAR(100) NOT NULL DEFAULT 'itdccoimbatore@gmail.com',
    `website` VARCHAR(100) DEFAULT 'www.itdccoimbatore.com',
    `logo_path` VARCHAR(255) DEFAULT 'static/img/itdc_logo_round.png',
    `executive_name` VARCHAR(100) DEFAULT 'Sales Executive',
    `executive_phone` VARCHAR(30) DEFAULT '9384248383',
    `executive_email` VARCHAR(100) DEFAULT 'itdccoimbatore@gmail.com',
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Customers Table
CREATE TABLE IF NOT EXISTS `customers` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(150) NOT NULL,
    `company_name` VARCHAR(150),
    `billing_address` TEXT NOT NULL,
    `state` VARCHAR(100) NOT NULL DEFAULT 'Tamil Nadu',
    `state_code` VARCHAR(10) NOT NULL DEFAULT '33',
    `gstin` VARCHAR(50),
    `phone` VARCHAR(50),
    `email` VARCHAR(100),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Bank Details Table
CREATE TABLE IF NOT EXISTS `bank_details` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `company_name` VARCHAR(150) NOT NULL DEFAULT 'ITDC',
    `bank_name` VARCHAR(150),
    `account_number` VARCHAR(50),
    `ifsc_code` VARCHAR(30),
    `branch_name` VARCHAR(150),
    `account_type` VARCHAR(50) DEFAULT 'Current Account',
    `is_active` BOOLEAN DEFAULT FALSE,
    `display_placeholder` BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Quotations Table
CREATE TABLE IF NOT EXISTS `quotations` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `quotation_no` VARCHAR(50) NOT NULL UNIQUE,
    `quotation_date` VARCHAR(20) NOT NULL,
    `validity_date` VARCHAR(20),
    `validity_days` INT DEFAULT 2,
    `payment_terms` VARCHAR(150) DEFAULT '100% Advance',
    `delivery_period` VARCHAR(150) DEFAULT '1 Week from Purchase Order date',
    `warranty` VARCHAR(150) DEFAULT 'OEM Warranty',
    `customer_id` INT,
    `customer_name` VARCHAR(150) NOT NULL,
    `billing_address` TEXT NOT NULL,
    `customer_state` VARCHAR(100) DEFAULT 'Tamil Nadu',
    `customer_state_code` VARCHAR(10) DEFAULT '33',
    `customer_gstin` VARCHAR(50),
    `customer_phone` VARCHAR(50),
    `customer_email` VARCHAR(100),
    `is_interstate` BOOLEAN DEFAULT FALSE,
    `subtotal` DOUBLE DEFAULT 0.0,
    `cgst_rate` DOUBLE DEFAULT 9.0,
    `cgst_amount` DOUBLE DEFAULT 0.0,
    `sgst_rate` DOUBLE DEFAULT 9.0,
    `sgst_amount` DOUBLE DEFAULT 0.0,
    `igst_rate` DOUBLE DEFAULT 18.0,
    `igst_amount` DOUBLE DEFAULT 0.0,
    `total_gst` DOUBLE DEFAULT 0.0,
    `grand_total` DOUBLE DEFAULT 0.0,
    `amount_in_words` VARCHAR(500),
    `executive_name` VARCHAR(100) DEFAULT 'Sales Executive',
    `executive_phone` VARCHAR(50) DEFAULT '9384248383',
    `executive_email` VARCHAR(100) DEFAULT 'itdccoimbatore@gmail.com',
    `bank_id` INT,
    `status` VARCHAR(20) DEFAULT 'Draft',
    `notes` TEXT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`customer_id`) REFERENCES `customers`(`id`) ON DELETE SET NULL,
    FOREIGN KEY (`bank_id`) REFERENCES `bank_details`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. Quotation Items Table
CREATE TABLE IF NOT EXISTS `quotation_items` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `quotation_id` INT NOT NULL,
    `serial_no` INT NOT NULL DEFAULT 1,
    `description` TEXT NOT NULL,
    `quantity` DOUBLE NOT NULL DEFAULT 1.0,
    `unit_price` DOUBLE NOT NULL DEFAULT 0.0,
    `uom` VARCHAR(20) NOT NULL DEFAULT 'Nos',
    `gst_rate` DOUBLE NOT NULL DEFAULT 18.0,
    `total_value` DOUBLE NOT NULL DEFAULT 0.0,
    FOREIGN KEY (`quotation_id`) REFERENCES `quotations`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. Terms and Conditions Table
CREATE TABLE IF NOT EXISTS `terms_conditions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `quotation_id` INT,
    `term_text` VARCHAR(500) NOT NULL,
    `sort_order` INT DEFAULT 0,
    `is_default` BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (`quotation_id`) REFERENCES `quotations`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insert Permanent ITDC Company Settings
INSERT INTO `company_settings` (
    `company_name`, `full_name`, `address_line1`, `address_line2`, `city`, `pincode`,
    `state`, `country`, `state_code`, `gstin`, `phone1`, `phone2`, `email`, `website`,
    `executive_name`, `executive_phone`, `executive_email`
) VALUES (
    'ITDC',
    'Information Technology Distribution Company',
    'No. 11, 2nd Street, Tatabad',
    'Sivananda Colony',
    'Coimbatore',
    '641012',
    'Tamil Nadu',
    'India',
    '33',
    '33ECEPR2227C1Z0',
    '9384248383',
    '9585123475',
    'itdccoimbatore@gmail.com',
    'www.itdccoimbatore.com',
    'Sales Executive',
    '9384248383',
    'itdccoimbatore@gmail.com'
) ON DUPLICATE KEY UPDATE `company_name`='ITDC';

-- Insert Default Terms and Conditions
INSERT INTO `terms_conditions` (`quotation_id`, `term_text`, `sort_order`, `is_default`) VALUES
(NULL, 'Prices quoted are inclusive of Sales and Service Tax / Taxes extra as applicable.', 1, TRUE),
(NULL, 'Project Period: 1 Week from Purchase Order date.', 2, TRUE),
(NULL, 'Quote valid for 2 days from quotation date.', 3, TRUE),
(NULL, 'Payment Terms: 100% Advance.', 4, TRUE),
(NULL, 'Warranty: OEM Warranty.', 5, TRUE);

