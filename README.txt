DB ACCESS GOVERNANCE SYSTEM
===========================

PROJECT FOLDER STRUCTURE
-----------------------

DB_Access_Governance/
 |- app.py               Flask application (all routes)
 |- Database.py          MySQL database connection
 |- setup_database.py    Creates database tables and demo data
 |- create_admin.py      Script to create another administrator
 |- requirements.txt     Required Python packages
 |- START_PROJECT.bat    Batch file to start the project
 |- templates/
 |    |- login.html      Login page
 |    |- dashboard.html  Dashboard page
 |- static/
      |- style.css       Login page styling
      |- dash.css        Dashboard styling

HOW TO RUN
----------

1. Start MySQL Server.
2. Make sure the database "db_access_governance" exists.
3. Run START_PROJECT.bat.
4. Open the application in your browser.
5. Log in using your configured administrator credentials.
