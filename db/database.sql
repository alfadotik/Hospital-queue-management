-- db/database.sql
CREATE DATABASE IF NOT EXISTS hospital_queue;
USE hospital_queue;

-- users: username,password,role (roles: admin, nurse, doctor)
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) UNIQUE NOT NULL,
  password VARCHAR(255) NOT NULL,
  role ENUM('admin','nurse','doctor') NOT NULL
);

INSERT INTO users (username, password, role) VALUES
('admin','admin123','admin'),
('nurse1','nurse123','nurse'),
('doctor1','doc123','doctor')
ON DUPLICATE KEY UPDATE username=username;

CREATE TABLE IF NOT EXISTS diseases (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  description TEXT,
  symptoms TEXT
);

INSERT INTO diseases (name, description, symptoms) VALUES
('Flu','Influenza-like illness','fever,cough,body ache,sore throat'),
('Diarrhea','Acute diarrheal disease','loose stools,abdominal pain,dehydration'),
('Chest Pain','Possible cardiac or pulmonary','chest pain,shortness of breath,sweating'),
('Headache','Head pain related disorders','headache,nausea,light sensitivity')
ON DUPLICATE KEY UPDATE name=name;

CREATE TABLE IF NOT EXISTS patients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  age INT,
  gender ENUM('Male','Female','Other') DEFAULT 'Male',
  arrival_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  queue_no INT DEFAULT NULL,
  disease_id INT DEFAULT NULL,
  disease_name VARCHAR(100),
  symptoms TEXT,
  reason VARCHAR(255),
  severity TINYINT DEFAULT 1,
  status ENUM('waiting','called','served','critical','emergency') DEFAULT 'waiting',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (disease_id) REFERENCES diseases(id) ON DELETE SET NULL
);
