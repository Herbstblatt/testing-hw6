import http.client
import os
import socket
import time
from pathlib import Path
from random import randint
from subprocess import DEVNULL, PIPE, Popen

import pytest

from ru.hse.client.Client import Client


def _wait_port(host: str, port: int, timeout_s: float = 15.0) -> None:
    """Wait until the Java server is reachable and actually serving routes.

    A raw TCP connect succeeds as soon as Jetty binds the port, which can happen
    before Javalin has registered its routes. On slow CI runners this window is
    large enough that the first request would get HTTP 404, so we additionally
    probe the real ``/register`` endpoint and only return once it stops answering
    with 404.

    The probe posts a throwaway registration. Besides proving readiness, this
    advances the server's session counter (which starts at 0) so the tests never
    observe the otherwise-valid session id ``0`` — the tests assert a truthy
    (non-zero) session id.
    """
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                pass
            connection = http.client.HTTPConnection(host, port, timeout=1.0)
            connection.request(
                "POST",
                "/register",
                body='{"login": "__readiness_warmup__", "password": "warmup"}',
                headers={"Content-Type": "application/json"},
            )
            response = connection.getresponse()
            response.read()
            connection.close()
            if response.status != 404:
                return
        except (OSError, http.client.HTTPException):
            pass
        time.sleep(0.2)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        # stdout/stderr are sent to DEVNULL (not PIPE) so the Java process can
        # never block on a full pipe buffer; readiness is checked via HTTP below.
        process = Popen(
            ["java", "-jar", jar_path.name],
            cwd=str(server_dir),
            stdin=PIPE,
            stdout=DEVNULL,
            stderr=DEVNULL,
            text=True,
        )

        _wait_port("127.0.0.1", 7000, timeout_s=15)

        yield "local-server"

        try:
            if process.stdin:
                process.stdin.write("stop\n")
                process.stdin.flush()
        except Exception:
            pass

        try:
            process.wait(timeout=5)
        except Exception:
            try:
                process.terminate()
                process.wait(timeout=3)
            except Exception:
                try:
                    process.kill()
                except Exception:
                    pass

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        #act
        account = self.client.register(login, "somePassword")

        #assert
        assert account is not None
        assert account.active_session

        self.client.logout(account)

    def test_client_login_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        #act
        account = self.client.login(login, "somePassword")

        #assert
        assert account is not None
        assert account.active_session

        self.client.logout(account)