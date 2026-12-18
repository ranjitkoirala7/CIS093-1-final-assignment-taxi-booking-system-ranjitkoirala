# MySQL connection settings.
# Database connection for Taxi Booking System.
import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "Ranjit#123",
}

DB_NAME = "sadanservice_taxi"


def connect_db():
    """Connect Python to the Taxi Booking System MySQL database."""
    try:
        connection = mysql.connector.connect(
            **DB_CONFIG,
            database=DB_NAME,
        )
        return connection
    except Error as error:
        print("Database connection error:", error)
        return None
