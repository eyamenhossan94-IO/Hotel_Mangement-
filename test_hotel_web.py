import datetime
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import hotel_web
from hotel_booking_system import Booking


class HotelWebIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.original_data_file = hotel_web.DATA_FILE
        cls.original_web_data_file = hotel_web.WEB_DATA_FILE
        hotel_web.DATA_FILE = Path(cls.temp_dir.name) / "hotel_data.json"
        hotel_web.WEB_DATA_FILE = Path(cls.temp_dir.name) / "hotel_web_data.json"
        cls.server = hotel_web.HotelWebServer(("127.0.0.1", 0), hotel_web.HotelRequestHandler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = "http://127.0.0.1:%s" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.server_thread.join()
        hotel_web.DATA_FILE = cls.original_data_file
        hotel_web.WEB_DATA_FILE = cls.original_web_data_file
        hotel_web.SESSIONS.clear()
        cls.temp_dir.cleanup()

    def setUp(self):
        hotel_web.DATA_FILE.unlink(missing_ok=True)
        hotel_web.WEB_DATA_FILE.unlink(missing_ok=True)
        hotel_web.SESSIONS.clear()
        self.cookie = None
        self.check_in = datetime.date.today() + datetime.timedelta(days=2)
        self.check_out = self.check_in + datetime.timedelta(days=2)
        self.query = urlencode({
            "check_in": self.check_in.isoformat(),
            "check_out": self.check_out.isoformat(),
        })

    def request(self, path, payload=None):
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.cookie:
            headers["Cookie"] = self.cookie
        request = Request(
            self.base_url + path,
            data=body,
            headers=headers,
        )
        try:
            with urlopen(request) as response:
                self._capture_cookie(response.headers)
                return response.status, json.loads(response.read())
        except HTTPError as error:
            with error:
                self._capture_cookie(error.headers)
                return error.code, json.loads(error.read())

    def test_secure_cookie_flag_is_enabled_for_https_deployments(self):
        handler = object.__new__(hotel_web.HotelRequestHandler)
        original_setting = hotel_web.SECURE_COOKIES
        try:
            hotel_web.SECURE_COOKIES = True
            handler._set_session_cookie("test-session")
            self.assertIn("; Secure", handler._session_cookie)

            hotel_web.SECURE_COOKIES = False
            handler._set_session_cookie("test-session")
            self.assertNotIn("; Secure", handler._session_cookie)
        finally:
            hotel_web.SECURE_COOKIES = original_setting

    def _capture_cookie(self, headers):
        cookie = headers.get("Set-Cookie")
        if cookie:
            self.cookie = cookie.split(";", 1)[0]

    def test_booking_persists_guest_count_and_prevents_overlapping_reservations(self):
        status, response = self.request("/api/rooms?" + self.query)
        self.assertEqual(status, 200)
        self.assertEqual(len(response["rooms"]), 13)
        room_rates = {room["room_type"]: room["nightly_rate"] for room in response["rooms"]}
        self.assertEqual(room_rates, {
            "Standard Room": 3500.0,
            "Deluxe Room": 5500.0,
            "Suite": 8500.0,
            "Family Room": 7500.0,
            "Executive Suite": 12000.0,
        })

        room_number = response["rooms"][0]["room_number"]
        booking = {
            "room_number": room_number,
            "check_in": self.check_in.isoformat(),
            "check_out": self.check_out.isoformat(),
            "full_name": "Test Guest",
            "email": "guest@example.com",
            "phone": "+61400000000",
            "adults": 3,
            "breakfast": True,
            "parking": True,
            "pool_access": True,
            "gym_access": True,
            "sky_dinner_guests": 2,
            "payment_method": "cash_at_property",
        }
        invalid_booking = dict(booking, sky_dinner_guests=4)
        status, invalid = self.request("/api/bookings", invalid_booking)
        self.assertEqual(status, 400)
        self.assertIn("no more than the number of guests", invalid["error"])

        status, created = self.request("/api/bookings", booking)
        self.assertEqual(status, 201)
        self.assertEqual(created["billing"]["currency"], "BDT")
        self.assertEqual(created["billing"]["total"], 24200.0)
        self.assertEqual(created["billing"]["payment_method_label"], "Cash at the hotel")
        billing_items = {item["name"]: item for item in created["billing"]["items"]}
        self.assertEqual(billing_items["Swimming pool access"]["amount"], 2400.0)
        self.assertEqual(billing_items["Gym access"]["amount"], 1500.0)
        self.assertEqual(billing_items["Sky dinner by crane"]["amount"], 10000.0)

        stored = json.loads(hotel_web.DATA_FILE.read_text(encoding="utf-8"))
        saved_booking = stored["bookings"][0]
        self.assertEqual(saved_booking["currency"], "BDT")
        self.assertEqual(saved_booking["guests"], 3)
        self.assertEqual(Booking.from_dict(saved_booking).guests, 3)
        self.assertEqual(Booking.from_dict(saved_booking).currency, "BDT")
        self.assertEqual(Booking.from_dict(saved_booking).billing["total"], 24200.0)

        status, rooms = self.request("/api/rooms?" + self.query)
        self.assertEqual(status, 200)
        self.assertFalse(next(room for room in rooms["rooms"] if room["room_number"] == room_number)["available"])
        status, conflict = self.request("/api/bookings", booking)
        self.assertEqual(status, 409)
        self.assertIn("no longer available", conflict["error"])
        self.assertTrue(created["booking_id"])

    def test_guest_accounts_can_sign_in_and_submit_one_review(self):
        review = {"rating": 5, "review": "The room felt calm and the welcome was wonderful."}
        status, response = self.request("/api/reviews", review)
        self.assertEqual(status, 401)

        status, account = self.request("/api/accounts", {
            "full_name": "Avery Guest",
            "email": "Avery@example.com",
            "password": "a-very-safe-passphrase",
        })
        self.assertEqual(status, 201)
        self.assertTrue(account["authenticated"])
        stored = json.loads(hotel_web.WEB_DATA_FILE.read_text(encoding="utf-8"))
        self.assertNotIn("password", stored["accounts"][0])
        self.assertNotIn("a-very-safe-passphrase", hotel_web.WEB_DATA_FILE.read_text(encoding="utf-8"))

        status, response = self.request("/api/reviews", review)
        self.assertEqual(status, 201)
        self.assertEqual(response["review"]["reviewer"], "Avery")
        status, reviews = self.request("/api/reviews")
        self.assertEqual(status, 200)
        self.assertEqual(len(reviews["reviews"]), 1)
        status, duplicate = self.request("/api/reviews", review)
        self.assertEqual(status, 409)

        self.request("/api/logout", {})
        status, session = self.request("/api/session")
        self.assertFalse(session["authenticated"])
        status, invalid = self.request("/api/session", {
            "email": "avery@example.com",
            "password": "incorrect-password",
        })
        self.assertEqual(status, 401)
        status, signed_in = self.request("/api/session", {
            "email": "avery@example.com",
            "password": "a-very-safe-passphrase",
        })
        self.assertEqual(status, 200)
        self.assertTrue(signed_in["authenticated"])

    def test_legacy_bookings_default_to_one_guest(self):
        booking = Booking.from_dict({
            "booking_id": "legacy",
            "guest_id": "guest",
            "room_number": "101",
            "check_in": self.check_in.isoformat(),
            "nights": 1,
            "status": "Active",
        })
        self.assertEqual(booking.guests, 1)
        self.assertEqual(booking.currency, "AUD")


if __name__ == "__main__":
    unittest.main()
