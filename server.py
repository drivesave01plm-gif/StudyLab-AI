import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from cryptography.fernet import Fernet, InvalidToken


APP_ROOT = Path(__file__).resolve().parent
DATA_DIR = Path.home() / ".studylab-ai"
ACCOUNTS_FILE = Path(os.environ.get("STUDYLAB_ACCOUNTS_FILE", DATA_DIR / "accounts.enc"))
KEY_FILE = Path(os.environ.get("STUDYLAB_KEY_FILE", DATA_DIR / "vault.key"))
PASSWORD_ITERATIONS = 310_000
SESSION_SECONDS = 24 * 60 * 60
MAX_REQUEST_BYTES = 16 * 1024
USERNAME_PATTERN = re.compile(r"^[a-z0-9._-]{3,32}$")
STORE_LOCK = threading.RLock()
SESSIONS = {}


class APIError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class VaultError(Exception):
    pass


def _cipher():
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not KEY_FILE.exists():
        key = Fernet.generate_key()
        try:
            descriptor = os.open(str(KEY_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(descriptor, "wb") as key_file:
                key_file.write(key)
        except FileExistsError:
            pass
        if os.name != "nt":
            os.chmod(KEY_FILE, 0o600)
    try:
        return Fernet(KEY_FILE.read_bytes())
    except (OSError, ValueError) as error:
        raise VaultError("Không đọc được khóa mã hóa trong thư mục dữ liệu riêng.") from error


def load_accounts():
    if not ACCOUNTS_FILE.exists():
        return []
    try:
        plaintext = _cipher().decrypt(ACCOUNTS_FILE.read_bytes())
        records = json.loads(plaintext.decode("utf-8"))
    except InvalidToken as error:
        raise VaultError("Không giải mã được kho tài khoản; hãy kiểm tra khóa vault.key.") from error
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise VaultError("Kho tài khoản bị hỏng hoặc không đọc được.") from error
    if not isinstance(records, list) or any(
        not isinstance(record, dict)
        or not re.fullmatch(r"[a-f0-9]{32}", str(record.get("id", "")))
        or not USERNAME_PATTERN.fullmatch(str(record.get("username", "")))
        or not re.fullmatch(r"[a-f0-9]{32}", str(record.get("salt", "")))
        or not re.fullmatch(r"[a-f0-9]{64}", str(record.get("passwordHash", "")))
        or not isinstance(record.get("displayName"), str)
        for record in records
    ):
        raise VaultError("Cấu trúc kho tài khoản không hợp lệ.")
    return records


def save_accounts(records):
    ACCOUNTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    encrypted = _cipher().encrypt(json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    temporary = ACCOUNTS_FILE.with_name(ACCOUNTS_FILE.name + "." + secrets.token_hex(8) + ".tmp")
    try:
        temporary.write_bytes(encrypted)
        if os.name != "nt":
            os.chmod(temporary, 0o600)
        os.replace(temporary, ACCOUNTS_FILE)
    finally:
        if temporary.exists():
            temporary.unlink()


def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), PASSWORD_ITERATIONS
    ).hex()


def _public_account(record):
    return {
        "id": record["id"],
        "username": record["username"],
        "displayName": record["displayName"],
        "className": record.get("className", ""),
        "schoolName": record.get("schoolName", ""),
    }


def _new_account(payload):
    username = str(payload.get("username", "")).strip().lower()
    password = payload.get("password")
    display_name = str(payload.get("displayName", "")).strip()
    class_name = str(payload.get("className", "")).strip()
    school_name = str(payload.get("schoolName", "")).strip()

    if not USERNAME_PATTERN.fullmatch(username):
        raise APIError(400, "Tên đăng nhập cần 3–32 ký tự: chữ không dấu, số, dấu chấm, gạch dưới hoặc gạch ngang.")
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        raise APIError(400, "Mật khẩu cần từ 8 đến 128 ký tự.")
    if not display_name or len(display_name) > 50:
        raise APIError(400, "Tên hiển thị là bắt buộc và tối đa 50 ký tự.")
    if len(class_name) > 50 or len(school_name) > 100:
        raise APIError(400, "Tên lớp tối đa 50 ký tự, tên trường tối đa 100 ký tự.")

    salt = secrets.token_hex(16)
    return {
        "id": secrets.token_hex(16),
        "username": username,
        "displayName": display_name,
        "className": class_name,
        "schoolName": school_name,
        "salt": salt,
        "passwordHash": _hash_password(password, salt),
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }


class StudyLabHandler(BaseHTTPRequestHandler):
    server_version = "StudyLabLocal/1.0"

    def log_message(self, format_string, *args):
        print("%s - %s" % (self.address_string(), format_string % args))

    def _send_json(self, status, payload, headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, message):
        self._send_json(status, {"error": message})

    def _check_request_origin(self):
        host = self.headers.get("Host", "").split(":")[0].strip("[]").lower()
        if host not in ("localhost", "127.0.0.1"):
            raise APIError(403, "Chỉ được truy cập StudyLab AI từ máy tính này.")
        origin = self.headers.get("Origin")
        if origin:
            origin_host = (urlsplit(origin).hostname or "").lower()
            if origin_host not in ("localhost", "127.0.0.1"):
                raise APIError(403, "Yêu cầu khác nguồn không được phép.")

    def _read_json(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise APIError(400, "Độ dài yêu cầu không hợp lệ.") from error
        if size < 1 or size > MAX_REQUEST_BYTES:
            raise APIError(413, "Kích thước yêu cầu không hợp lệ.")
        try:
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise APIError(400, "Nội dung JSON không hợp lệ.") from error
        if not isinstance(payload, dict):
            raise APIError(400, "Nội dung yêu cầu phải là một đối tượng JSON.")
        return payload

    def _session_token(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            return ""
        morsel = cookie.get("studylab_session")
        return morsel.value if morsel else ""

    def _session_account(self):
        token = self._session_token()
        session = SESSIONS.get(token)
        if not session:
            return None
        if session["expires"] <= time.time():
            SESSIONS.pop(token, None)
            return None
        account = next((item for item in load_accounts() if item.get("id") == session["accountId"]), None)
        return _public_account(account) if account else None

    def _create_session(self, account):
        token = secrets.token_urlsafe(32)
        SESSIONS[token] = {"accountId": account["id"], "expires": time.time() + SESSION_SECONDS}
        return {
            "Set-Cookie": (
                f"studylab_session={token}; HttpOnly; SameSite=Strict; "
                f"Path=/; Max-Age={SESSION_SECONDS}"
            )
        }

    def _serve_static(self, request_path):
        if request_path in ("", "/"):
            target = APP_ROOT / "index.html"
        elif request_path == "/index.html":
            target = APP_ROOT / "index.html"
        elif request_path in ("/data/studylab-bank.json", "/data/community-catalog.json"):
            target = (APP_ROOT / request_path.lstrip("/")).resolve()
            if APP_ROOT not in target.parents:
                self._error(404, "Không tìm thấy tệp.")
                return
        elif request_path.startswith("/data/exams/"):
            relative = unquote(request_path[len("/data/exams/"):])
            target = (APP_ROOT / "data" / "exams" / relative).resolve()
            exams_root = (APP_ROOT / "data" / "exams").resolve()
            if exams_root not in target.parents or target.suffix.lower() != ".json":
                self._error(404, "Không tìm thấy tệp đề.")
                return
        else:
            self._error(404, "Không tìm thấy trang.")
            return
        if not target.is_file():
            self._error(404, "Không tìm thấy tệp.")
            return
        body = target.read_bytes()
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            self._check_request_origin()
            request_path = urlsplit(self.path).path
            if request_path == "/api/status":
                with STORE_LOCK:
                    accounts = load_accounts()
                self._send_json(200, {"mode": "encrypted-local", "accountCount": len(accounts)})
            elif request_path == "/api/session":
                with STORE_LOCK:
                    account = self._session_account()
                if not account:
                    self._send_json(200, {"account": None})
                    return
                self._send_json(200, {"account": account})
            else:
                self._serve_static(request_path)
        except APIError as error:
            self._error(error.status, str(error))
        except VaultError as error:
            self._error(500, str(error))
        except OSError:
            self._error(500, "Không thể đọc dữ liệu cục bộ.")

    def do_POST(self):
        try:
            self._check_request_origin()
            request_path = urlsplit(self.path).path
            if request_path == "/api/logout":
                with STORE_LOCK:
                    SESSIONS.pop(self._session_token(), None)
                self._send_json(200, {"ok": True}, {
                    "Set-Cookie": "studylab_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0"
                })
                return
            if request_path not in ("/api/register", "/api/login"):
                self._error(404, "Không tìm thấy API.")
                return

            payload = self._read_json()
            username = str(payload.get("username", "")).strip().lower()
            password = payload.get("password")
            with STORE_LOCK:
                accounts = load_accounts()
                if request_path == "/api/register":
                    account = _new_account(payload)
                    if any(item.get("username", "").lower() == account["username"] for item in accounts):
                        raise APIError(409, "Tên đăng nhập này đã được sử dụng.")
                    accounts.append(account)
                    save_accounts(accounts)
                    status = 201
                else:
                    account = next((item for item in accounts if item.get("username", "").lower() == username), None)
                    salt = account.get("salt", "00" * 16) if account else "00" * 16
                    expected = account.get("passwordHash", "0" * 64) if account else "0" * 64
                    valid = (
                        isinstance(password, str)
                        and 8 <= len(password) <= 128
                        and hmac.compare_digest(_hash_password(password, salt), expected)
                    )
                    if not account or not valid:
                        raise APIError(401, "Tên đăng nhập hoặc mật khẩu không đúng.")
                    status = 200
                public_account = _public_account(account)
                headers = self._create_session(account)
            self._send_json(status, {"account": public_account}, headers)
        except APIError as error:
            self._error(error.status, str(error))
        except VaultError as error:
            self._error(500, str(error))
        except OSError:
            self._error(500, "Không thể lưu kho tài khoản cục bộ.")


def main():
    port = int(os.environ.get("STUDYLAB_PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), StudyLabHandler)
    print(f"StudyLab AI running at http://127.0.0.1:{port}/")
    print(f"Encrypted account vault: {ACCOUNTS_FILE}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐang dừng StudyLab AI.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
