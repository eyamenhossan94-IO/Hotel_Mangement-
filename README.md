# Hotel Booking Management System

## Run the Web App

The project includes a responsive browser-based hotel dashboard. It uses Python's
standard library and the existing `hotel_data.json` file; no packages or database
are required.

Python 3.10 or later is required.

1. Open a terminal in the project folder.
2. Start the local web server:
   ```
   python hotel_web.py
   ```
3. Open **http://127.0.0.1:8000** in your browser. Keep the terminal open while
   using the website; press **Ctrl+C** to stop it.

The web server binds to your own computer only. To publish the site to the
internet, deploy it through a hosting provider and configure production hosting,
HTTPS, and access controls first.

The web dashboard supports guest registration, room availability, booking
creation, check-in, check-out, cancellations, and summary reports. Changes are
saved to `hotel_data.json`, which is shared with the console application.

## Run the Console App

The original command-line application remains available:
   ```
   python hotel_booking_system.py
   ```

### Data Files

| File | Purpose |
|------|---------|
| `hotel_data.json` | Persistent storage for all guests, rooms, bookings and payment records. Updated automatically when changes are made. |

- If `hotel_data.json` does not exist the system starts with the default room inventory (8 rooms) and an empty guest/booking list.
- The data file is plain JSON and can be opened in any text editor.
- **Do not** use a database — the assignment specification prohibits it.

### Project Structure

```
hotel_system/
│
├── hotel_booking_system.py   ← Main application (single file)
├── hotel_web.py              ← Local web server and booking API
├── web/                      ← Website interface and styling
└── hotel_data.json           ← Shared guest, room and booking data
```

### Quick-Start Workflow

1. Start the web app with `python hotel_web.py`.
2. Select **Guests → Add guest** and enter guest details.
3. Use the **Rooms** page to see current availability.
4. Choose **New booking** and enter the guest, room, check-in date, and nights.
5. Use the booking actions to check guests in/out or cancel a booking.
6. Visit **Reports** for revenue and booking summaries.

### Notes
- Inputs are validated. Invalid values display a clear message in the website.
- Dates must be entered in YYYY-MM-DD format (e.g. 2026-12-25).
- Phone numbers: 7–15 digits, optional leading '+'.
- Email addresses: standard format (user@domain.com).
