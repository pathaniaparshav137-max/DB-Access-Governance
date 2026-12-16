
from Database import get_connection
from werkzeug.security import generate_password_hash

username = input("Enter admin username: ")
password = input("Enter admin password: ")

db = get_connection()

if db:
    cursor = db.cursor()

    hashed_password = generate_password_hash(password)

    try:
        cursor.execute(
            "INSERT INTO admin (username, password) VALUES (%s, %s)",
            (username, hashed_password)
        )

        db.commit()
        print("Admin account created successfully!")

    except Exception as e:
        db.rollback()
        print("Error:", e)

    finally:
        cursor.close()
        db.close()
else:
    print("Database connection failed!")
