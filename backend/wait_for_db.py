import os
import sys
import time

import pymysql


def main() -> None:
    attempts = int(os.getenv("DB_WAIT_ATTEMPTS", "40"))
    delay = float(os.getenv("DB_WAIT_DELAY_SECONDS", "2"))
    config = {
        "host": os.getenv("MYSQL_HOST", "mysql"),
        "port": int(os.getenv("MYSQL_INTERNAL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "orquideario"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE", "orquidearioMAS"),
        "connect_timeout": 3,
    }

    for attempt in range(1, attempts + 1):
        try:
            connection = pymysql.connect(**config)
            connection.close()
            print("MySQL acepta conexiones TCP.", flush=True)
            return
        except pymysql.MySQLError as exc:
            if attempt == attempts:
                print(
                    f"MySQL no estuvo disponible después de {attempts} intentos: {exc}",
                    file=sys.stderr,
                    flush=True,
                )
                raise SystemExit(1) from exc
            print(
                f"Esperando MySQL ({attempt}/{attempts})…",
                flush=True,
            )
            time.sleep(delay)


if __name__ == "__main__":
    main()
