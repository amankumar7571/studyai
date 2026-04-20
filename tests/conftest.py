import pytest
import os
import tempfile
import sqlite3
from app import app
from database import init_db

@pytest.fixture
def client():
    db_fd, db_path = tempfile.mkstemp()
    app.config['TESTING'] = True
    app.config['DATABASE'] = db_path

    # Monkeypatch get_db in app.py to use our test DB
    import app as app_module
    def get_test_db():
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    original_get_db = app_module.get_db
    app_module.get_db = get_test_db

    # Also redirect planner's and analytics' DB paths so all modules
    # read/write the same test DB (they use sqlite3.connect(_DB_PATH) directly)
    import logic.planner as planner_module
    original_planner_db = planner_module._DB_PATH
    planner_module._DB_PATH = db_path

    import logic.analytics as analytics_module
    original_analytics_db = analytics_module._DB_PATH
    analytics_module._DB_PATH = db_path

    with app.test_client() as client:
        with app.app_context():
            # Run init_db on the test database
            import database
            original_db_path = database._DB_PATH
            database._DB_PATH = db_path
            original_get_conn = database.get_connection
            database.get_connection = lambda: sqlite3.connect(db_path)
            init_db()
            database.get_connection = original_get_conn
            database._DB_PATH = original_db_path
        yield client

    # Restore originals
    app_module.get_db = original_get_db
    planner_module._DB_PATH = original_planner_db
    analytics_module._DB_PATH = original_analytics_db

    os.close(db_fd)
    os.unlink(db_path)
