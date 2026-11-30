# =============================================================================
#  Hotel Booking Management System
#  ITAP1001 Software Development Fundamentals - Assessment Item 3
#  Victorian Institute of Technology
# =============================================================================
#
#  Description:
#      A console-based Python application that manages hotel operations
#      including guests, rooms, bookings, check-in, check-out,
#      fee calculation, payments and reports.
#
#  Usage:
#      Run this file with Python 3.10+:
#          python hotel_booking_system.py
#
#  Data Files:
#      hotel_data.json  - persistent storage for guests, rooms, bookings
#                         and payment records. Created automatically on
#                         first save. If the file is missing the program
#                         starts with an empty dataset.
# =============================================================================

import json
import os
import re
from datetime import datetime, date


# ---------------------------------------------------------------------------
# Helper / utility functions
# ---------------------------------------------------------------------------

def clear_line():
    """Print a horizontal divider for readability."""
    print("-" * 60)


def format_money(amount, currency="BDT"):
    """Format a monetary amount with its stored currency."""
    return f"{currency} {amount:,.2f}"


def banner(text):
    """Print a prominent section banner."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)


def pause():
    """Wait for the user to press Enter before continuing."""
    input("\nPress Enter to continue...")


def get_positive_int(prompt):
    """
    Repeatedly ask for input until the user enters a positive integer.
    Returns the validated integer.
    """
    while True:
        raw = input(prompt).strip()
        if raw.isdigit() and int(raw) > 0:
            return int(raw)
        print("  [!] Please enter a positive whole number.")


def get_non_empty(prompt):
    """Return a non-empty, stripped string from the user."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("  [!] This field cannot be blank.")


def valid_email(email):
    """Basic check: contains '@' and at least one '.' after '@'."""
    pattern = r'^[^@\s]+@[^@\s]+\.[^@\s]+$'
    return re.match(pattern, email) is not None


def valid_phone(phone):
    """Accept 7-15 digit phone numbers, with optional leading '+'."""
    pattern = r'^\+?[0-9]{7,15}$'
    return re.match(pattern, phone) is not None


def parse_date(text):
    """
    Parse a date string in YYYY-MM-DD format.
    Returns a date object or None if parsing fails.
    """
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Domain classes
# ---------------------------------------------------------------------------

class Guest:
    """
    Represents a hotel guest.

    Attributes (private):
        __guest_id   : unique string identifier
        __full_name  : guest's full name
        __phone      : contact phone number
        __email      : contact email address
    """

    def __init__(self, guest_id, full_name, phone, email):
        self.__guest_id = guest_id
        self.__full_name = full_name
        self.__phone = phone
        self.__email = email

    # --- Getters ---
    @property
    def guest_id(self):
        return self.__guest_id

    @property
    def full_name(self):
        return self.__full_name

    @property
    def phone(self):
        return self.__phone

    @property
    def email(self):
        return self.__email

    # --- Setters (controlled access) ---
    @full_name.setter
    def full_name(self, value):
        if value.strip():
            self.__full_name = value.strip()

    @phone.setter
    def phone(self, value):
        if valid_phone(value):
            self.__phone = value

    @email.setter
    def email(self, value):
        if valid_email(value):
            self.__email = value

    def display(self):
        """Print guest details in a formatted block."""
        print(f"  Guest ID   : {self.__guest_id}")
        print(f"  Full Name  : {self.__full_name}")
        print(f"  Phone      : {self.__phone}")
        print(f"  Email      : {self.__email}")

    def to_dict(self):
        """Serialise to a plain dictionary for JSON storage."""
        return {
            "guest_id": self.__guest_id,
            "full_name": self.__full_name,
            "phone": self.__phone,
            "email": self.__email
        }

    @classmethod
    def from_dict(cls, data):
        """Reconstruct a Guest from a dictionary (loaded from JSON)."""
        return cls(
            data["guest_id"],
            data["full_name"],
            data["phone"],
            data["email"]
        )


# ---------------------------------------------------------------------------

class Room:
    """
    Base class for all room types.

    Attributes (protected):
        _room_number : unique room identifier (e.g. '101')
        _room_type   : descriptive type label
        _nightly_rate: base rate per night (BDT)
        _status      : 'Available', 'Reserved' or 'Occupied'
    """

    AVAILABLE = "Available"
    RESERVED  = "Reserved"
    OCCUPIED  = "Occupied"

    def __init__(self, room_number, room_type, nightly_rate):
        self._room_number  = room_number
        self._room_type    = room_type
        self._nightly_rate = nightly_rate
        self._status       = Room.AVAILABLE

    # --- Getters ---
    @property
    def room_number(self):
        return self._room_number

    @property
    def room_type(self):
        return self._room_type

    @property
    def nightly_rate(self):
        return self._nightly_rate

    @property
    def status(self):
        return self._status

    # --- Setter ---
    @status.setter
    def status(self, value):
        allowed = {Room.AVAILABLE, Room.RESERVED, Room.OCCUPIED}
        if value in allowed:
            self._status = value
        else:
            raise ValueError(f"Invalid status: {value}")

    def calculate_cost(self, nights):
        """
        Calculate accommodation charge for a given number of nights.
        Overridden in subclasses to demonstrate polymorphism.
        """
        return self._nightly_rate * nights

    def display(self):
        """Print a one-line room summary."""
        print(f"  Room {self._room_number:<6} | {self._room_type:<16} | "
              f"{format_money(self._nightly_rate):<14}/night | Status: {self._status}")

    def to_dict(self):
        """Serialise to dictionary."""
        return {
            "room_number": self._room_number,
            "room_type": self._room_type,
            "nightly_rate": self._nightly_rate,
            "status": self._status
        }

    @classmethod
    def from_dict(cls, data):
        """
        Reconstruct the correct subclass from a dictionary.
        Looks at 'room_type' to decide which subclass to create.
        """
        rtype = data["room_type"]
        if rtype == "Standard Room":
            obj = StandardRoom(data["room_number"])
        elif rtype == "Deluxe Room":
            obj = DeluxeRoom(data["room_number"])
        elif rtype == "Suite":
            obj = Suite(data["room_number"])
        elif rtype == "Family Room":
            obj = FamilyRoom(data["room_number"])
        elif rtype == "Executive Suite":
            obj = ExecutiveSuite(data["room_number"])
        else:
            obj = cls(data["room_number"], rtype, data["nightly_rate"])
        obj._status = data["status"]
        return obj


class StandardRoom(Room):
    """Standard Room — BDT 3,500 per night."""

    RATE = 3500.0

    def __init__(self, room_number):
        super().__init__(room_number, "Standard Room", StandardRoom.RATE)

    def calculate_cost(self, nights):
        """Override: Standard room rate × nights."""
        return StandardRoom.RATE * nights


class DeluxeRoom(Room):
    """Deluxe Room — BDT 5,500 per night."""

    RATE = 5500.0

    def __init__(self, room_number):
        super().__init__(room_number, "Deluxe Room", DeluxeRoom.RATE)

    def calculate_cost(self, nights):
        """Override: Deluxe room rate × nights."""
        return DeluxeRoom.RATE * nights


class Suite(Room):
    """Suite — BDT 8,500 per night."""

    RATE = 8500.0

    def __init__(self, room_number):
        super().__init__(room_number, "Suite", Suite.RATE)

    def calculate_cost(self, nights):
        """Override: Suite rate × nights."""
        return Suite.RATE * nights


class FamilyRoom(Room):
    """Family Room — BDT 7,500 per night."""

    RATE = 7500.0

    def __init__(self, room_number):
        super().__init__(room_number, "Family Room", FamilyRoom.RATE)

    def calculate_cost(self, nights):
        return FamilyRoom.RATE * nights


class ExecutiveSuite(Room):
    """Executive Suite — BDT 12,000 per night."""

    RATE = 12000.0

    def __init__(self, room_number):
        super().__init__(room_number, "Executive Suite", ExecutiveSuite.RATE)

    def calculate_cost(self, nights):
        return ExecutiveSuite.RATE * nights


# ---------------------------------------------------------------------------

class Booking:
    """
    Represents a guest's room booking.

    Status values: 'Active', 'Completed', 'Cancelled'

    Attributes (private):
        __booking_id  : unique booking identifier
        __guest_id    : references a Guest
        __room_number : references a Room
        __check_in    : check-in date (date object, stored as ISO string)
        __nights      : number of nights (positive integer)
        __guests      : number of guests
        __billing     : optional itemised website reservation bill
        __status      : booking lifecycle status
        __service_fee : optional service charge added at checkout
        __total_paid  : total amount paid (set at checkout)
    """

    ACTIVE    = "Active"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

    def __init__(self, booking_id, guest_id, room_number, check_in, nights,
                 guests=1, billing=None, currency="BDT"):
        self.__booking_id  = booking_id
        self.__guest_id    = guest_id
        self.__room_number = room_number
        # Accept both date objects and ISO strings
        self.__check_in    = check_in if isinstance(check_in, date) else parse_date(check_in)
        self.__nights      = nights
        self.__guests      = guests
        self.__billing     = billing
        self.__currency    = currency
        self.__status      = Booking.ACTIVE
        self.__service_fee = 0.0
        self.__total_paid  = 0.0

    # --- Getters ---
    @property
    def booking_id(self):
        return self.__booking_id

    @property
    def guest_id(self):
        return self.__guest_id

    @property
    def room_number(self):
        return self.__room_number

    @property
    def check_in(self):
        return self.__check_in

    @property
    def nights(self):
        return self.__nights

    @property
    def guests(self):
        return self.__guests

    @property
    def billing(self):
        return self.__billing

    @property
    def currency(self):
        return self.__currency

    @property
    def status(self):
        return self.__status

    @property
    def service_fee(self):
        return self.__service_fee

    @property
    def total_paid(self):
        return self.__total_paid

    # --- Setters ---
    @status.setter
    def status(self, value):
        allowed = {Booking.ACTIVE, Booking.COMPLETED, Booking.CANCELLED}
        if value in allowed:
            self.__status = value

    @service_fee.setter
    def service_fee(self, value):
        if value >= 0:
            self.__service_fee = value

    @total_paid.setter
    def total_paid(self, value):
        if value >= 0:
            self.__total_paid = value

    def check_out_date(self):
        """Calculate the checkout date from check-in + nights."""
        from datetime import timedelta
        return self.__check_in + timedelta(days=self.__nights)

    def display(self):
        """Print booking summary."""
        print(f"  Booking ID   : {self.__booking_id}")
        print(f"  Guest ID     : {self.__guest_id}")
        print(f"  Room         : {self.__room_number}")
        print(f"  Check-in     : {self.__check_in}")
        print(f"  Nights       : {self.__nights}")
        print(f"  Check-out    : {self.check_out_date()}")
        print(f"  Status       : {self.__status}")
        if self.__status == Booking.COMPLETED:
            print(f"  Service Fee  : {format_money(self.__service_fee, self.__currency)}")
            print(f"  Total Paid   : {format_money(self.__total_paid, self.__currency)}")

    def to_dict(self):
        """Serialise to dictionary."""
        data = {
            "booking_id":  self.__booking_id,
            "guest_id":    self.__guest_id,
            "room_number": self.__room_number,
            "check_in":    self.__check_in.isoformat(),
            "nights":      self.__nights,
            "guests":      self.__guests,
            "currency":    self.__currency,
            "status":      self.__status,
            "service_fee": self.__service_fee,
            "total_paid":  self.__total_paid
        }
        if self.__billing is not None:
            data["billing"] = self.__billing
        return data

    @classmethod
    def from_dict(cls, data):
        """Reconstruct a Booking from dictionary."""
        obj = cls(
            data["booking_id"],
            data["guest_id"],
            data["room_number"],
            parse_date(data["check_in"]),
            data["nights"],
            data.get("guests", 1),
            data.get("billing"),
            data.get("currency", "AUD")
        )
        obj.__dict__["_Booking__status"]      = data["status"]
        obj.__dict__["_Booking__service_fee"] = data.get("service_fee", 0.0)
        obj.__dict__["_Booking__total_paid"]  = data.get("total_paid", 0.0)
        return obj


# ---------------------------------------------------------------------------
# Controller / manager class
# ---------------------------------------------------------------------------

class HotelSystem:
    """
    Main controller for the Hotel Booking Management System.

    Manages collections of guests, rooms and bookings. Also handles
    all file-persistence operations and report generation.
    """

    DATA_FILE = "hotel_data.json"

    def __init__(self):
        self.__guests   = {}   # guest_id  -> Guest
        self.__rooms    = {}   # room_number -> Room
        self.__bookings = {}   # booking_id -> Booking
        self.__seed_rooms()   # Populate default room inventory

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def __seed_rooms(self):
        """
        Initialise a fixed set of hotel rooms when the system starts.
        These defaults are overwritten if saved data is loaded.
        """
        defaults = [
            StandardRoom("101"), StandardRoom("102"), StandardRoom("103"), StandardRoom("104"),
            DeluxeRoom("201"),   DeluxeRoom("202"),   DeluxeRoom("203"),
            Suite("301"),        Suite("302"),
            FamilyRoom("401"),   FamilyRoom("402"),
            ExecutiveSuite("501"), ExecutiveSuite("502")
        ]
        for room in defaults:
            self.__rooms[room.room_number] = room

    def __find_guest(self, guest_id):
        """Return Guest or None."""
        return self.__guests.get(guest_id.strip())

    def __find_room(self, room_number):
        """Return Room or None."""
        return self.__rooms.get(room_number.strip())

    def __find_booking(self, booking_id):
        """Return Booking or None."""
        return self.__bookings.get(booking_id.strip())

    def __has_overlap(self, room_number, new_check_in, new_nights):
        """
        Check whether a new booking would overlap with any existing
        Active or Reserved booking for the same room.
        """
        from datetime import timedelta
        new_out = new_check_in + __import__('datetime').timedelta(days=new_nights)
        for b in self.__bookings.values():
            if b.room_number != room_number:
                continue
            if b.status not in (Booking.ACTIVE,):
                continue
            existing_out = b.check_out_date()
            # Overlap if intervals [check_in, check_out) intersect
            if new_check_in < existing_out and new_out > b.check_in:
                return True
        return False

    # ------------------------------------------------------------------
    # 1. Guest management
    # ------------------------------------------------------------------

    def register_guest(self):
        """Prompt the operator to register a new guest."""
        banner("Register New Guest")
        guest_id = get_non_empty("  Guest ID     : ")

        if self.__find_guest(guest_id):
            print(f"  [!] Guest ID '{guest_id}' already exists. Registration cancelled.")
            pause()
            return

        full_name = get_non_empty("  Full Name    : ")

        # Phone validation
        while True:
            phone = get_non_empty("  Phone        : ")
            if valid_phone(phone):
                break
            print("  [!] Invalid phone number. Use 7-15 digits, optional leading '+'.")

        # Email validation
        while True:
            email = get_non_empty("  Email        : ")
            if valid_email(email):
                break
            print("  [!] Invalid email address. Expected format: user@domain.com")

        guest = Guest(guest_id, full_name, phone, email)
        self.__guests[guest_id] = guest
        print(f"\n  [OK] Guest '{full_name}' registered successfully.")
        pause()

    def search_guest(self):
        """Display details for a guest searched by ID."""
        banner("Search Guest")
        guest_id = get_non_empty("  Enter Guest ID to search: ")
        guest = self.__find_guest(guest_id)
        if guest:
            clear_line()
            guest.display()
        else:
            print(f"  [!] No guest found with ID '{guest_id}'.")
        pause()

    # ------------------------------------------------------------------
    # 2. Room management
    # ------------------------------------------------------------------

    def add_room(self):
        """
        Allow the operator to add a new room to the system.
        Rooms already seeded can also be added here if needed.
        """
        banner("Add Room")
        room_number = get_non_empty("  Room Number  : ")

        if self.__find_room(room_number):
            print(f"  [!] Room '{room_number}' already exists.")
            pause()
            return

        print("  Room Types:")
        print("    1 - Standard Room  (BDT 3,500/night)")
        print("    2 - Deluxe Room    (BDT 5,500/night)")
        print("    3 - Suite          (BDT 8,500/night)")
        print("    4 - Family Room    (BDT 7,500/night)")
        print("    5 - Executive Suite (BDT 12,000/night)")
        while True:
            choice = input("  Select type (1/2/3/4/5): ").strip()
            if choice == "1":
                room = StandardRoom(room_number)
                break
            elif choice == "2":
                room = DeluxeRoom(room_number)
                break
            elif choice == "3":
                room = Suite(room_number)
                break
            elif choice == "4":
                room = FamilyRoom(room_number)
                break
            elif choice == "5":
                room = ExecutiveSuite(room_number)
                break
            else:
                print("  [!] Please enter a number from 1 to 5.")

        self.__rooms[room_number] = room
        print(f"\n  [OK] Room {room_number} ({room.room_type}) added.")
        pause()

    def view_room_status(self):
        """Display the current status of every room."""
        banner("Room Status")
        if not self.__rooms:
            print("  No rooms in the system.")
            pause()
            return
        # Group by status for clarity
        for status_label in [Room.AVAILABLE, Room.RESERVED, Room.OCCUPIED]:
            group = [r for r in self.__rooms.values() if r.status == status_label]
            if group:
                print(f"\n  -- {status_label} --")
                for room in sorted(group, key=lambda r: r.room_number):
                    room.display()
        pause()

    # ------------------------------------------------------------------
    # 3. Booking management
    # ------------------------------------------------------------------

    def create_booking(self):
        """Create a new booking after validating guest, room and dates."""
        banner("Create Booking")
        booking_id = get_non_empty("  Booking ID   : ")

        if self.__find_booking(booking_id):
            print(f"  [!] Booking ID '{booking_id}' already exists.")
            pause()
            return

        guest_id = get_non_empty("  Guest ID     : ")
        if not self.__find_guest(guest_id):
            print(f"  [!] Guest '{guest_id}' not found. Register the guest first.")
            pause()
            return

        room_number = get_non_empty("  Room Number  : ")
        room = self.__find_room(room_number)
        if not room:
            print(f"  [!] Room '{room_number}' not found.")
            pause()
            return

        if room.status != Room.AVAILABLE:
            print(f"  [!] Room {room_number} is currently {room.status} and cannot be booked.")
            pause()
            return

        # Check-in date
        while True:
            date_str = get_non_empty("  Check-in Date (YYYY-MM-DD): ")
            check_in = parse_date(date_str)
            if check_in:
                if check_in < date.today():
                    print("  [!] Check-in date cannot be in the past.")
                else:
                    break
            else:
                print("  [!] Invalid date format. Please use YYYY-MM-DD.")

        nights = get_positive_int("  Number of Nights  : ")

        # Overlap check
        if self.__has_overlap(room_number, check_in, nights):
            print(f"  [!] The booking overlaps with an existing booking for Room {room_number}.")
            pause()
            return

        booking = Booking(booking_id, guest_id, room_number, check_in, nights)
        self.__bookings[booking_id] = booking
        room.status = Room.RESERVED

        estimated = room.calculate_cost(nights)
        print(f"\n  [OK] Booking {booking_id} created.")
        print(f"       Estimated accommodation cost: {format_money(estimated)}")
        pause()

    def cancel_booking(self):
        """Cancel an active booking and release the room."""
        banner("Cancel Booking")
        booking_id = get_non_empty("  Booking ID to cancel: ")
        booking = self.__find_booking(booking_id)
        if not booking:
            print(f"  [!] Booking '{booking_id}' not found.")
            pause()
            return

        if booking.status != Booking.ACTIVE:
            print(f"  [!] Cannot cancel a booking with status '{booking.status}'.")
            pause()
            return

        confirm = input(f"  Confirm cancellation of booking {booking_id}? (yes/no): ").strip().lower()
        if confirm != "yes":
            print("  Cancellation aborted.")
            pause()
            return

        booking.status = Booking.CANCELLED
        room = self.__find_room(booking.room_number)
        if room:
            room.status = Room.AVAILABLE
        print(f"  [OK] Booking {booking_id} cancelled. Room {booking.room_number} is now Available.")
        pause()

    def search_booking(self):
        """Display booking details by booking ID."""
        banner("Search Booking")
        booking_id = get_non_empty("  Enter Booking ID: ")
        booking = self.__find_booking(booking_id)
        if booking:
            clear_line()
            booking.display()
            # Also show guest name for convenience
            guest = self.__find_guest(booking.guest_id)
            if guest:
                print(f"  Guest Name   : {guest.full_name}")
        else:
            print(f"  [!] No booking found with ID '{booking_id}'.")
        pause()

    # ------------------------------------------------------------------
    # 4. Check-in and check-out
    # ------------------------------------------------------------------

    def check_in_guest(self):
        """
        Process a guest check-in.
        Room status changes from Reserved to Occupied.
        """
        banner("Check In Guest")
        booking_id = get_non_empty("  Booking ID: ")
        booking = self.__find_booking(booking_id)
        if not booking:
            print(f"  [!] Booking '{booking_id}' not found.")
            pause()
            return

        if booking.status != Booking.ACTIVE:
            print(f"  [!] Cannot check in — booking status is '{booking.status}'.")
            pause()
            return

        room = self.__find_room(booking.room_number)
        if not room or room.status != Room.RESERVED:
            print("  [!] The room for this booking is not in Reserved status.")
            pause()
            return

        room.status = Room.OCCUPIED
        guest = self.__find_guest(booking.guest_id)
        name = guest.full_name if guest else booking.guest_id
        print(f"\n  [OK] Guest '{name}' has checked into Room {booking.room_number}.")
        print(f"       Check-out expected on: {booking.check_out_date()}")
        pause()

    def check_out_and_pay(self):
        """
        Process check-out for an occupied room.
        Calculates accommodation charge using polymorphic calculate_cost(),
        optionally adds a service fee, then marks the booking as Completed.
        """
        banner("Check Out and Pay")
        booking_id = get_non_empty("  Booking ID: ")
        booking = self.__find_booking(booking_id)
        if not booking:
            print(f"  [!] Booking '{booking_id}' not found.")
            pause()
            return

        if booking.status != Booking.ACTIVE:
            print(f"  [!] Cannot check out — booking status is '{booking.status}'.")
            pause()
            return

        room = self.__find_room(booking.room_number)
        if not room or room.status != Room.OCCUPIED:
            print("  [!] The room is not currently Occupied. Check-in must occur first.")
            pause()
            return

        # Polymorphic fee calculation — each Room subclass overrides this
        accommodation = room.calculate_cost(booking.nights)
        billing = booking.billing
        currency = booking.currency
        if isinstance(billing, dict):
            accommodation = float(billing.get("total", accommodation))
            currency = billing.get("currency", currency)
            print("\n  Reservation bill:")
            for item in billing.get("items", []):
                print(f"    {item['name']:<28} {format_money(item['amount'], currency)}")
            print(f"  Room and selected extras : {format_money(accommodation, currency)}")

        # Optional service charge
        if not isinstance(billing, dict):
            print(f"\n  Accommodation charge : {format_money(accommodation, currency)}")
        print("  Optional service fee (breakfast, parking, etc.).")
        while True:
            fee_input = input(f"  Enter service fee amount in {currency} (0 for none): ").strip()
            try:
                service_fee = float(fee_input)
                if service_fee < 0:
                    print("  [!] Service fee cannot be negative.")
                else:
                    break
            except ValueError:
                print("  [!] Please enter a valid BDT amount.")

        total = accommodation + service_fee
        clear_line()
        print(f"  Accommodation : {format_money(accommodation, currency)}")
        print(f"  Service Fee   : {format_money(service_fee, currency)}")
        print(f"  TOTAL DUE     : {format_money(total, currency)}")
        clear_line()

        confirm = input("  Confirm payment? (yes/no): ").strip().lower()
        if confirm != "yes":
            print("  Payment not confirmed. Check-out cancelled.")
            pause()
            return

        booking.service_fee = service_fee
        booking.total_paid  = total
        if isinstance(billing, dict):
            billing["checkout_service_fee"] = service_fee
            billing["final_total"] = total
            billing["payment_status"] = "Paid"
        booking.status      = Booking.COMPLETED
        room.status         = Room.AVAILABLE

        guest = self.__find_guest(booking.guest_id)
        name = guest.full_name if guest else booking.guest_id
        print(f"\n  [OK] Check-out complete for '{name}'.")
        print(f"       Total paid: {format_money(total, currency)}. Room {room.room_number} is now Available.")
        pause()

    # ------------------------------------------------------------------
    # 5. Reports
    # ------------------------------------------------------------------

    def report_current_guests(self):
        """7.1 Current Guests Report."""
        banner("Report — Current Guests")
        active_bookings = [b for b in self.__bookings.values()
                           if b.status == Booking.ACTIVE]
        if not active_bookings:
            print("  No guests currently checked in or with active bookings.")
            pause()
            return
        print(f"  {'Booking ID':<14} {'Guest Name':<22} {'Room':<8} "
              f"{'Check-in':<12} {'Status'}")
        clear_line()
        for b in sorted(active_bookings, key=lambda x: x.check_in):
            guest = self.__find_guest(b.guest_id)
            name = guest.full_name if guest else b.guest_id
            room = self.__find_room(b.room_number)
            room_status = room.status if room else "?"
            print(f"  {b.booking_id:<14} {name:<22} {b.room_number:<8} "
                  f"{str(b.check_in):<12} {room_status}")
        pause()

    def report_room_availability(self):
        """7.2 Room Availability Report."""
        banner("Report — Room Availability")
        for status_label in [Room.AVAILABLE, Room.RESERVED, Room.OCCUPIED]:
            group = [r for r in self.__rooms.values() if r.status == status_label]
            count = len(group)
            print(f"\n  {status_label} ({count})")
            clear_line()
            for room in sorted(group, key=lambda r: r.room_number):
                room.display()
        pause()

    def report_revenue_summary(self):
        """7.3 Revenue Summary."""
        banner("Report — Revenue Summary")
        completed = [b for b in self.__bookings.values()
                     if b.status == Booking.COMPLETED]
        print(f"  Completed bookings : {len(completed)}")
        totals_by_currency = {}
        for booking in completed:
            totals_by_currency[booking.currency] = (
                totals_by_currency.get(booking.currency, 0) + booking.total_paid
            )
        for currency, total in sorted(totals_by_currency.items()):
            print(f"  Total revenue ({currency}) : {format_money(total, currency)}")
        if completed:
            clear_line()
            print(f"  {'Booking ID':<14} {'Room':<8} {'Nights':<8} {'Total Paid'}")
            for b in completed:
                print(f"  {b.booking_id:<14} {b.room_number:<8} "
                      f"{b.nights:<8} {format_money(b.total_paid)}")
        pause()

    def report_booking_summary(self):
        """7.4 Booking Summary."""
        banner("Report — Booking Summary")
        active    = [b for b in self.__bookings.values() if b.status == Booking.ACTIVE]
        completed = [b for b in self.__bookings.values() if b.status == Booking.COMPLETED]
        cancelled = [b for b in self.__bookings.values() if b.status == Booking.CANCELLED]
        print(f"  Total bookings  : {len(self.__bookings)}")
        print(f"  Active          : {len(active)}")
        print(f"  Completed       : {len(completed)}")
        print(f"  Cancelled       : {len(cancelled)}")
        pause()

    def report_room_type_statistics(self):
        """7.5 Room Type Statistics."""
        banner("Report — Room Type Statistics")
        counts = {
            "Standard Room": 0,
            "Deluxe Room": 0,
            "Suite": 0,
            "Family Room": 0,
            "Executive Suite": 0,
        }
        for b in self.__bookings.values():
            room = self.__find_room(b.room_number)
            if room and room.room_type in counts:
                counts[room.room_type] += 1
        total = sum(counts.values())
        print(f"  {'Room Type':<16} {'Bookings':>10}  {'Share':>8}")
        clear_line()
        for rtype, cnt in counts.items():
            share = (cnt / total * 100) if total > 0 else 0
            print(f"  {rtype:<16} {cnt:>10}  {share:>7.1f}%")
        print(f"  {'TOTAL':<16} {total:>10}")
        pause()

    def reports_menu(self):
        """Sub-menu for all report options."""
        while True:
            banner("Reports Menu")
            print("  1  Current Guests")
            print("  2  Room Availability")
            print("  3  Revenue Summary")
            print("  4  Booking Summary")
            print("  5  Room Type Statistics")
            print("  0  Back to Main Menu")
            choice = input("\n  Select report: ").strip()
            if   choice == "1": self.report_current_guests()
            elif choice == "2": self.report_room_availability()
            elif choice == "3": self.report_revenue_summary()
            elif choice == "4": self.report_booking_summary()
            elif choice == "5": self.report_room_type_statistics()
            elif choice == "0": break
            else:
                print("  [!] Invalid option. Please enter 0–5.")

    # ------------------------------------------------------------------
    # 6. Data persistence
    # ------------------------------------------------------------------

    def save_data(self):
        """Save all guests, rooms, bookings to hotel_data.json."""
        data = {
            "guests":   [g.to_dict() for g in self.__guests.values()],
            "rooms":    [r.to_dict() for r in self.__rooms.values()],
            "bookings": [b.to_dict() for b in self.__bookings.values()]
        }
        try:
            with open(HotelSystem.DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
            print(f"\n  [OK] Data saved to '{HotelSystem.DATA_FILE}'.")
        except OSError as e:
            print(f"  [!] Could not save data: {e}")
        pause()

    def load_data(self):
        """Load data from hotel_data.json, handling missing/empty files."""
        if not os.path.exists(HotelSystem.DATA_FILE):
            print(f"  [!] Data file '{HotelSystem.DATA_FILE}' not found. "
                  "Starting with an empty dataset.")
            pause()
            return

        try:
            with open(HotelSystem.DATA_FILE, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if not raw:
                print("  [!] Data file is empty. Starting with defaults.")
                pause()
                return
            data = json.loads(raw)

            # Reload guests
            self.__guests = {}
            for gd in data.get("guests", []):
                g = Guest.from_dict(gd)
                self.__guests[g.guest_id] = g

            # Reload rooms (overrides seeded defaults)
            self.__rooms = {}
            for rd in data.get("rooms", []):
                r = Room.from_dict(rd)
                self.__rooms[r.room_number] = r

            # Reload bookings
            self.__bookings = {}
            for bd in data.get("bookings", []):
                b = Booking.from_dict(bd)
                self.__bookings[b.booking_id] = b

            print(f"  [OK] Loaded {len(self.__guests)} guests, "
                  f"{len(self.__rooms)} rooms, "
                  f"{len(self.__bookings)} bookings from '{HotelSystem.DATA_FILE}'.")
        except (json.JSONDecodeError, KeyError) as e:
            print(f"  [!] Error reading data file: {e}. Using current data.")
        pause()

    # ------------------------------------------------------------------
    # 7. Main menu
    # ------------------------------------------------------------------

    def run(self):
        """Entry point — displays the main menu and dispatches actions."""
        print("\n" + "=" * 60)
        print("   WELCOME TO THE HOTEL BOOKING MANAGEMENT SYSTEM")
        print("=" * 60)

        while True:
            banner("Main Menu")
            print("   1   Register Guest")
            print("   2   Add Room")
            print("   3   Create Booking")
            print("   4   Check In Guest")
            print("   5   Check Out and Pay")
            print("   6   View Room Status")
            print("   7   Search Booking")
            print("   8   Search Guest")
            print("   9   Cancel Booking")
            print("  10   Reports")
            print("  11   Save Data")
            print("  12   Load Data")
            print("   0   Exit")
            clear_line()
            choice = input("  Enter your choice: ").strip()

            if   choice == "1":  self.register_guest()
            elif choice == "2":  self.add_room()
            elif choice == "3":  self.create_booking()
            elif choice == "4":  self.check_in_guest()
            elif choice == "5":  self.check_out_and_pay()
            elif choice == "6":  self.view_room_status()
            elif choice == "7":  self.search_booking()
            elif choice == "8":  self.search_guest()
            elif choice == "9":  self.cancel_booking()
            elif choice == "10": self.reports_menu()
            elif choice == "11": self.save_data()
            elif choice == "12": self.load_data()
            elif choice == "0":
                print("\n  Thank you for using the Hotel Booking Management System.")
                print("  Goodbye!\n")
                break
            else:
                print("  [!] Invalid choice. Please enter a number from the menu.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    system = HotelSystem()
    system.run()
