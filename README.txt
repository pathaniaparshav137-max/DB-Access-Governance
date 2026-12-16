DB ACCESS GOVERNANCE SYSTEM - FOLDER STRUCTURE
==============================================
DB_Access_Governance/
 |- app.py               Flask app (all routes)
 |- Database.py          MySQL connection (edit password here if needed)
 |- setup_database.py    Creates tables + demo data + default admin
 |- create_admin.py      Optional: add another admin
 |- requirements.txt     flask, mysql-connector-python
 |- START_PROJECT.bat    Double-click to run everything
 |- templates/
 |    |- login.html
 |    |- dashboard.html
 |- static/
      |- style.css       Login page styling
      |- dash.css        Dashboard styling

HOW TO RUN
1. Start MySQL; make sure database "db_access_governance" exists
   (CREATE DATABASE db_access_governance;)
2. Double-click START_PROJECT.bat
3. Login:  admin / admin123
