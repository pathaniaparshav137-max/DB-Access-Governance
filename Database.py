import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST"),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
            database=os.getenv("MYSQL_DATABASE"),
            port=int(os.getenv("MYSQL_PORT", 3306))
        )

        if connection.is_connected():
            return connection

    except Error as e:
        print("MySQL Connection Failed:", e)

    return None


if __name__ == "__main__":

    print("--------------------------------")
    print(" DB ACCESS GOVERNANCE SYSTEM")
    print("--------------------------------")

    connection = get_connection()

    if connection is not None:
        try:
            print("MySQL Connection Successful!")

            cursor = connection.cursor()
            cursor.execute("SELECT DATABASE()")

            result = cursor.fetchone()

            print("Database Name:", result[0])
            print("Status: Connected Successfully!")

            cursor.close()

        except Error as e:
            print("Database Test Error:", e)

        finally:
            connection.close()
            print("Connection Closed.")

    else:
        print("Please check your MySQL settings.")