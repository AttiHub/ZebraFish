import pytest

from app import create_app, db as _db
from app.models.user import User, Role


@pytest.fixture(scope="session")
def app():
    app = create_app("development")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    return app


@pytest.fixture(scope="function")
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture
def client(app, db):
    return app.test_client()


@pytest.fixture
def admin_user(db):
    role = Role(name="admin", permissions={"admin": True})
    db.session.add(role)
    db.session.flush()

    user = User(
        email="admin@test.com",
        username="testadmin",
        display_name="Test Admin",
    )
    user.set_password("TestPassword123!")
    user.roles.append(role)
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def regular_user(db):
    user = User(
        email="user@test.com",
        username="testuser",
        display_name="Test User",
    )
    user.set_password("TestPassword123!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def auth_headers(client, admin_user):
    resp = client.post("/api/v1/auth/login", json={
        "username": "testadmin",
        "password": "TestPassword123!",
    })
    token = resp.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_headers(client, regular_user):
    resp = client.post("/api/v1/auth/login", json={
        "username": "testuser",
        "password": "TestPassword123!",
    })
    token = resp.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}
