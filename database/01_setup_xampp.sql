-- Run once in phpMyAdmin as a local administrator. Development only.
-- No existing database or tables are deleted, and existing passwords are not overwritten.
CREATE DATABASE IF NOT EXISTS medisense CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'medisense'@'localhost' IDENTIFIED BY 'medisense_local_only';
CREATE USER IF NOT EXISTS 'medisense'@'127.0.0.1' IDENTIFIED BY 'medisense_local_only';
GRANT ALL PRIVILEGES ON medisense.* TO 'medisense'@'localhost';
GRANT ALL PRIVILEGES ON medisense.* TO 'medisense'@'127.0.0.1';
