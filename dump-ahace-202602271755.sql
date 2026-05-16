-- MySQL dump 10.13  Distrib 8.4.0, for Win64 (x86_64)
--
-- Host: localhost    Database: ahace
-- ------------------------------------------------------
-- Server version	8.0.44

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `compression_runs`
--

DROP TABLE IF EXISTS `compression_runs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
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
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `compression_runs`
--

LOCK TABLES `compression_runs` WRITE;
/*!40000 ALTER TABLE `compression_runs` DISABLE KEYS */;
INSERT INTO `compression_runs` VALUES (5,4,'ratio','zlib','{\"codec\": \"zlib\", \"sha256\": \"dee69b14248fec55111ecb81c84569c9c9503e0c50ed5710f3ff81d6e86430c9\", \"filename\": \"ml program.pdf\", \"orig_size\": 21989877, \"content_type\": \"application/pdf\"}',21989877,21967993,0.9990048148063766,1333,NULL,'E:\\data_compression\\backend\\storage\\archives\\dee69b14248fec55111ecb81c84569c9c9503e0c50ed5710f3ff81d6e86430c9.ahac','done',NULL,'2026-02-27 11:51:10');
/*!40000 ALTER TABLE `compression_runs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `files`
--

DROP TABLE IF EXISTS `files`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `files` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `sha256` char(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `filename` varchar(512) NOT NULL,
  `size_bytes` bigint NOT NULL,
  `mime` varchar(128) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `sha256` (`sha256`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `files`
--

LOCK TABLES `files` WRITE;
/*!40000 ALTER TABLE `files` DISABLE KEYS */;
INSERT INTO `files` VALUES (1,'7e4f868ff446f51d2681ece53f044c3e869666d6d56646f8f4df550989ee1df9','57154 (2).pdf',3140284,'application/pdf','2026-02-27 07:25:39'),(2,'6e323fb2a6683dc12eaec64eca46c791c692dd62f4b6acb6ff422ef9849a6a78','1b26aa2f-f21b-46de-aa34-c97175bd08e0 (1).pdf',454929,'application/pdf','2026-02-27 10:20:19'),(3,'30fc8b24df4bba65181da55e95dbbe53d36a1e5d99b2b03f33bdd3d60b7a7590','2026-02-01 13-55-32.pdf',139837664,'application/pdf','2026-02-27 11:18:44'),(4,'dee69b14248fec55111ecb81c84569c9c9503e0c50ed5710f3ff81d6e86430c9','ml program.pdf',21989877,'application/pdf','2026-02-27 11:51:10');
/*!40000 ALTER TABLE `files` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `run_events`
--

DROP TABLE IF EXISTS `run_events`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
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
) ENGINE=InnoDB AUTO_INCREMENT=20 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `run_events`
--

LOCK TABLES `run_events` WRITE;
/*!40000 ALTER TABLE `run_events` DISABLE KEYS */;
INSERT INTO `run_events` VALUES (18,5,'compress','codec=zlib','2026-02-27 11:51:10'),(19,5,'write','Archive saved to disk','2026-02-27 11:51:10');
/*!40000 ALTER TABLE `run_events` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'ahace'
--
/*!50003 DROP PROCEDURE IF EXISTS `sp_add_run_event` */;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
CREATE DEFINER=`root`@`localhost` PROCEDURE `sp_add_run_event`(
  IN p_run_id BIGINT,
  IN p_step VARCHAR(64),
  IN p_message VARCHAR(1024)
)
BEGIN
  INSERT INTO run_events(run_id, step, message)
  VALUES(p_run_id, p_step, p_message);
END ;;
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
/*!50003 DROP PROCEDURE IF EXISTS `sp_create_run` */;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
CREATE DEFINER=`root`@`localhost` PROCEDURE `sp_create_run`(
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
DELIMITER ;
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
/*!50003 DROP PROCEDURE IF EXISTS `sp_get_or_create_file` */;
/*!50003 SET @saved_cs_client      = @@character_set_client */ ;
/*!50003 SET @saved_cs_results     = @@character_set_results */ ;
/*!50003 SET @saved_col_connection = @@collation_connection */ ;
/*!50003 SET character_set_client  = utf8mb4 */ ;
/*!50003 SET character_set_results = utf8mb4 */ ;
/*!50003 SET collation_connection  = utf8mb4_0900_ai_ci */ ;
/*!50003 SET @saved_sql_mode       = @@sql_mode */ ;
/*!50003 SET sql_mode              = 'ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION' */ ;
DELIMITER ;;
CREATE DEFINER=`root`@`localhost` PROCEDURE `sp_get_or_create_file`(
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
/*!50003 SET sql_mode              = @saved_sql_mode */ ;
/*!50003 SET character_set_client  = @saved_cs_client */ ;
/*!50003 SET character_set_results = @saved_cs_results */ ;
/*!50003 SET collation_connection  = @saved_col_connection */ ;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-02-27 17:55:55
