from backend.backend_developer.password_hasher import (
    hash_password,
    verify_password
)


def test_password_hashing():
    password = "Test12345"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)


def test_hashing_does_not_print_plain_password(capsys):
    password = "Test12345"

    hash_password(password)

    captured = capsys.readouterr()

    assert password not in captured.out
    assert password not in captured.err


def test_wrong_password_fails():
    password = "Test12345"
    wrong_password = "WrongPassword"

    hashed = hash_password(password)

    assert not verify_password(wrong_password, hashed)
