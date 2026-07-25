from backend.backend_developer.password_hasher import (
    hash_password,
    verify_password
)


def test_password_hashing():
    password = "Test12345"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)


def test_wrong_password_fails():
    password = "Test12345"
    wrong_password = "WrongPassword"

    hashed = hash_password(password)

    assert not verify_password(wrong_password, hashed)
