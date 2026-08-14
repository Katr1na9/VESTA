#!/usr/bin/env bash
set -u

echo HOSTS_MATCHES
grep -nE '^[[:space:]]*127\.0\.0\.1[[:space:]]+postgres([[:space:]]|$)' /etc/hosts
echo GETENT_PLAIN
time getent hosts postgres
echo GETENT_PLAIN_RC=$?
echo GETENT_TIMEOUT_STDOUT
time timeout 5 getent hosts postgres
echo GETENT_TIMEOUT_STDOUT_RC=$?
echo GETENT_TIMEOUT_DEVNULL
time timeout 5 getent hosts postgres >/dev/null
echo GETENT_TIMEOUT_DEVNULL_RC=$?
echo GETENT_TIMEOUT_FILE
time timeout 5 getent hosts postgres >/tmp/vesta-ne3-getent.txt
echo GETENT_TIMEOUT_FILE_RC=$?
cat /tmp/vesta-ne3-getent.txt
echo PYTHON_SOCKET
python3 -c 'import socket; print(socket.gethostbyname("postgres"))'
echo PYTHON_SOCKET_RC=$?
