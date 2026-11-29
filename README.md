# Hotel Booking Management System — README

## How to Run the Application

### Requirements
- Python 3.10 or higher
- No external libraries required (uses only the Python standard library)
- Visual Studio Code (recommended IDE)

### Setup Steps

1. **Download / clone the project folder** to your local machine.
2. Open a terminal or Command Prompt.
3. Navigate into the project folder:
   ```
   cd path\to\hotel_system
   ```
4. Run the application:
   ```
   python hotel_booking_system.py
   ```
5. The main menu will appear in the console. Use the numbered options to navigate.

### Data Files

| File | Purpose |
|------|---------|
| `hotel_data.json` | Persistent storage for all guests, rooms, bookings and payment records. Created automatically when you choose **Save Data** (option 11). |

- If `hotel_data.json` does not exist the system starts with the default room inventory (8 rooms) and an empty guest/booking list.
- The data file is plain JSON and can be opened in any text editor.
- **Do not** use a database — the assignment specification prohibits it.

### Project Structure

```
hotel_system/
│
├── hotel_booking_system.py   ← Main application (single file)
└── hotel_data.json           ← Created on first save (do not delete while running)
```

### Quick-Start Workflow

1. Start the application.
2. Select **1 — Register Guest** and enter guest details.
3. Select **6 — View Room Status** to see available rooms.
4. Select **3 — Create Booking** (you will need a guest ID and room number).
5. Select **4 — Check In Guest** using the booking ID.
6. Select **5 — Check Out and Pay** when the stay is finished.
7. Select **8 — Reports** to view system analytics.
8. Select **11 — Save Data** before exiting to persist all changes.

### Notes
- All inputs are validated. Invalid values display a clear message and re-prompt.
- Dates must be entered in YYYY-MM-DD format (e.g. 2026-12-25).
- Phone numbers: 7–15 digits, optional leading '+'.
- Email addresses: standard format (user@domain.com).
