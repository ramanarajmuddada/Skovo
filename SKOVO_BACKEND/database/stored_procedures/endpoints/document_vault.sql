-- SKOVO — Tailored endpoint SPs: document_vault (per-user, soft-delete)
DELIMITER $$

DROP PROCEDURE IF EXISTS `sp_docvault_by_user`$$
CREATE PROCEDURE `sp_docvault_by_user`(IN p_user_id CHAR(36), IN p_category VARCHAR(50))
BEGIN
    SELECT * FROM `document_vault`
     WHERE `user_id` = p_user_id AND `is_active` = 1
       AND (p_category IS NULL OR p_category = '' OR `category` = p_category)
     ORDER BY `created_at` DESC;
END$$

DROP PROCEDURE IF EXISTS `sp_docvault_create`$$
CREATE PROCEDURE `sp_docvault_create`(
    IN p_id CHAR(36), IN p_user_id CHAR(36), IN p_name VARCHAR(500),
    IN p_file_url TEXT, IN p_file_type VARCHAR(50), IN p_file_size INT,
    IN p_category VARCHAR(50), IN p_tags JSON)
BEGIN
    IF p_id IS NULL OR p_id = '' THEN SET p_id = UUID(); END IF;
    INSERT INTO `document_vault`
        (`id`,`user_id`,`name`,`file_url`,`file_type`,`file_size`,`category`,`tags`)
    VALUES (p_id, p_user_id, p_name, p_file_url, p_file_type, p_file_size,
            COALESCE(p_category,'general'), p_tags);
    SELECT * FROM `document_vault` WHERE `id` = p_id;
END$$

DROP PROCEDURE IF EXISTS `sp_docvault_update_owner`$$
CREATE PROCEDURE `sp_docvault_update_owner`(
    IN p_id CHAR(36), IN p_user_id CHAR(36),
    IN p_name VARCHAR(500), IN p_category VARCHAR(50), IN p_tags JSON)
BEGIN
    UPDATE `document_vault` SET
        `name`     = COALESCE(p_name, `name`),
        `category` = COALESCE(p_category, `category`),
        `tags`     = COALESCE(p_tags, `tags`)
     WHERE `id` = p_id AND `user_id` = p_user_id AND `is_active` = 1;
    SELECT COUNT(*) AS updated FROM `document_vault`
     WHERE `id` = p_id AND `user_id` = p_user_id AND `is_active` = 1;
END$$

-- Replacing the file behind a document. Deliberately a separate procedure
-- rather than two more arguments on sp_docvault_update_owner: procedures are
-- reloaded straight into the shared RDS, so widening that signature would break
-- every checkout still making the five-argument call. Additive is safe.
DROP PROCEDURE IF EXISTS `sp_docvault_update_file`$$
CREATE PROCEDURE `sp_docvault_update_file`(
    IN p_id CHAR(36), IN p_user_id CHAR(36),
    IN p_file_url TEXT, IN p_file_type VARCHAR(50))
BEGIN
    UPDATE `document_vault` SET
        `file_url`  = COALESCE(NULLIF(p_file_url, ''), `file_url`),
        `file_type` = COALESCE(NULLIF(p_file_type, ''), `file_type`)
     WHERE `id` = p_id AND `user_id` = p_user_id AND `is_active` = 1;
    SELECT COUNT(*) AS updated FROM `document_vault`
     WHERE `id` = p_id AND `user_id` = p_user_id AND `is_active` = 1;
END$$

DROP PROCEDURE IF EXISTS `sp_docvault_delete_owner`$$
CREATE PROCEDURE `sp_docvault_delete_owner`(IN p_id CHAR(36), IN p_user_id CHAR(36))
BEGIN
    UPDATE `document_vault` SET `is_active` = 0
     WHERE `id` = p_id AND `user_id` = p_user_id AND `is_active` = 1;
    SELECT ROW_COUNT() AS deleted;
END$$

-- Makes a student's vault points match the documents still in the vault.
DROP PROCEDURE IF EXISTS `sp_score_vault_sync`$$
CREATE PROCEDURE `sp_score_vault_sync`(IN p_user CHAR(36))
BEGIN
    DECLARE v_changed INT DEFAULT 0;
    DECLARE v_points DECIMAL(5,2) DEFAULT 0;
    DECLARE v_free INT DEFAULT 0;

    -- 1. A deleted document takes its upload points with it.
    DELETE e FROM `score_events` e
      JOIN `document_vault` d ON d.`id` = e.`ref_id` AND d.`user_id` = e.`user_id`
     WHERE e.`user_id` = p_user AND e.`event_type` = 'document_uploaded' AND d.`is_active` = 0;
    SET v_changed = ROW_COUNT();

    -- 2. The all-folders-filled points need all four folders to stay filled.
    IF (SELECT COUNT(DISTINCT LOWER(`category`)) FROM `document_vault`
         WHERE `user_id` = p_user AND `is_active` = 1
           AND LOWER(`category`) IN ('id_proof', 'marksheet', 'certificate', 'resume')) < 4 THEN
        DELETE FROM `score_events`
         WHERE `user_id` = p_user AND `event_type` = 'profile_completed' AND `ref_id` = 'vault-complete';
        SET v_changed = v_changed + ROW_COUNT();
    END IF;

    -- 3. A place freed under the limit goes to a document uploaded over it.
    SELECT IFNULL(MAX(`points`), 0),
           GREATEST(0, IFNULL(MAX(`cap_value`), 0) - (SELECT COUNT(*) FROM `score_events`
                WHERE `user_id` = p_user AND `event_type` = 'document_uploaded'
                  AND (`meta` IS NULL OR `meta` <> 'capped')))
      INTO v_points, v_free
      FROM `score_event_rules`
     WHERE `event_type` = 'document_uploaded' AND `is_active` = 1 AND `cap_type` = 'lifetime';

    IF v_free > 0 THEN
        UPDATE `score_events` SET `points` = v_points, `meta` = NULL
         WHERE `user_id` = p_user AND `event_type` = 'document_uploaded' AND `meta` = 'capped'
           AND `ref_id` IN (SELECT `id` FROM `document_vault` WHERE `user_id` = p_user AND `is_active` = 1)
         ORDER BY `seq` LIMIT v_free;
        SET v_changed = v_changed + ROW_COUNT();
    END IF;

    SELECT v_changed AS changed;
END$$

DELIMITER ;
