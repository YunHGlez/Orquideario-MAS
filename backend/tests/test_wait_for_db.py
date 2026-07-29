from unittest.mock import Mock, patch

import pymysql

from wait_for_db import main


def test_wait_for_db_returns_after_success():
    connection = Mock()
    with patch("wait_for_db.pymysql.connect", return_value=connection):
        main()
    connection.close.assert_called_once()


def test_wait_for_db_retries_transient_failure(monkeypatch):
    monkeypatch.setenv("DB_WAIT_ATTEMPTS", "2")
    monkeypatch.setenv("DB_WAIT_DELAY_SECONDS", "0")
    connection = Mock()

    with patch(
        "wait_for_db.pymysql.connect",
        side_effect=[pymysql.MySQLError("temporal"), connection],
    ):
        main()
    connection.close.assert_called_once()
