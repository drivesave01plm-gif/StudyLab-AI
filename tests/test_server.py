import http.cookiejar
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import server


class EncryptedAccountAPITests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.accounts_file = Path(self.temp_dir.name) / "accounts.enc"
        self.key_file = Path(self.temp_dir.name) / "vault.key"
        self.account_patch = patch.object(server, "ACCOUNTS_FILE", self.accounts_file)
        self.key_patch = patch.object(server, "KEY_FILE", self.key_file)
        self.account_patch.start()
        self.key_patch.start()
        server.SESSIONS.clear()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.StudyLabHandler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = "http://127.0.0.1:%s" % self.httpd.server_port
        self.cookies = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookies))

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)
        server.SESSIONS.clear()
        self.key_patch.stop()
        self.account_patch.stop()
        self.temp_dir.cleanup()

    def request_json(self, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"} if data is not None else {}
        request = urllib.request.Request(self.base_url + path, data=data, headers=headers)
        try:
            with self.opener.open(request) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read().decode("utf-8"))

    def test_sync_catalog_and_exam_files_are_served(self):
        with self.opener.open(self.base_url + "/data/community-catalog.json") as response:
            catalog = json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 200)
            self.assertEqual(catalog["sets"], [])
            self.assertEqual(catalog["reports"], [])

        for path in (
            "/data/exams/toan/test-toan-01.json",
            "/data/exams/vat-ly/test-vat-ly-01.json",
            "/data/exams/tieng-anh/test-tieng-anh-01.json",
        ):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.opener.open(self.base_url + path)
            self.assertEqual(error.exception.code, 404)

    def test_registration_encrypts_vault_and_login_uses_password_hash(self):
        status, result = self.request_json("/api/register", {
            "username": "student01",
            "password": "correct horse battery",
            "displayName": "Học viên thử",
            "className": "12A1",
            "schoolName": "Trường thử",
        })
        self.assertEqual(status, 201)
        self.assertEqual(result["account"]["username"], "student01")
        self.assertTrue(self.accounts_file.exists())
        ciphertext = self.accounts_file.read_bytes()
        self.assertNotIn(b"correct horse battery", ciphertext)
        self.assertNotIn("Học viên thử".encode("utf-8"), ciphertext)
        self.assertTrue(self.key_file.exists())

        status, session = self.request_json("/api/session")
        self.assertEqual(status, 200)
        self.assertEqual(session["account"]["className"], "12A1")

        self.request_json("/api/logout", {})
        status, _ = self.request_json("/api/login", {
            "username": "student01",
            "password": "incorrect password",
        })
        self.assertEqual(status, 401)
        status, result = self.request_json("/api/login", {
            "username": "student01",
            "password": "correct horse battery",
        })
        self.assertEqual(status, 200)
        self.assertEqual(result["account"]["schoolName"], "Trường thử")

    def test_registration_rejects_invalid_username(self):
        status, result = self.request_json("/api/register", {
            "username": "x",
            "password": "correct horse battery",
            "displayName": "Học viên thử",
        })
        self.assertEqual(status, 400)
        self.assertIn("Tên đăng nhập", result["error"])
        self.assertFalse(self.accounts_file.exists())


if __name__ == "__main__":
    unittest.main()
