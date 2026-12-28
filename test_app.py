import os
from types import SimpleNamespace

import pytest

# Set this before importing app: PyMongo creates its client during app startup.
os.environ["MONGO_URI"] = "mongodb://localhost:27017/test_student_db"

import app as app_module
from app import app, mongo
from bson.objectid import ObjectId

@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["MONGO_URI"] = "mongodb://localhost:27017/test_student_db"  # test DB
    client = app.test_client()

    # Setup: clear and create test data
    with app.app_context():
        mongo.db.students.delete_many({})
        mongo.db.students.insert_one({
            "_id": ObjectId("66fddff25f4b5f6a0a123456"),
            "name": "Test Student",
            "email": "test@student.com",
            "course": "Flask"
        })
    yield client

    # Teardown: drop DB after test
    with app.app_context():
        mongo.cx.drop_database("test_student_db")


def test_home_page(client):
    """Test if home page loads correctly"""
    response = client.get('/')
    assert response.status_code == 200
    assert b"Test Student" in response.data


def test_health_check(client):
    """Test that the health endpoint confirms MongoDB connectivity."""
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json == {"status": "healthy", "database": "connected"}


def test_health_check_reports_mongodb_failure(client, monkeypatch):
    """The deploy gate gets a 503 if MongoDB cannot answer its ping."""
    def fail_ping(_command):
        raise RuntimeError("MongoDB unavailable")

    unavailable_mongo = SimpleNamespace(
        cx=SimpleNamespace(admin=SimpleNamespace(command=fail_ping))
    )
    monkeypatch.setattr(app_module, "mongo", unavailable_mongo)

    response = client.get('/health')

    assert response.status_code == 503
    assert response.json == {"status": "unhealthy", "database": "unavailable"}


def test_add_student(client):
    """Test adding a new student"""
    data = {"name": "New User", "email": "new@user.com", "course": "Python"}
    response = client.post('/add', data=data, follow_redirects=True)
    assert response.status_code == 200
    assert b"New User" in response.data


def test_update_student(client):
    """Test updating a student"""
    student_id = "66fddff25f4b5f6a0a123456"
    data = {"name": "Updated Name", "email": "updated@student.com", "course": "Updated Course"}
    response = client.post(f'/update/{student_id}', data=data, follow_redirects=True)
    assert response.status_code == 200
    assert b"Updated Name" in response.data


def test_delete_student(client):
    """Test deleting a student"""
    # Add a temporary student
    with app.app_context():
        student_id = mongo.db.students.insert_one({
            "name": "Temp User",
            "email": "temp@user.com",
            "course": "Temp Course"
        }).inserted_id

    response = client.get(f'/delete/{student_id}', follow_redirects=True)
    assert response.status_code == 200
    assert b"Temp User" not in response.data
