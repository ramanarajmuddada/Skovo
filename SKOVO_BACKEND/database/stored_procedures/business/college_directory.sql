-- SKOVO stored procedures: college directory
--
-- Government / Private, district, the student's preferred college and requests
-- for colleges that are not listed.
--
-- sp_colleges_create / _update take every column positionally and are called by
-- the running backend, so `ownership` and `district` have their own setter
-- instead of two new parameters.

DELIMITER $$

DROP PROCEDURE IF EXISTS `sp_college_set_directory`$$
CREATE PROCEDURE `sp_college_set_directory`(
    IN p_id CHAR(36), IN p_ownership VARCHAR(20), IN p_district VARCHAR(120))
BEGIN
    UPDATE `colleges`
       SET `ownership` = NULLIF(p_ownership, ''),
           `district`  = NULLIF(p_district, '')
     WHERE `id` = p_id;
END$$

-- What duplicate checks compare against: short columns only.
DROP PROCEDURE IF EXISTS `sp_college_keys`$$
CREATE PROCEDURE `sp_college_keys`()
BEGIN
    SELECT `id`, `name`, `location_city`, `location_state`, `district`, `website_url`, `is_active`
      FROM `colleges`
     WHERE `deleted_at` IS NULL;
END$$

-- Districts that actually have colleges, for the student's filter.
DROP PROCEDURE IF EXISTS `sp_college_districts`$$
CREATE PROCEDURE `sp_college_districts`()
BEGIN
    SELECT `location_state` AS `state`, `district`, COUNT(*) AS `total`
      FROM `colleges`
     WHERE `deleted_at` IS NULL AND `is_active` = 1
       AND `district` IS NOT NULL AND `district` <> ''
     GROUP BY `location_state`, `district`
     ORDER BY `location_state`, `district`;
END$$

DROP PROCEDURE IF EXISTS `sp_college_request_create`$$
CREATE PROCEDURE `sp_college_request_create`(
    IN p_id CHAR(36), IN p_user_id CHAR(36), IN p_name VARCHAR(200),
    IN p_name_key VARCHAR(200), IN p_ownership VARCHAR(20), IN p_city VARCHAR(100),
    IN p_district VARCHAR(120), IN p_state VARCHAR(100), IN p_website VARCHAR(300),
    IN p_notes VARCHAR(500))
BEGIN
    INSERT INTO `college_requests`
        (`id`, `user_id`, `name`, `name_key`, `ownership`, `city`, `district`,
         `state`, `website_url`, `notes`, `status`, `created_at`, `updated_at`)
    VALUES (p_id, p_user_id, p_name, p_name_key, p_ownership, p_city, p_district,
            p_state, p_website, p_notes, 'pending', UTC_TIMESTAMP(), UTC_TIMESTAMP());
    SELECT * FROM `college_requests` WHERE `id` = p_id;
END$$

DROP PROCEDURE IF EXISTS `sp_college_requests_for_user`$$
CREATE PROCEDURE `sp_college_requests_for_user`(IN p_user_id CHAR(36))
BEGIN
    SELECT r.*, c.`name` AS `college_name`
      FROM `college_requests` r
      LEFT JOIN `colleges` c ON c.`id` = r.`college_id` AND c.`deleted_at` IS NULL
     WHERE r.`user_id` = p_user_id
     ORDER BY r.`created_at` DESC
     LIMIT 50;
END$$

-- Every request in one state (pending / approved / rejected), with who asked.
DROP PROCEDURE IF EXISTS `sp_college_requests_by_status`$$
CREATE PROCEDURE `sp_college_requests_by_status`(IN p_status VARCHAR(20))
BEGIN
    SELECT r.*, u.`full_name` AS `student_name`, u.`email` AS `student_email`,
           c.`name` AS `college_name`
      FROM `college_requests` r
      LEFT JOIN `users` u ON u.`id` = r.`user_id`
      LEFT JOIN `colleges` c ON c.`id` = r.`college_id`
     WHERE r.`status` = p_status
     ORDER BY r.`created_at` DESC
     LIMIT 1000;
END$$

DROP PROCEDURE IF EXISTS `sp_college_request_get`$$
CREATE PROCEDURE `sp_college_request_get`(IN p_id CHAR(36))
BEGIN
    SELECT * FROM `college_requests` WHERE `id` = p_id;
END$$

-- Only a pending request can be decided, so a second admin (or a double click)
-- changes nothing and is told so.
DROP PROCEDURE IF EXISTS `sp_college_request_resolve`$$
CREATE PROCEDURE `sp_college_request_resolve`(
    IN p_id CHAR(36), IN p_status VARCHAR(20), IN p_college_id CHAR(36),
    IN p_note VARCHAR(500), IN p_admin CHAR(36))
BEGIN
    UPDATE `college_requests`
       SET `status` = p_status, `college_id` = p_college_id, `admin_note` = p_note,
           `reviewed_by` = p_admin, `reviewed_at` = UTC_TIMESTAMP()
     WHERE `id` = p_id AND `status` = 'pending';
    SELECT ROW_COUNT() AS `changed`;
END$$

DROP PROCEDURE IF EXISTS `sp_preferred_college_get`$$
CREATE PROCEDURE `sp_preferred_college_get`(IN p_user_id CHAR(36))
BEGIN
    SELECT c.`id`, c.`name`, c.`type`, c.`ownership`, c.`location_city`,
           c.`location_state`, c.`district`
      FROM `user_profiles` p
      JOIN `colleges` c ON c.`id` = p.`preferred_college_id`
     WHERE p.`user_id` = p_user_id AND c.`deleted_at` IS NULL AND c.`is_active` = 1
     LIMIT 1;
END$$

-- p_only_if_empty: approval of a request must not replace a choice the student
-- has made since.
DROP PROCEDURE IF EXISTS `sp_preferred_college_set`$$
CREATE PROCEDURE `sp_preferred_college_set`(
    IN p_user_id CHAR(36), IN p_college_id CHAR(36), IN p_only_if_empty TINYINT)
BEGIN
    INSERT INTO `user_profiles` (`id`, `user_id`, `preferred_college_id`, `created_at`, `updated_at`)
    VALUES (UUID(), p_user_id, p_college_id, UTC_TIMESTAMP(), UTC_TIMESTAMP())
    ON DUPLICATE KEY UPDATE
        `preferred_college_id` = IF(p_only_if_empty = 1 AND `preferred_college_id` IS NOT NULL,
                                    `preferred_college_id`, p_college_id),
        `updated_at` = UTC_TIMESTAMP();
END$$

DELIMITER ;
