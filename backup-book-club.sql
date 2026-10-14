-- MySQL dump 10.13  Distrib 8.4.11, for Linux (x86_64)
--
-- Host: localhost    Database: book_club
-- ------------------------------------------------------
-- Server version	8.4.11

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
-- Table structure for table `Author`
--

DROP TABLE IF EXISTS `Author`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Author` (
  `author_id` int NOT NULL AUTO_INCREMENT,
  `author_name` varchar(45) NOT NULL,
  PRIMARY KEY (`author_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Author`
--

LOCK TABLES `Author` WRITE;
/*!40000 ALTER TABLE `Author` DISABLE KEYS */;
/*!40000 ALTER TABLE `Author` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Book_Authors`
--

DROP TABLE IF EXISTS `Book_Authors`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Book_Authors` (
  `bookAuths_id` int NOT NULL AUTO_INCREMENT,
  `book_id` int NOT NULL,
  `author_id` int NOT NULL,
  PRIMARY KEY (`bookAuths_id`),
  UNIQUE KEY `uq_book_author` (`book_id`,`author_id`),
  KEY `fk_ba_author` (`author_id`),
  CONSTRAINT `fk_ba_author` FOREIGN KEY (`author_id`) REFERENCES `Author` (`author_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ba_book` FOREIGN KEY (`book_id`) REFERENCES `Books` (`book_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Book_Authors`
--

LOCK TABLES `Book_Authors` WRITE;
/*!40000 ALTER TABLE `Book_Authors` DISABLE KEYS */;
/*!40000 ALTER TABLE `Book_Authors` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Book_Genres`
--

DROP TABLE IF EXISTS `Book_Genres`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Book_Genres` (
  `bookGenres_id` int NOT NULL AUTO_INCREMENT,
  `book_id` int NOT NULL,
  `genres_id` int NOT NULL,
  PRIMARY KEY (`bookGenres_id`),
  UNIQUE KEY `uq_book_genre` (`book_id`,`genres_id`),
  KEY `fk_bg_genres` (`genres_id`),
  CONSTRAINT `fk_bg_book` FOREIGN KEY (`book_id`) REFERENCES `Books` (`book_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_bg_genres` FOREIGN KEY (`genres_id`) REFERENCES `Genres` (`genres_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Book_Genres`
--

LOCK TABLES `Book_Genres` WRITE;
/*!40000 ALTER TABLE `Book_Genres` DISABLE KEYS */;
/*!40000 ALTER TABLE `Book_Genres` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Books`
--

DROP TABLE IF EXISTS `Books`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Books` (
  `book_id` int NOT NULL AUTO_INCREMENT,
  `book_name` varchar(45) NOT NULL,
  `publi_id` int NOT NULL,
  PRIMARY KEY (`book_id`),
  KEY `fk_books_publisher` (`publi_id`),
  CONSTRAINT `fk_books_publisher` FOREIGN KEY (`publi_id`) REFERENCES `Publisher` (`publi_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Books`
--

LOCK TABLES `Books` WRITE;
/*!40000 ALTER TABLE `Books` DISABLE KEYS */;
/*!40000 ALTER TABLE `Books` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Club`
--

DROP TABLE IF EXISTS `Club`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Club` (
  `club_id` int NOT NULL AUTO_INCREMENT,
  `club_name` varchar(80) NOT NULL,
  `club_description` varchar(500) DEFAULT NULL,
  `club_visibility` enum('PUBLIC','PRIVATE') NOT NULL DEFAULT 'PUBLIC',
  `host_user_id` int NOT NULL,
  `club_created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`club_id`),
  KEY `fk_club_host` (`host_user_id`),
  CONSTRAINT `fk_club_host` FOREIGN KEY (`host_user_id`) REFERENCES `User` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Club`
--

LOCK TABLES `Club` WRITE;
/*!40000 ALTER TABLE `Club` DISABLE KEYS */;
/*!40000 ALTER TABLE `Club` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Club_Member`
--

DROP TABLE IF EXISTS `Club_Member`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Club_Member` (
  `clubMember_id` int NOT NULL AUTO_INCREMENT,
  `club_id` int NOT NULL,
  `user_id` int NOT NULL,
  `member_role` enum('HOST','MEMBER') NOT NULL DEFAULT 'MEMBER',
  `member_status` enum('ACTIVE','LEFT','REMOVED') NOT NULL DEFAULT 'ACTIVE',
  `joined_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`clubMember_id`),
  UNIQUE KEY `uq_club_user` (`club_id`,`user_id`),
  KEY `fk_cm_user` (`user_id`),
  CONSTRAINT `fk_cm_club` FOREIGN KEY (`club_id`) REFERENCES `Club` (`club_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_cm_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Club_Member`
--

LOCK TABLES `Club_Member` WRITE;
/*!40000 ALTER TABLE `Club_Member` DISABLE KEYS */;
/*!40000 ALTER TABLE `Club_Member` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Draw`
--

DROP TABLE IF EXISTS `Draw`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Draw` (
  `draw_id` int NOT NULL AUTO_INCREMENT,
  `club_id` int NOT NULL,
  `requested_by_member` int NOT NULL,
  `draw_status` enum('SUCCESS','FAILED') NOT NULL,
  `drawn_book_id` int DEFAULT NULL,
  `draw_notes` varchar(255) DEFAULT NULL,
  `drawn_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`draw_id`),
  KEY `fk_draw_club` (`club_id`),
  KEY `fk_draw_member` (`requested_by_member`),
  KEY `fk_draw_book` (`drawn_book_id`),
  CONSTRAINT `fk_draw_book` FOREIGN KEY (`drawn_book_id`) REFERENCES `Books` (`book_id`),
  CONSTRAINT `fk_draw_club` FOREIGN KEY (`club_id`) REFERENCES `Club` (`club_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_draw_member` FOREIGN KEY (`requested_by_member`) REFERENCES `Club_Member` (`clubMember_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Draw`
--

LOCK TABLES `Draw` WRITE;
/*!40000 ALTER TABLE `Draw` DISABLE KEYS */;
/*!40000 ALTER TABLE `Draw` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Genres`
--

DROP TABLE IF EXISTS `Genres`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Genres` (
  `genres_id` int NOT NULL AUTO_INCREMENT,
  `genres_name` varchar(45) NOT NULL,
  PRIMARY KEY (`genres_id`),
  UNIQUE KEY `genres_name` (`genres_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Genres`
--

LOCK TABLES `Genres` WRITE;
/*!40000 ALTER TABLE `Genres` DISABLE KEYS */;
/*!40000 ALTER TABLE `Genres` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Invitation`
--

DROP TABLE IF EXISTS `Invitation`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Invitation` (
  `invitation_id` int NOT NULL AUTO_INCREMENT,
  `club_id` int NOT NULL,
  `invited_user_id` int NOT NULL,
  `invited_by_user_id` int NOT NULL,
  `invitation_status` enum('PENDING','ACCEPTED','DECLINED','EXPIRED','CANCELLED') NOT NULL DEFAULT 'PENDING',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `responded_at` datetime DEFAULT NULL,
  PRIMARY KEY (`invitation_id`),
  KEY `fk_inv_club` (`club_id`),
  KEY `fk_inv_invited` (`invited_user_id`),
  KEY `fk_inv_by` (`invited_by_user_id`),
  CONSTRAINT `fk_inv_by` FOREIGN KEY (`invited_by_user_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `fk_inv_club` FOREIGN KEY (`club_id`) REFERENCES `Club` (`club_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_inv_invited` FOREIGN KEY (`invited_user_id`) REFERENCES `User` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Invitation`
--

LOCK TABLES `Invitation` WRITE;
/*!40000 ALTER TABLE `Invitation` DISABLE KEYS */;
/*!40000 ALTER TABLE `Invitation` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Join_Request`
--

DROP TABLE IF EXISTS `Join_Request`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Join_Request` (
  `joinRequest_id` int NOT NULL AUTO_INCREMENT,
  `club_id` int NOT NULL,
  `user_id` int NOT NULL,
  `request_status` enum('PENDING','APPROVED','REJECTED','CANCELLED') NOT NULL DEFAULT 'PENDING',
  `requested_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `decided_at` datetime DEFAULT NULL,
  `decided_by_user_id` int DEFAULT NULL,
  PRIMARY KEY (`joinRequest_id`),
  KEY `fk_jr_club` (`club_id`),
  KEY `fk_jr_user` (`user_id`),
  KEY `fk_jr_decider` (`decided_by_user_id`),
  CONSTRAINT `fk_jr_club` FOREIGN KEY (`club_id`) REFERENCES `Club` (`club_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_jr_decider` FOREIGN KEY (`decided_by_user_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `fk_jr_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Join_Request`
--

LOCK TABLES `Join_Request` WRITE;
/*!40000 ALTER TABLE `Join_Request` DISABLE KEYS */;
/*!40000 ALTER TABLE `Join_Request` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Publisher`
--

DROP TABLE IF EXISTS `Publisher`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Publisher` (
  `publi_id` int NOT NULL AUTO_INCREMENT,
  `publi_name` varchar(45) NOT NULL,
  PRIMARY KEY (`publi_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Publisher`
--

LOCK TABLES `Publisher` WRITE;
/*!40000 ALTER TABLE `Publisher` DISABLE KEYS */;
/*!40000 ALTER TABLE `Publisher` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Reading_Confirmation`
--

DROP TABLE IF EXISTS `Reading_Confirmation`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Reading_Confirmation` (
  `readingConf_id` int NOT NULL AUTO_INCREMENT,
  `readingCycle_id` int NOT NULL,
  `clubMember_id` int NOT NULL,
  `response` enum('PENDING','ACCEPTED','DECLINED','ALREADY_READ') NOT NULL DEFAULT 'PENDING',
  `responded_at` datetime DEFAULT NULL,
  PRIMARY KEY (`readingConf_id`),
  UNIQUE KEY `uq_cycle_member` (`readingCycle_id`,`clubMember_id`),
  KEY `fk_rconf_member` (`clubMember_id`),
  CONSTRAINT `fk_rconf_cycle` FOREIGN KEY (`readingCycle_id`) REFERENCES `Reading_Cycle` (`readingCycle_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_rconf_member` FOREIGN KEY (`clubMember_id`) REFERENCES `Club_Member` (`clubMember_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Reading_Confirmation`
--

LOCK TABLES `Reading_Confirmation` WRITE;
/*!40000 ALTER TABLE `Reading_Confirmation` DISABLE KEYS */;
/*!40000 ALTER TABLE `Reading_Confirmation` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Reading_Cycle`
--

DROP TABLE IF EXISTS `Reading_Cycle`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Reading_Cycle` (
  `readingCycle_id` int NOT NULL AUTO_INCREMENT,
  `club_id` int NOT NULL,
  `draw_id` int NOT NULL,
  `book_id` int NOT NULL,
  `cycle_status` enum('AWAITING_CONFIRMATION','IN_PROGRESS','COMPLETED','CANCELLED') NOT NULL DEFAULT 'AWAITING_CONFIRMATION',
  `start_date` date DEFAULT NULL,
  `end_date` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`readingCycle_id`),
  UNIQUE KEY `draw_id` (`draw_id`),
  KEY `fk_rc_club` (`club_id`),
  KEY `fk_rc_book` (`book_id`),
  CONSTRAINT `fk_rc_book` FOREIGN KEY (`book_id`) REFERENCES `Books` (`book_id`),
  CONSTRAINT `fk_rc_club` FOREIGN KEY (`club_id`) REFERENCES `Club` (`club_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_rc_draw` FOREIGN KEY (`draw_id`) REFERENCES `Draw` (`draw_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Reading_Cycle`
--

LOCK TABLES `Reading_Cycle` WRITE;
/*!40000 ALTER TABLE `Reading_Cycle` DISABLE KEYS */;
/*!40000 ALTER TABLE `Reading_Cycle` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `User`
--

DROP TABLE IF EXISTS `User`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `User` (
  `user_id` int NOT NULL AUTO_INCREMENT,
  `user_name` varchar(45) NOT NULL,
  `user_lastName` varchar(45) NOT NULL,
  `user_email` varchar(100) NOT NULL,
  `user_nick` varchar(45) NOT NULL,
  `user_password_hash` varchar(255) NOT NULL,
  `user_RegData` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `user_email` (`user_email`),
  UNIQUE KEY `user_nick` (`user_nick`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `User`
--

LOCK TABLES `User` WRITE;
/*!40000 ALTER TABLE `User` DISABLE KEYS */;
/*!40000 ALTER TABLE `User` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `User_Book_History`
--

DROP TABLE IF EXISTS `User_Book_History`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `User_Book_History` (
  `userBookHist_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `book_id` int NOT NULL,
  PRIMARY KEY (`userBookHist_id`),
  UNIQUE KEY `uq_user_book` (`user_id`,`book_id`),
  KEY `fk_ubh_book` (`book_id`),
  CONSTRAINT `fk_ubh_book` FOREIGN KEY (`book_id`) REFERENCES `Books` (`book_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ubh_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `User_Book_History`
--

LOCK TABLES `User_Book_History` WRITE;
/*!40000 ALTER TABLE `User_Book_History` DISABLE KEYS */;
/*!40000 ALTER TABLE `User_Book_History` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `User_Interest`
--

DROP TABLE IF EXISTS `User_Interest`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `User_Interest` (
  `userInterest_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `genres_id` int NOT NULL,
  PRIMARY KEY (`userInterest_id`),
  UNIQUE KEY `uq_user_interest` (`user_id`,`genres_id`),
  KEY `fk_ui_genres` (`genres_id`),
  CONSTRAINT `fk_ui_genres` FOREIGN KEY (`genres_id`) REFERENCES `Genres` (`genres_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ui_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `User_Interest`
--

LOCK TABLES `User_Interest` WRITE;
/*!40000 ALTER TABLE `User_Interest` DISABLE KEYS */;
/*!40000 ALTER TABLE `User_Interest` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-10-14  9:58:13
