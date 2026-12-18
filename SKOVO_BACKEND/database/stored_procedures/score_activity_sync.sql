-- Takes back readiness points for activities the student has since undone.
--
-- A row goes only when the database shows the undo: a membership that is no
-- longer active, a soft-deleted post, a withdrawn application. A record that is
-- simply gone (old chat is purged on a schedule) keeps its points.
-- Documents are handled by sp_score_vault_sync.
DELIMITER $$

DROP PROCEDURE IF EXISTS `sp_score_activity_sync`$$
CREATE PROCEDURE `sp_score_activity_sync`(IN p_user CHAR(36))
BEGIN
    DECLARE v_changed INT DEFAULT 0;
    DECLARE v_attendance INT DEFAULT 0;

    -- Community joined: left, removed, or the community was closed.
    DELETE e FROM `score_events` e
     WHERE e.`user_id` = p_user AND e.`event_type` = 'community_join'
       AND EXISTS (SELECT 1 FROM `group_memberships` m
                    WHERE m.`group_id` = e.`ref_id` AND m.`user_id` = e.`user_id`)
       AND NOT EXISTS (SELECT 1 FROM `group_memberships` m
                        WHERE m.`group_id` = e.`ref_id` AND m.`user_id` = e.`user_id`
                          AND m.`status` = 'active');
    SET v_changed = v_changed + ROW_COUNT();

    -- Community created, then deleted.
    DELETE e FROM `score_events` e
      JOIN `groups` g ON g.`id` = e.`ref_id`
     WHERE e.`user_id` = p_user AND e.`event_type` = 'community_created'
       AND g.`deleted_at` IS NOT NULL;
    SET v_changed = v_changed + ROW_COUNT();

    -- Post deleted, or its community closed.
    DELETE e FROM `score_events` e
      JOIN `group_posts` p ON p.`id` = e.`ref_id`
      LEFT JOIN `groups` g ON g.`id` = p.`group_id`
     WHERE e.`user_id` = p_user AND e.`event_type` = 'community_post'
       AND (p.`deleted_at` IS NOT NULL OR g.`deleted_at` IS NOT NULL);
    SET v_changed = v_changed + ROW_COUNT();

    -- Reaction milestone (ref "<post>:<count>"): reactions withdrawn or post deleted.
    DELETE e FROM `score_events` e
      JOIN `group_posts` p ON p.`id` = SUBSTRING_INDEX(e.`ref_id`, ':', 1)
     WHERE e.`user_id` = p_user AND e.`event_type` = 'community_reactions'
       AND (p.`deleted_at` IS NOT NULL
            OR IFNULL(p.`likes_count`, 0) < CAST(SUBSTRING_INDEX(e.`ref_id`, ':', -1) AS UNSIGNED));
    SET v_changed = v_changed + ROW_COUNT();

    -- Application withdrawn. A shortlist also goes if the application is put
    -- back to 'applied'; a later rejection does not undo it.
    DELETE e FROM `score_events` e
      JOIN `opportunity_applications` a ON a.`id` = e.`ref_id`
     WHERE e.`user_id` = p_user
       AND ((e.`event_type` = 'application_submitted' AND a.`status` = 'withdrawn')
         OR (e.`event_type` = 'opportunity_shortlisted' AND a.`status` IN ('withdrawn', 'applied')));
    SET v_changed = v_changed + ROW_COUNT();

    -- Attendance unmarked, or the booking cancelled/refunded.
    DELETE e FROM `score_events` e
      JOIN `cohort_enrollments` c ON c.`cohort_id` = e.`ref_id` AND c.`user_id` = e.`user_id`
     WHERE e.`user_id` = p_user AND e.`event_type` = 'cohort_attended'
       AND (IFNULL(c.`attended`, 0) = 0 OR c.`payment_status` IN ('refunded', 'cancelled'));
    SET v_attendance = ROW_COUNT();
    SET v_changed = v_changed + v_attendance;

    -- The second-cohort-in-a-week bonus needs two attendances in that week.
    IF v_attendance > 0 THEN
        DELETE FROM `score_events`
         WHERE `user_id` = p_user AND `event_type` = 'cohort_repeat_week'
           AND CAST(SUBSTRING_INDEX(`ref_id`, '-', -1) AS UNSIGNED) NOT IN (
                SELECT wk FROM (SELECT YEARWEEK(`occurred_at`, 1) AS wk FROM `score_events`
                                 WHERE `user_id` = p_user AND `event_type` = 'cohort_attended'
                                 GROUP BY YEARWEEK(`occurred_at`, 1)
                                HAVING COUNT(*) >= 2) w);
        SET v_changed = v_changed + ROW_COUNT();
    END IF;

    -- Cohort completed: no approved task left in that cohort.
    DELETE e FROM `score_events` e
     WHERE e.`user_id` = p_user AND e.`event_type` = 'cohort_completed'
       AND EXISTS (SELECT 1 FROM `task_submissions` s
                     LEFT JOIN `cohort_tasks` t ON t.`id` = s.`task_id`
                    WHERE s.`user_id` = e.`user_id`
                      AND (s.`id` = e.`ref_id` OR t.`cohort_id` = e.`ref_id`))
       AND NOT EXISTS (SELECT 1 FROM `task_submissions` s
                         LEFT JOIN `cohort_tasks` t ON t.`id` = s.`task_id`
                        WHERE s.`user_id` = e.`user_id` AND s.`status` = 'approved'
                          AND (s.`id` = e.`ref_id` OR t.`cohort_id` = e.`ref_id`));
    SET v_changed = v_changed + ROW_COUNT();

    -- Per-task approval points: the approval was reversed.
    DELETE e FROM `score_events` e
      JOIN `task_submissions` s ON s.`id` = e.`ref_id`
     WHERE e.`user_id` = p_user AND e.`event_type` LIKE 'task\_approved\_%'
       AND s.`status` <> 'approved';
    SET v_changed = v_changed + ROW_COUNT();

    -- Onboarding details cleared.
    DELETE e FROM `score_events` e
      JOIN `score_event_rules` r ON r.`event_type` = e.`event_type`
     WHERE e.`user_id` = p_user AND r.`metric_key` = 'onboarding_done'
       AND EXISTS (SELECT 1 FROM `user_profiles` u WHERE u.`user_id` = e.`user_id`
                      AND (IFNULL(u.`education_category`, '') = '' OR IFNULL(u.`city`, '') = ''));
    SET v_changed = v_changed + ROW_COUNT();

    -- A place freed under a limit goes to an activity done over it.
    IF v_changed > 0 THEN
        UPDATE `score_events` e
          JOIN (SELECT x.`id`, r.`points` AS rule_points, r.`cap_value`,
                       ROW_NUMBER() OVER (
                           PARTITION BY x.`event_type`,
                                        IF(r.`cap_type` = 'daily', DATE(x.`occurred_at`), NULL)
                           ORDER BY IFNULL(x.`meta` = 'capped', 0), x.`seq`) AS place
                  FROM `score_events` x
                  JOIN `score_event_rules` r ON r.`event_type` = x.`event_type`
                 WHERE x.`user_id` = p_user AND r.`is_active` = 1
                   AND r.`cap_type` IN ('daily', 'lifetime')
                   AND x.`event_type` IN ('community_join', 'community_created', 'community_post')
               ) q ON q.`id` = e.`id`
           SET e.`points` = q.rule_points, e.`meta` = NULL
         WHERE e.`meta` = 'capped' AND q.place <= q.`cap_value`;
        SET v_changed = v_changed + ROW_COUNT();
    END IF;

    SELECT v_changed AS changed;
END$$

DELIMITER ;
