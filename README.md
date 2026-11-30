# Yeam Thirty One — Hotel Booking Management System

## Run the website

Requires Python 3.10 or later. No additional packages are needed.

1. Open a terminal in the project folder.
2. Start the website:

   ```powershell
   python hotel_web.py
   ```

3. Visit [http://localhost:8000](http://localhost:8000) in your browser.
4. Stop the website with **Ctrl+C** in the terminal.

The booking form checks room availability and saves reservations with an
itemised BDT bill to `hotel_data.json`. The site includes five room types,
sample restaurant dishes and prices, plus selectable pool, gym and crane
sky-dinner requests. Pool access is BDT 800 per guest for one visit, gym access
is BDT 500 per guest for one visit, and sky dinner is BDT 5,000 per person
(single BDT 5,000; couple BDT 10,000). Breakfast is BDT 450 per guest per night
and parking is BDT 300 per night.

Guests can edit check-in and check-out dates in the reservation form; the stay
summary shows both nights and calendar days. A successful reservation opens
its itemised booking slip. Room availability refreshes every five seconds for
the current date search, and the server checks availability again when a
reservation is submitted. The JSON-file inventory and availability are shared
by visitors using this running server; a multi-server public deployment needs
a shared database to keep inventory consistent.

Room and restaurant rates are editable sample prices and must be confirmed by
the hotel before publication. Guests can choose to pay by card or cash at the
property. This project does not collect card details or process online
payments. Sky dinner requests require hotel confirmation and suitable weather.
Existing bookings keep their recorded totals and legacy currency; new room
rates and reservations use BDT.

Reservations and enquiries: 01897677102, 01736154001 or yeam31@gmail.com.

Guests can create an account to sign in and submit one review. Account
credentials and reviews are stored in the local, Git-ignored
`hotel_web_data.json`; passwords are stored as salted PBKDF2 hashes. Browser
sessions are cleared when the website server stops.

The website lists the hotel location as Laksam, Cumilla, Bangladesh and includes
an automatically changing hero-photo slideshow and a static photo gallery. Its room-tour, room-service, restaurant and
chef photos are illustrative stock previews, not verified footage of this
property; replace them with Yeam Thirty One's own room, restaurant and
hospitality media before publishing. The website is intended for local
development, not public production; a public deployment needs HTTPS and a
production-ready payment provider.

## Run the console application

```powershell
python hotel_booking_system.py
```

The original hotel management menu remains available alongside the website.

## Project files

| File | Purpose |
|------|---------|
| `index.html`, `styles.css`, `app.js` | Responsive Yeam Thirty One hotel website |
| `hotel_web.py` | Website server, accounts, reviews, room availability and itemised reservations |
| `hotel_booking_system.py` | Console hotel-management application |
| `hotel_data.json` | Persistent guests, rooms and bookings; created when data is saved |
| `hotel_web_data.json` | Local website accounts and guest reviews; created on first use and Git-ignored |

The room inventory starts with thirteen rooms across five types if
`hotel_data.json` does not exist.
All application data is stored as JSON; no database or third-party Python
packages are required. The website's hotel photography and optional web fonts
plus the placeholder hotel film are loaded from external hosts.
