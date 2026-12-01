<div align="center">

<h1>YEAM THIRTY ONE</h1>
<h3>A boutique hotel booking &amp; management experience</h3>
<p><strong>A thoughtful digital stay for Laksam, Cumilla, Bangladesh.</strong></p>
<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-73538A?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python 3.10 or later">
  <img src="https://img.shields.io/badge/Frontend-HTML%20%2B%20CSS%20%2B%20JS-B7985E?style=for-the-badge" alt="HTML, CSS, and JavaScript">
  <img src="https://img.shields.io/badge/Backend-Python%20standard%20library-51415F?style=for-the-badge" alt="Python standard library backend">
</p>
<p>
  <a href="#highlights">Highlights</a> ·
  <a href="#run-locally">Run locally</a> ·
  <a href="#project-structure">Project structure</a>
</p>

</div>

---

Yeam Thirty One is a hotel website and management project built around a calm,
purple-and-gold visual identity. Guests can explore rooms and services, check
dates, request a reservation, and view an itemized stay estimate. A lightweight
Python server handles room inventory, bookings, guest accounts, and reviews.

## Highlights

| Guest experience | Hotel operations |
| --- | --- |
| Responsive hotel website with sticky navigation and an automatically advancing hero | Python booking API with date-overlap checks |
| Five room types, sample restaurant menu, and selectable hotel services | Near-live availability refresh for active date searches |
| Check-in/out calendars, stay-length estimates, and an itemized booking slip | Console-based room and booking management |
| Guest accounts and reviews | Local JSON storage with no third-party Python packages |

### Rooms & sample rates

| Room | Sample rate per night |
| --- | ---: |
| Standard Room | BDT 3,500 |
| Deluxe Room | BDT 5,500 |
| Family Room | BDT 7,500 |
| Suite | BDT 8,500 |
| Executive Suite | BDT 12,000 |

Guests can also request breakfast, parking, swimming pool and gym access, or a
crane sky-dinner. Selected extras appear as separate items in the booking slip.

## Run locally

**Requirements:** Python 3.10 or later. No additional packages are needed.

```bash
git clone https://github.com/eyamenhossan94-IO/Hotel_Mangement-.git
cd Hotel_Mangement-
python hotel_web.py
```

Open [http://localhost:8000](http://localhost:8000). Stop the server with
**Ctrl+C**.

## Deploy the full app

The repository includes a Render Blueprint in `render.yaml`. To create a live
service:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/eyamenhossan94-IO/Hotel_Mangement-)

1. Sign in to [Render](https://render.com/) and connect your GitHub account.
2. Choose **New + → Blueprint**, then select this repository and its `main`
   branch.
3. Review the service and persistent-disk costs, then approve the Blueprint.
4. When the deploy finishes, open the service's `onrender.com` URL.

The Blueprint uses a small web instance and a 1 GB persistent disk for booking,
account, and review JSON files. Render lists the instance at about USD $7/month
and disk storage at about USD $0.25/month; check the current price in Render
before approving. The disk is mounted at `/var/data`, and account cookies are
marked `Secure` for HTTPS. The health endpoint is `/api/health`.

The app is configured as one service instance because its JSON writes and
in-memory sign-in sessions are designed for a single process. This makes the
site suitable as a small live demo, not a production hotel reservation system.
Before accepting real bookings, move inventory and accounts to a managed
database, add operational backups and monitoring, and review the application
for production security and availability.

### Run the tests

```bash
python -m unittest -v
```

### Run the console application

```bash
python hotel_booking_system.py
```

## Project structure

| File | Purpose |
| --- | --- |
| `index.html` | Hotel website structure and content |
| `styles.css` | Responsive purple-and-gold visual design |
| `app.js` | Slideshow, booking flow, availability refresh, accounts, and reviews |
| `hotel_web.py` | Website server and booking API |
| `hotel_booking_system.py` | Console hotel-management application |
| `render.yaml` | Render web-service and persistent-disk configuration |
| `test_hotel_web.py` | Booking, inventory, account, and review integration tests |
| `hotel_data.json` | Local rooms, guests, and booking records; created at runtime |
| `hotel_web_data.json` | Local guest accounts and reviews; created at runtime |

The JSON data files are Git-ignored and are not included in the repository.

## Notes before publishing

- Room rates, restaurant prices, and menu items are samples. Confirm them with
  the hotel before publishing.
- Photos and hotel-film clips are illustrative stock previews, not verified
  footage of Yeam Thirty One. Replace them with property-owned media.
- Reservation contacts and location are displayed on the site; verify them
  before sharing it publicly.
- This project is for local development, not production hosting. The JSON
  inventory is shared by visitors of the same running server; a multi-server
  deployment needs shared storage, HTTPS, and production-ready session and
  payment services.
- The site does not collect card details or process online payments. Choosing
  card or cash only records the requested payment method for the hotel.
