-- SKOVO table: districts
-- Every district of India, by state. Seeded by database/migrations/migrate_districts.py.

CREATE TABLE IF NOT EXISTS `districts` (
  `id` CHAR(36) NOT NULL,
  `state_id` CHAR(36) NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `sort_order` INT NULL DEFAULT 0,
  `is_active` TINYINT(1) NULL DEFAULT 1,
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_districts_state_name` (`state_id`, `name`),
  KEY `ix_districts_state_id` (`state_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
