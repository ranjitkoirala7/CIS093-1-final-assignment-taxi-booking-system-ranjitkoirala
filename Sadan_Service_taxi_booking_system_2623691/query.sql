CREATE DATABASE IF NOT EXISTS sadanservice_taxi CHARACTER SET utf8mb4;
USE sadanservice_taxi;

CREATE TABLE IF NOT EXISTS accounts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    password_hash VARCHAR(200) NOT NULL,
    role ENUM('admin','driver','customer') NOT NULL,
    vehicle VARCHAR(100) NULL,
    vehicle_type VARCHAR(20) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rides (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    driver_id INT NULL,
    pickup VARCHAR(100) NOT NULL,
    dropoff VARCHAR(100) NOT NULL,
    vehicle_type VARCHAR(20) NOT NULL DEFAULT 'Sedan',
    distance_km DECIMAL(6,1) NOT NULL,
    fare DECIMAL(10,2) NOT NULL,
    status ENUM('pending','accepted','completed','cancelled') NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    accepted_at TIMESTAMP NULL,
    FOREIGN KEY (customer_id) REFERENCES accounts(id) ON DELETE CASCADE,
    FOREIGN KEY (driver_id) REFERENCES accounts(id) ON DELETE SET NULL
);
SHOW TABLES;