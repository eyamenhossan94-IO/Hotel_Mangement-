"""Serve the Yeam Thirty One website and its lightweight booking API."""

import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import tempfile
import threading
import time
import uuid
from datetime import date, datetime, timedelta
from http.cookies import CookieError, SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parent
DATA_DIRECTORY = Path(os.environ.get("HOTEL_DATA_DIR", str(ROOT))).expanduser().resolve()
DATA_FILE = DATA_DIRECTORY / "hotel_data.json"
WEB_DATA_FILE = DATA_DIRECTORY / "hotel_web_data.json"
SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "").lower() in ("1", "true", "yes")
DATA_LOCK = threading.RLock()
SESSIONS = {}
SESSION_TTL = 86_400
PASSWORD_ITERATIONS = 310_000
BREAKFAST_RATE = 450.0
PARKING_RATE = 300.0
POOL_ACCESS_RATE = 800.0
GYM_ACCESS_RATE = 500.0
SKY_DINNER_RATE = 5000.0
PAYMENT_METHODS = {
    "card_at_property": "Credit or debit card at the hotel",
    "cash_at_property": "Cash at the hotel",
}
DEFAULT_ROOMS = [
    {"room_number": "101", "room_type": "Standard Room", "nightly_rate": 3500.0, "status": "Available"},
    {"room_number": "102", "room_type": "Standard Room", "nightly_rate": 3500.0, "status": "Available"},
    {"room_number": "103", "room_type": "Standard Room", "nightly_rate": 3500.0, "status": "Available"},
    {"room_number": "104", "room_type": "Standard Room", "nightly_rate": 3500.0, "status": "Available"},
    {"room_number": "201", "room_type": "Deluxe Room", "nightly_rate": 5500.0, "status": "Available"},
    {"room_number": "202", "room_type": "Deluxe Room", "nightly_rate": 5500.0, "status": "Available"},
    {"room_number": "203", "room_type": "Deluxe Room", "nightly_rate": 5500.0, "status": "Available"},
    {"room_number": "301", "room_type": "Suite", "nightly_rate": 8500.0, "status": "Available"},
    {"room_number": "302", "room_type": "Suite", "nightly_rate": 8500.0, "status": "Available"},
    {"room_number": "401", "room_type": "Family Room", "nightly_rate": 7500.0, "status": "Available"},
    {"room_number": "402", "room_type": "Family Room", "nightly_rate": 7500.0, "status": "Available"},
    {"room_number": "501", "room_type": "Executive Suite", "nightly_rate": 12000.0, "status": "Available"},
    {"room_number": "502", "room_type": "Executive Suite", "nightly_rate": 12000.0, "status": "Available"},
]
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^\+?[0-9]{7,15}$")


class RequestError(Exception):
    """An expected request validation error and its HTTP status."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def _read_data():
    if not DATA_FILE.exists():
        return {"guests": [], "rooms": [room.copy() for room in DEFAULT_ROOMS], "bookings": []}
    try:
        with DATA_FILE.open("r", encoding="utf-8") as data_file:
            data = json.load(data_file)
    except (OSError, json.JSONDecodeError) as error:
        raise RequestError("The hotel data file could not be read.", 500) from error
    if not isinstance(data, dict) or any(
        not isinstance(data.get(key, []), list) for key in ("guests", "rooms", "bookings")
    ):
        raise RequestError("The hotel data file has an invalid format.", 500)
    data.setdefault("guests", [])
    data.setdefault("rooms", [])
    data.setdefault("bookings", [])
    return data


def _save_data(data):
    _write_json(DATA_FILE, data, "The reservation could not be saved. Please try again.")


def _read_web_data():
    if not WEB_DATA_FILE.exists():
        return {"accounts": [], "reviews": []}
    try:
        with WEB_DATA_FILE.open("r", encoding="utf-8") as data_file:
            data = json.load(data_file)
    except (OSError, json.JSONDecodeError) as error:
        raise RequestError("The account and review data file could not be read.", 500) from error
    if not isinstance(data, dict) or any(
        not isinstance(data.get(key, []), list) for key in ("accounts", "reviews")
    ):
        raise RequestError("The account and review data file has an invalid format.", 500)
    data.setdefault("accounts", [])
    data.setdefault("reviews", [])
    return data


def _save_web_data(data):
    _write_json(WEB_DATA_FILE, data, "Your account or review could not be saved. Please try again.")


def _write_json(path, data, error_message):
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, delete=False, suffix=".tmp"
        ) as data_file:
            json.dump(data, data_file, indent=2)
            temporary_path = Path(data_file.name)
        temporary_path.replace(path)
    except OSError as error:
        if "temporary_path" in locals():
            temporary_path.unlink(missing_ok=True)
        raise RequestError(error_message, 500) from error


def _parse_date(value, field_name):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise RequestError(f"Enter a valid {field_name} date.") from error


def _booking_overlaps(booking, check_in, check_out):
    if booking.get("status") != "Active":
        return False
    try:
        existing_start = date.fromisoformat(booking["check_in"])
        existing_nights = int(booking["nights"])
    except (KeyError, TypeError, ValueError) as error:
        raise RequestError("An existing reservation has invalid date information.", 500) from error
    if existing_nights < 1:
        raise RequestError("An existing reservation has invalid date information.", 500)
    existing_end = existing_start + timedelta(days=existing_nights)
    return check_in < existing_end and check_out > existing_start


def _available_rooms(data, check_in, check_out):
    active_bookings = data["bookings"]
    rooms = []
    for room in data["rooms"]:
        if not isinstance(room, dict) or not all(
            key in room for key in ("room_number", "room_type", "nightly_rate")
        ):
            raise RequestError("A room record in the hotel data is invalid.", 500)
        occupied = room.get("status") == "Occupied" and check_in <= date.today() < check_out
        overlaps = any(
            booking.get("room_number") == room["room_number"]
            and _booking_overlaps(booking, check_in, check_out)
            for booking in active_bookings
            if isinstance(booking, dict)
        )
        rooms.append({**room, "available": not occupied and not overlaps})
    return rooms


class HotelRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format_string, *args):
        print(f"[{self.log_date_time_string()}] {format_string % args}")

    def _send_json(self, payload, status=200, headers=None):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise RequestError("Send booking and account details as application/json.", 415)
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise RequestError("Invalid request size.") from error
        if content_length < 1 or content_length > 16_384:
            raise RequestError("The request must contain valid booking details.")
        try:
            payload = json.loads(self.rfile.read(content_length))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise RequestError("The booking details must be valid JSON.") from error
        if not isinstance(payload, dict):
            raise RequestError("The booking details must be a JSON object.")
        return payload

    def _set_session_cookie(self, token, max_age=SESSION_TTL):
        secure_attribute = "; Secure" if SECURE_COOKIES else ""
        self._session_cookie = (
            f"yeam_session={token}; HttpOnly; SameSite=Lax; Path=/; "
            f"Max-Age={max_age}{secure_attribute}"
        )

    def _current_session(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        morsel = cookie.get("yeam_session")
        if morsel is None:
            return None
        token = morsel.value
        with DATA_LOCK:
            session = SESSIONS.get(token)
            if not session or session["expires_at"] < time.time():
                SESSIONS.pop(token, None)
                return None
            data = _read_web_data()
            return next(
                (account for account in data["accounts"]
                 if account.get("account_id") == session["account_id"]),
                None,
            )

    def _start_session(self, account_id):
        token = secrets.token_urlsafe(32)
        with DATA_LOCK:
            now = time.time()
            expired = [key for key, value in SESSIONS.items() if value["expires_at"] < now]
            for key in expired:
                SESSIONS.pop(key, None)
            SESSIONS[token] = {"account_id": account_id, "expires_at": now + SESSION_TTL}
        self._set_session_cookie(token)

    def _register_account(self, payload):
        full_name = payload.get("full_name")
        email = payload.get("email")
        password = payload.get("password")
        if not isinstance(full_name, str) or not full_name.strip() or len(full_name.strip()) > 100:
            raise RequestError("Enter your name (up to 100 characters).")
        if not isinstance(email, str) or len(email.strip()) > 254:
            raise RequestError("Enter a valid email address.")
        email = email.strip().lower()
        if not EMAIL_PATTERN.fullmatch(email):
            raise RequestError("Enter a valid email address.")
        if not isinstance(password, str) or not 10 <= len(password) <= 256:
            raise RequestError("Choose a password with at least 10 characters.")

        salt = secrets.token_bytes(16)
        account = {
            "account_id": uuid.uuid4().hex.upper(),
            "full_name": full_name.strip(),
            "email": email,
            "password_salt": salt.hex(),
            "password_hash": hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
            ).hex(),
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        with DATA_LOCK:
            data = _read_web_data()
            if any(existing.get("email") == email for existing in data["accounts"]):
                raise RequestError("An account already exists for that email address.", 409)
            data["accounts"].append(account)
            _save_web_data(data)
        self._start_session(account["account_id"])
        self._send_json({
            "authenticated": True,
            "account": {"full_name": account["full_name"], "email": account["email"]},
        }, 201, {"Set-Cookie": self._session_cookie})

    def _login(self, payload):
        email = payload.get("email")
        password = payload.get("password")
        if not isinstance(email, str) or not isinstance(password, str):
            raise RequestError("Enter your email and password.")
        email = email.strip().lower()
        with DATA_LOCK:
            data = _read_web_data()
            account = next(
                (item for item in data["accounts"] if item.get("email") == email),
                None,
            )
        if account is None:
            raise RequestError("Email or password is incorrect.", 401)
        try:
            salt = bytes.fromhex(account["password_salt"])
            stored_hash = bytes.fromhex(account["password_hash"])
        except (KeyError, TypeError, ValueError) as error:
            raise RequestError("The account record is invalid.", 500) from error
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
        )
        if not hmac.compare_digest(actual_hash, stored_hash):
            raise RequestError("Email or password is incorrect.", 401)
        self._start_session(account["account_id"])
        self._send_json({
            "authenticated": True,
            "account": {"full_name": account["full_name"], "email": account["email"]},
        }, 200, {"Set-Cookie": self._session_cookie})

    def _logout(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            cookie = SimpleCookie()
        morsel = cookie.get("yeam_session")
        if morsel:
            with DATA_LOCK:
                SESSIONS.pop(morsel.value, None)
        self._send_json(
            {"authenticated": False},
            headers={
                "Set-Cookie": (
                    "yeam_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
                    + ("; Secure" if SECURE_COOKIES else "")
                )
            },
        )

    def _create_review(self, payload):
        account = self._current_session()
        if account is None:
            raise RequestError("Sign in to your account before writing a review.", 401)
        rating = payload.get("rating")
        review_text = payload.get("review")
        if type(rating) is not int or not 1 <= rating <= 5:
            raise RequestError("Choose a rating from 1 to 5 stars.")
        if not isinstance(review_text, str) or not 15 <= len(review_text.strip()) <= 1000:
            raise RequestError("Write a review between 15 and 1,000 characters.")

        review = {
            "review_id": uuid.uuid4().hex.upper(),
            "account_id": account["account_id"],
            "reviewer": account["full_name"].split()[0],
            "rating": rating,
            "review": review_text.strip(),
            "created_at": datetime.now().astimezone().date().isoformat(),
        }
        with DATA_LOCK:
            data = _read_web_data()
            if any(item.get("account_id") == account["account_id"] for item in data["reviews"]):
                raise RequestError("Your account has already submitted a review.", 409)
            data["reviews"].append(review)
            _save_web_data(data)
        self._send_json({"review": self._public_review(review)}, 201)

    @staticmethod
    def _public_review(review):
        return {
            "reviewer": review["reviewer"],
            "rating": review["rating"],
            "review": review["review"],
            "created_at": review["created_at"],
        }

    def do_GET(self):
        path = urlsplit(self.path)
        if path.path == "/api/health":
            self._send_json({"status": "ok", "hotel": "Yeam Thirty One"})
            return
        if path.path == "/api/session":
            try:
                account = self._current_session()
                self._send_json({
                    "authenticated": account is not None,
                    "account": (
                        {"full_name": account["full_name"], "email": account["email"]}
                        if account else None
                    ),
                })
            except RequestError as error:
                self._send_json({"error": str(error)}, error.status)
            return
        if path.path == "/api/reviews":
            try:
                with DATA_LOCK:
                    data = _read_web_data()
                    reviews = sorted(data["reviews"], key=lambda item: item.get("created_at", ""), reverse=True)
                self._send_json({"reviews": [self._public_review(item) for item in reviews]})
            except (RequestError, KeyError) as error:
                status = error.status if isinstance(error, RequestError) else 500
                self._send_json({"error": str(error)}, status)
            return
        if path.path != "/api/rooms":
            super().do_GET()
            return

        try:
            query = parse_qs(path.query)
            check_in = _parse_date(query.get("check_in", [None])[0], "check-in")
            check_out = _parse_date(query.get("check_out", [None])[0], "check-out")
            if check_in < date.today():
                raise RequestError("Check-in date cannot be in the past.")
            if check_out <= check_in:
                raise RequestError("Check-out must be after check-in.")
            with DATA_LOCK:
                data = _read_data()
                rooms = _available_rooms(data, check_in, check_out)
            self._send_json({"rooms": rooms})
        except RequestError as error:
            self._send_json({"error": str(error)}, error.status)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/bookings", "/api/accounts", "/api/session", "/api/logout", "/api/reviews"):
            self._send_json({"error": "Not found."}, 404)
            return
        try:
            payload = self._read_json()
            if path == "/api/accounts":
                self._register_account(payload)
                return
            if path == "/api/session":
                self._login(payload)
                return
            if path == "/api/logout":
                self._logout()
                return
            if path == "/api/reviews":
                self._create_review(payload)
                return
            full_name = payload.get("full_name", "").strip()
            email = payload.get("email", "").strip()
            phone = payload.get("phone", "").strip()
            room_number = payload.get("room_number", "").strip()
            guests = payload.get("adults", 2)
            breakfast = payload.get("breakfast", False)
            parking = payload.get("parking", False)
            pool_access = payload.get("pool_access", False)
            gym_access = payload.get("gym_access", False)
            sky_dinner_guests = payload.get("sky_dinner_guests", 0)
            payment_method = payload.get("payment_method", "card_at_property")
            check_in = _parse_date(payload.get("check_in"), "check-in")
            check_out = _parse_date(payload.get("check_out"), "check-out")

            if not full_name or len(full_name) > 100:
                raise RequestError("Enter your name (up to 100 characters).")
            if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
                raise RequestError("Enter a valid email address.")
            if not PHONE_PATTERN.fullmatch(phone):
                raise RequestError("Enter a phone number with 7–15 digits and an optional leading +.")
            if type(guests) is not int or not 1 <= guests <= 4:
                raise RequestError("Choose between 1 and 4 guests.")
            if any(type(value) is not bool for value in (breakfast, parking, pool_access, gym_access)):
                raise RequestError("Choose valid optional services.")
            if type(sky_dinner_guests) is not int or not 0 <= sky_dinner_guests <= guests:
                raise RequestError("Choose a sky-dinner package for no more than the number of guests.")
            if not isinstance(payment_method, str) or payment_method not in PAYMENT_METHODS:
                raise RequestError("Choose a payment method offered at the hotel.")
            if not room_number:
                raise RequestError("Choose a room before requesting a stay.")
            if check_in < date.today():
                raise RequestError("Check-in date cannot be in the past.")
            if check_out <= check_in:
                raise RequestError("Check-out must be after check-in.")

            with DATA_LOCK:
                data = _read_data()
                room = next(
                    (item for item in data["rooms"]
                     if isinstance(item, dict) and item.get("room_number") == room_number),
                    None,
                )
                if room is None:
                    raise RequestError("That room is no longer available. Please search again.", 409)
                if not any(
                    item["room_number"] == room_number and item["available"]
                    for item in _available_rooms(data, check_in, check_out)
                ):
                    raise RequestError("That room is no longer available for these dates. Please search again.", 409)

                nights = (check_out - check_in).days
                room_rate = float(room["nightly_rate"])
                items = [{
                    "name": "Room accommodation",
                    "quantity": nights,
                    "unit": "night",
                    "unit_price": room_rate,
                    "amount": round(room_rate * nights, 2),
                }]
                if breakfast:
                    items.append({
                        "name": "Breakfast",
                        "quantity": guests * nights,
                        "unit": "guest-night",
                        "unit_price": BREAKFAST_RATE,
                        "amount": round(BREAKFAST_RATE * guests * nights, 2),
                    })
                if parking:
                    items.append({
                        "name": "Parking",
                        "quantity": nights,
                        "unit": "night",
                        "unit_price": PARKING_RATE,
                        "amount": round(PARKING_RATE * nights, 2),
                    })
                if pool_access:
                    items.append({
                        "name": "Swimming pool access",
                        "quantity": guests,
                        "unit": "guest-pass",
                        "unit_price": POOL_ACCESS_RATE,
                        "amount": round(POOL_ACCESS_RATE * guests, 2),
                    })
                if gym_access:
                    items.append({
                        "name": "Gym access",
                        "quantity": guests,
                        "unit": "guest-pass",
                        "unit_price": GYM_ACCESS_RATE,
                        "amount": round(GYM_ACCESS_RATE * guests, 2),
                    })
                if sky_dinner_guests:
                    items.append({
                        "name": "Sky dinner by crane",
                        "quantity": sky_dinner_guests,
                        "unit": "guest",
                        "unit_price": SKY_DINNER_RATE,
                        "amount": round(SKY_DINNER_RATE * sky_dinner_guests, 2),
                    })
                billing = {
                    "currency": "BDT",
                    "items": items,
                    "total": round(sum(item["amount"] for item in items), 2),
                    "payment_method": payment_method,
                    "payment_method_label": PAYMENT_METHODS[payment_method],
                    "payment_status": "Due at hotel",
                }
                guest_id = uuid.uuid4().hex[:12].upper()
                booking_id = uuid.uuid4().hex[:10].upper()
                data["guests"].append({
                    "guest_id": guest_id,
                    "full_name": full_name,
                    "phone": phone,
                    "email": email,
                })
                data["bookings"].append({
                    "booking_id": booking_id,
                    "guest_id": guest_id,
                    "room_number": room_number,
                    "currency": "BDT",
                    "check_in": check_in.isoformat(),
                    "nights": nights,
                    "guests": guests,
                    "billing": billing,
                    "status": "Active",
                    "service_fee": 0.0,
                    "total_paid": 0.0,
                })
                for item in data["rooms"]:
                    if item.get("room_number") == room_number:
                        item["status"] = "Reserved"
                        break
                _save_data(data)

            self._send_json({
                "booking_id": booking_id,
                "room_type": room["room_type"],
                "check_in": check_in.isoformat(),
                "billing": billing,
            }, 201)
        except RequestError as error:
            self._send_json({"error": str(error)}, error.status)


class HotelWebServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    parser = argparse.ArgumentParser(description="Run the Yeam Thirty One website.")
    parser.add_argument("--host", default="127.0.0.1", help="interface to serve on (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to serve on (default: 8000)")
    args = parser.parse_args()

    with HotelWebServer((args.host, args.port), HotelRequestHandler) as server:
        display_host = "localhost" if args.host == "127.0.0.1" else args.host
        print(f"Yeam Thirty One is ready at http://{display_host}:{args.port}")
        print("Press Ctrl+C to stop the website.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nWebsite stopped.")


if __name__ == "__main__":
    main()
