-- AHACE database schema (tables + stored procedures)
--
-- Create your database first, then import:
--   mysql -u root -p ahace < db/ahace_schema.sql
--
-- This file intentionally contains NO sample data (safe for GitHub).

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `run_events`;
DROP TABLE IF EXISTS `compression_runs`;
DROP TABLE IF EXISTS `files`;

CREATE TABLE `files` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `filename` varchar(512) NOT NULL,
  `size_bytes` bigint NOT NULL,
  `mime` varchar(128) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `sha256` (`sha256`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `compression_runs` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `file_id` bigint NOT NULL,
  `objective` varchar(32) NOT NULL,
  `codec` varchar(32) NOT NULL,
  `params_json` json NOT NULL,
  `orig_size_bytes` bigint NOT NULL,
  `archive_size_bytes` bigint NOT NULL,
  `ratio` double NOT NULL,
  `comp_ms` bigint NOT NULL,
  `decomp_ms` bigint DEFAULT NULL,
  `archive_path` varchar(1024) NOT NULL,
  `status` varchar(32) NOT NULL,
  `error_text` text,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `file_id` (`file_id`),
  KEY `created_at` (`created_at`),
  CONSTRAINT `fk_runs_file` FOREIGN KEY (`file_id`) REFERENCES `files` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `run_events` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `run_id` bigint NOT NULL,
  `step` varchar(64) NOT NULL,
  `message` varchar(1024) NOT NULL,
  `at_ts` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `run_id` (`run_id`),
  KEY `at_ts` (`at_ts`),
  CONSTRAINT `fk_events_run` FOREIGN KEY (`run_id`) REFERENCES `compression_runs` (`id`) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;

DELIMITER ;;

DROP PROCEDURE IF EXISTS `sp_add_run_event`;;
CREATE PROCEDURE `sp_add_run_event`(
  IN p_run_id BIGINT,
  IN p_step VARCHAR(64),
  IN p_message VARCHAR(1024)
)
BEGIN
  INSERT INTO run_events(run_id, step, message)
  VALUES(p_run_id, p_step, p_message);
END ;;

DROP PROCEDURE IF EXISTS `sp_create_run`;;
CREATE PROCEDURE `sp_create_run`(
  IN p_file_id BIGINT,
  IN p_objective VARCHAR(32),
  IN p_codec VARCHAR(32),
  IN p_params_json JSON,
  IN p_orig_size BIGINT,
  IN p_archive_size BIGINT,
  IN p_ratio DOUBLE,
  IN p_comp_ms BIGINT,
  IN p_archive_path VARCHAR(1024),
  IN p_status VARCHAR(32)
)
BEGIN
  INSERT INTO compression_runs(
    file_id, objective, codec, params_json,
    orig_size_bytes, archive_size_bytes, ratio,
    comp_ms, archive_path, status
  ) VALUES (
    p_file_id, p_objective, p_codec, p_params_json,
    p_orig_size, p_archive_size, p_ratio,
    p_comp_ms, p_archive_path, p_status
  );

  SELECT LAST_INSERT_ID() AS run_id;
END ;;

DROP PROCEDURE IF EXISTS `sp_get_or_create_file`;;
CREATE PROCEDURE `sp_get_or_create_file`(
  IN p_sha256 CHAR(64),
  IN p_filename VARCHAR(512),
  IN p_size BIGINT,
  IN p_mime VARCHAR(128)
)
BEGIN
  DECLARE v_id BIGINT;

  SELECT id INTO v_id FROM files WHERE sha256 = p_sha256 LIMIT 1;

  IF v_id IS NULL THEN
    INSERT INTO files(sha256, filename, size_bytes, mime)
    VALUES(p_sha256, p_filename, p_size, p_mime);
    SET v_id = LAST_INSERT_ID();
  END IF;

  SELECT v_id AS file_id;
END ;;

DELIMITER ;
