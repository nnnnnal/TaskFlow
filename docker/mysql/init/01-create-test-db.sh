#!/bin/bash
set -euo pipefail

: "${MYSQL_ROOT_PASSWORD:?Missing root password}"
: "${MYSQL_USER:?Missing MySQL user}"

MYSQL_PWD="${MYSQL_ROOT_PASSWORD}" mysql \
    --protocol=socket \
    -uroot <<SQL

CREATE DATABASE IF NOT EXISTS taskflow_test
CHARACTER SET utf8mb4
COLLATE utf8mb4_0900_ai_ci;

GRANT ALL PRIVILEGES ON taskflow_test.*
TO '${MYSQL_USER}'@'%';

FLUSH PRIVILEGES;

SQL
