"""Local web interface for the Hotel Booking Management System."""

import json
import math
import os
import re
import threading
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote, urlparse

from hotel_booking_system import (
    Booking,
    DeluxeRoom,
    Guest,
    Room,
    StandardRoom,
    Suite,
    parse_date,
    valid_email,
    valid_phone,
)


ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "hotel_data.json")
WEB_ROOT = os.path.join(ROOT, "web")
LOCK = threading.RLock()
class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class HotelData:
    def __init__(self):
        self.guests = {}
        self.rooms = {}
        self.bookings = {}
        self.load()

    def load(self):
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "r", encoding="utf-8") as data_file:
                data = json.load(data_file)
            self.guests = {
                guest.guest_id: guest
                for guest in (Guest.from_dict(item) for item in data.get("guests", []))
            }
            self.rooms = {
                room.room_number: room
                for room in (Room.from_dict(item) for item in data.get("rooms", []))
            }
            self.bookings = {
                booking.booking_id: booking
                for booking in (Booking.from_dict(item) for item in data.get("bookings", []))
            }
        if not self.rooms:
            for room in (
                StandardRoom("101"), StandardRoom("102"), StandardRoom("103"),
                DeluxeRoom("201"), DeluxeRoom("202"), DeluxeRoom("203"),
                Suite("301"), Suite("302"),
            ):
                self.rooms[room.room_number] = room
            self.save()

    def save(self):
        data = {
            "guests": [guest.to_dict() for guest in self.guests.values()],
            "rooms": [room.to_dict() for room in self.rooms.values()],
            "bookings": [booking.to_dict() for booking in self.bookings.values()],
        }
        temporary_file = DATA_FILE + ".tmp"
        with open(temporary_file, "w", encoding="utf-8") as data_file:
            json.dump(data, data_file, indent=2, default=str)
        os.replace(temporary_file, DATA_FILE)

    def state(self):
        rooms = sorted(self.rooms.values(), key=lambda room: room.room_number)
        guests = sorted(self.guests.values(), key=lambda guest: guest.full_name.lower())
        bookings = sorted(
            self.bookings.values(),
            key=lambda booking: booking.check_in,
            reverse=True,
        )
        completed = [
            booking for booking in self.bookings.values()
            if booking.status == Booking.COMPLETED
        ]
        return {
            "today": date.today().isoformat(),
            "rooms": [
                {
                    "room_number": room.room_number,
                    "room_type": room.room_type,
                    "nightly_rate": room.nightly_rate,
                    "status": room.status,
                }
                for room in rooms
            ],
            "guests": [
                {
                    "guest_id": guest.guest_id,
                    "full_name": guest.full_name,
                    "phone": guest.phone,
                    "email": guest.email,
                }
                for guest in guests
            ],
            "bookings": [
                self.booking_dict(booking) for booking in bookings
            ],
            "summary": {
                "room_count": len(rooms),
                "available_rooms": sum(room.status == Room.AVAILABLE for room in rooms),
                "occupied_rooms": sum(room.status == Room.OCCUPIED for room in rooms),
                "active_bookings": sum(
                    booking.status == Booking.ACTIVE
                    for booking in self.bookings.values()
                ),
                "guest_count": len(guests),
                "revenue": round(sum(booking.total_paid for booking in completed), 2),
                "completed_bookings": len(completed),
            },
        }

    def booking_dict(self, booking):
        guest = self.guests.get(booking.guest_id)
        room = self.rooms.get(booking.room_number)
        return {
            "booking_id": booking.booking_id,
            "guest_id": booking.guest_id,
            "guest_name": guest.full_name if guest else booking.guest_id,
            "room_number": booking.room_number,
            "room_type": room.room_type if room else "Room",
            "nightly_rate": room.nightly_rate if room else 0,
            "check_in": booking.check_in.isoformat(),
            "check_out": booking.check_out_date().isoformat(),
            "nights": booking.nights,
            "status": booking.status,
            "service_fee": booking.service_fee,
            "total_paid": booking.total_paid,
        }

    def create_guest(self, payload):
        guest_id = self.required_text(payload, "guest_id", "Guest ID")
        name = self.required_text(payload, "full_name", "Full name")
        phone = self.required_text(payload, "phone", "Phone")
        email = self.required_text(payload, "email", "Email")
        if guest_id in self.guests:
            raise RequestError("That guest ID is already in use.")
        if not valid_phone(phone):
            raise RequestError("Enter a phone number with 7–15 digits.")
        if not valid_email(email):
            raise RequestError("Enter a valid email address.")
        guest = Guest(guest_id, name, phone, email)
        self.guests[guest_id] = guest
        self.save()
        return {
            "guest_id": guest.guest_id,
            "full_name": guest.full_name,
            "phone": guest.phone,
            "email": guest.email,
        }

    def create_booking(self, payload):
        booking_id = self.required_text(payload, "booking_id", "Booking ID")
        guest_id = self.required_text(payload, "guest_id", "Guest")
        room_number = self.required_text(payload, "room_number", "Room")
        check_in_text = self.required_text(payload, "check_in", "Check-in date")
        if booking_id in self.bookings:
            raise RequestError("That booking ID is already in use.")
        if guest_id not in self.guests:
            raise RequestError("Choose a registered guest.")
        room = self.rooms.get(room_number)
        if room is None:
            raise RequestError("Choose a room that exists.")
        if room.status != Room.AVAILABLE:
            raise RequestError("That room is not currently available.")
        check_in = parse_date(check_in_text)
        if check_in is None:
            raise RequestError("Enter a valid check-in date.")
        if check_in < date.today():
            raise RequestError("Check-in date cannot be in the past.")
        raw_nights = payload.get("nights")
        if isinstance(raw_nights, bool) or not re.fullmatch(r"[0-9]+", str(raw_nights)):
            raise RequestError("Enter a valid number of nights.")
        nights = int(raw_nights)
        if nights < 1 or nights > 365:
            raise RequestError("A stay must be between 1 and 365 nights.")
        check_out = check_in + timedelta(days=nights)
        for booking in self.bookings.values():
            if booking.room_number != room_number or booking.status != Booking.ACTIVE:
                continue
            if check_in < booking.check_out_date() and check_out > booking.check_in:
                raise RequestError("Those dates overlap an existing booking.")
        booking = Booking(booking_id, guest_id, room_number, check_in, nights)
        self.bookings[booking_id] = booking
        room.status = Room.RESERVED
        self.save()
        return self.booking_dict(booking)

    def update_booking(self, booking_id, action, payload):
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise RequestError("Booking not found.", 404)
        room = self.rooms.get(booking.room_number)
        if booking.status != Booking.ACTIVE:
            raise RequestError("Only active bookings can be updated.")
        if action == "check-in":
            if room is None or room.status != Room.RESERVED:
                raise RequestError("This booking's room is not reserved.")
            room.status = Room.OCCUPIED
        elif action == "check-out":
            if room is None or room.status != Room.OCCUPIED:
                raise RequestError("Check the guest in before checking out.")
            try:
                service_fee = float(payload.get("service_fee", 0))
            except (TypeError, ValueError):
                raise RequestError("Enter a valid service fee.")
            if not math.isfinite(service_fee) or service_fee < 0:
                raise RequestError("Service fee must be a non-negative amount.")
            booking.service_fee = service_fee
            booking.total_paid = room.calculate_cost(booking.nights) + service_fee
            booking.status = Booking.COMPLETED
            room.status = Room.AVAILABLE
        elif action == "cancel":
            booking.status = Booking.CANCELLED
            if room:
                room.status = Room.AVAILABLE
        else:
            raise RequestError("Unknown booking action.", 404)
        self.save()
        return self.booking_dict(booking)

    @staticmethod
    def required_text(payload, key, label):
        value = payload.get(key)
        if not isinstance(value, str) or not value.strip():
            raise RequestError(f"{label} is required.")
        return value.strip()


HOTEL = HotelData()


class HotelRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/state":
            self.respond_json(200, self.with_lock(HOTEL.state))
            return
        assets = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
        }
        asset = assets.get(path)
        if asset is None:
            self.respond_json(404, {"error": "Not found."})
            return
        filename, content_type = asset
        try:
            with open(os.path.join(WEB_ROOT, filename), "rb") as asset_file:
                body = asset_file.read()
        except OSError:
            self.respond_json(500, {"error": "Website assets could not be loaded."})
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        path = unquote(urlparse(self.path).path)
        try:
            payload = self.read_payload()
            with LOCK:
                if path == "/api/guests":
                    result = HOTEL.create_guest(payload)
                    status = 201
                elif path == "/api/bookings":
                    result = HOTEL.create_booking(payload)
                    status = 201
                else:
                    match = re.fullmatch(
                        r"/api/bookings/([^/]+)/(check-in|check-out|cancel)", path
                    )
                    if not match:
                        raise RequestError("Not found.", 404)
                    result = HOTEL.update_booking(match.group(1), match.group(2), payload)
                    status = 200
            self.respond_json(status, result)
        except RequestError as error:
            self.respond_json(error.status, {"error": str(error)})
        except (OSError, json.JSONDecodeError) as error:
            self.log_error("Unable to process request: %s", error)
            self.respond_json(500, {"error": "The request could not be saved."})

    def read_payload(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise RequestError("Invalid request body.")
        if length < 1 or length > 65536:
            raise RequestError("Request body must be between 1 byte and 64 KB.")
        try:
            payload = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise RequestError("Request body must contain valid JSON.")
        if not isinstance(payload, dict):
            raise RequestError("Request body must be a JSON object.")
        return payload

    def respond_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    @staticmethod
    def with_lock(callback):
        with LOCK:
            return callback()

    def log_message(self, format_string, *args):
        print("%s - %s" % (self.address_string(), format_string % args))


def main():
    host = "127.0.0.1"
    port = int(os.environ.get("HOTEL_PORT", "8000"))
    server = HTTPServer((host, port), HotelRequestHandler)
    print(f"Hotel website is live at http://{host}:{port}")
    print("This server is local-only; keep it running while using the website.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping hotel website.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
