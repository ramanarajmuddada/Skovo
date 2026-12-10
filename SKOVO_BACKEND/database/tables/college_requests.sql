-- SKOVO table: college_requests
-- A student asking for a college that is not listed yet.

CREATE TABLE IF NOT EXISTS `college_requests` (
  `id` CHAR(36) NOT NULL,
  `user_id` CHAR(36) NOT NULL,
  `name` VARCHAR(200) NOT NULL,
  `name_key` VARCHAR(200) NOT NULL,
  `ownership` VARCHAR(20) NOT NULL,
  `city` VARCHAR(100) NULL,
  `district` VARCHAR(120) NULL,
  `state` VARCHAR(100) NOT NULL,
  `website_url` VARCHAR(300) NULL,
  `notes` VARCHAR(500) NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'pending',
  `admin_note` VARCHAR(500) NULL,
  `college_id` CHAR(36) NULL,
  `reviewed_by` CHAR(36) NULL,
  `reviewed_at` DATETIME NULL,
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `ix_college_requests_user_id` (`user_id`),
  KEY `ix_college_requests_name_key` (`name_key`),
  KEY `ix_college_requests_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
