const availabilityForm = document.querySelector("#availability-form");
const roomGrid = document.querySelector("#room-grid");
const availabilityMessage = document.querySelector("#availability-message");
const checkInInput = document.querySelector("#check-in");
const checkOutInput = document.querySelector("#check-out");
const bookingDialog = document.querySelector("#booking-dialog");
const reservationForm = document.querySelector("#reservation-form");
const formError = document.querySelector("#form-error");
const bookingFormView = document.querySelector("#booking-form-view");
const bookingSuccess = document.querySelector("#booking-success");
const accountDialog = document.querySelector("#account-dialog");
const reviewDialog = document.querySelector("#review-dialog");
const reviewList = document.querySelector("#review-list");
const accountError = document.querySelector("#account-error");
let currentAccount = null;
let selectedRoom = null;
let pendingReview = false;
let searchedCheckIn = "";
let searchedCheckOut = "";
let availabilityRequestId = 0;
let lastAvailabilitySnapshot = "";
const roomDetails = {
  "Standard Room": {
    className: "standard",
    description: "A welcoming retreat with all the considered comforts.",
    label: "THE EASY ESCAPE"
  },
  "Deluxe Room": {
    className: "deluxe",
    description: "A little more space to stretch out and settle in.",
    label: "A LITTLE MORE ROOM"
  },
  "Family Room": {
    className: "family",
    description: "A generous, comfortable stay with room for the whole family.",
    label: "ROOM FOR EVERYONE"
  },
  Suite: {
    className: "suite",
    description: "Room to slow down, with space to make it your own.",
    label: "THE SIGNATURE STAY"
  },
  "Executive Suite": {
    className: "executive",
    description: "A spacious retreat with a little more privacy and polish.",
    label: "THE EXECUTIVE STAY"
  }
};

function localDate(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function formatDate(value) {
  return new Intl.DateTimeFormat("en-AU", {
    day: "numeric",
    month: "short",
    year: "numeric"
  }).format(new Date(`${value}T00:00:00`));
}

function setDefaultDates() {
  const today = new Date();
  const tomorrow = new Date(today);
  tomorrow.setDate(today.getDate() + 1);
  const dayAfter = new Date(today);
  dayAfter.setDate(today.getDate() + 2);
  checkInInput.min = localDate(today);
  checkInInput.value = localDate(tomorrow);
  checkOutInput.min = localDate(dayAfter);
  checkOutInput.value = localDate(dayAfter);
  updateAvailabilityStaySummary();
}

function getNights(checkIn, checkOut) {
  return Math.round((new Date(`${checkOut}T00:00:00`) - new Date(`${checkIn}T00:00:00`)) / 86400000);
}

function stayLengthText(checkIn, checkOut) {
  const nights = getNights(checkIn, checkOut);
  if (!checkIn || !checkOut || !Number.isInteger(nights) || nights < 1) {
    return "Choose valid check-in and check-out dates.";
  }
  const days = nights + 1;
  return `${nights} night${nights === 1 ? "" : "s"} · ${days} calendar day${days === 1 ? "" : "s"}`;
}

function updateAvailabilityStaySummary() {
  document.querySelector("#stay-summary").textContent =
    stayLengthText(checkInInput.value, checkOutInput.value);
}

function setCheckoutMinimum(checkIn, checkOut) {
  if (!checkIn.value) return;
  const earliestCheckout = new Date(`${checkIn.value}T00:00:00`);
  earliestCheckout.setDate(earliestCheckout.getDate() + 1);
  checkOut.min = localDate(earliestCheckout);
  if (!checkOut.value || checkOut.value <= checkIn.value) {
    checkOut.value = localDate(earliestCheckout);
  }
}

function formatMoney(value) {
  return `BDT ${Number(value).toLocaleString("en-BD", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2
  })}`;
}

function calculateBill() {
  if (!selectedRoom) return null;
  const nights = getNights(
    reservationForm.elements.check_in.value,
    reservationForm.elements.check_out.value
  );
  if (!Number.isInteger(nights) || nights < 1) return null;
  const guests = Number(reservationForm.elements.adults.value);
  const items = [{
    name: "Room accommodation",
    quantity: nights,
    unit: "night",
    unit_price: Number(selectedRoom.nightly_rate),
    amount: Number(selectedRoom.nightly_rate) * nights
  }];
  if (reservationForm.elements.breakfast.checked) {
    items.push({
      name: "Breakfast",
      quantity: guests * nights,
      unit: "guest-night",
      unit_price: 450,
      amount: 450 * guests * nights
    });
  }
  if (reservationForm.elements.parking.checked) {
    items.push({ name: "Parking", quantity: nights, unit: "night", unit_price: 300, amount: 300 * nights });
  }
  if (reservationForm.elements.pool_access.checked) {
    items.push({
      name: "Swimming pool access",
      quantity: guests,
      unit: "guest-pass",
      unit_price: 800,
      amount: 800 * guests
    });
  }
  if (reservationForm.elements.gym_access.checked) {
    items.push({
      name: "Gym access",
      quantity: guests,
      unit: "guest-pass",
      unit_price: 500,
      amount: 500 * guests
    });
  }
  const skyDinnerGuests = Number(reservationForm.elements.sky_dinner_guests.value);
  if (skyDinnerGuests > 0) {
    items.push({
      name: "Sky dinner by crane",
      quantity: skyDinnerGuests,
      unit: "guest",
      unit_price: 5000,
      amount: 5000 * skyDinnerGuests
    });
  }
  return {
    items,
    total: items.reduce((sum, item) => sum + item.amount, 0),
    payment_method: reservationForm.elements.payment_method.value
  };
}

function renderBill(target, bill, paymentLabel, reference) {
  target.replaceChildren();
  const heading = document.createElement("p");
  heading.className = "bill-slip-heading";
  heading.textContent = reference ? `BOOKING SLIP · ${reference}` : "YOUR ESTIMATED BILL";
  target.append(heading);
  bill.items.forEach((item) => {
    const row = document.createElement("div");
    row.className = "bill-line";
    const description = document.createElement("span");
    const units = {
      night: ["night", "nights"],
      "guest-night": ["guest-night", "guest-nights"],
      "guest-pass": ["guest pass", "guest passes"],
      guest: ["guest", "guests"]
    };
    const unitOptions = units[item.unit] || [item.unit || "night", `${item.unit || "night"}s`];
    description.textContent = `${item.name} · ${item.quantity} ${unitOptions[item.quantity === 1 ? 0 : 1]} × ${formatMoney(item.unit_price)}`;
    const amount = document.createElement("strong");
    amount.textContent = formatMoney(item.amount);
    row.append(description, amount);
    target.append(row);
  });
  const total = document.createElement("div");
  total.className = "bill-total";
  total.innerHTML = "<span>TOTAL DUE AT HOTEL</span><strong></strong>";
  total.querySelector("strong").textContent = formatMoney(bill.total);
  target.append(total);
  const note = document.createElement("p");
  note.className = "bill-payment-note";
  note.textContent = `Payment: ${paymentLabel || "Due at hotel"} · No online charge has been made.`;
  target.append(note);
}

function updateBillEstimate() {
  const bill = calculateBill();
  const estimate = document.querySelector("#bill-estimate");
  if (!bill) {
    estimate.replaceChildren();
    return;
  }
  const paymentSelect = reservationForm.elements.payment_method;
  const paymentLabel = paymentSelect.options[paymentSelect.selectedIndex].textContent;
  renderBill(estimate, bill, paymentLabel);
}

function showMessage(message, isError = false) {
  availabilityMessage.textContent = message;
  availabilityMessage.classList.toggle("error", isError);
}

function renderRooms(rooms) {
  const types = Object.keys(roomDetails);
  const groupedRooms = types.map((type) => ({
    type,
    rooms: rooms.filter((room) => room.room_type === type && room.available)
  }));
  const availableGroups = groupedRooms.filter((group) => group.rooms.length > 0);

  roomGrid.replaceChildren();
  if (availableGroups.length === 0) {
    roomGrid.innerHTML = '<p class="empty-rooms">Those dates are fully booked. Try another date and we’ll find a room for you.</p>';
    return;
  }

  availableGroups.forEach(({ type, rooms: availableRooms }) => {
    const details = roomDetails[type];
    const card = document.createElement("article");
    card.className = "room-card";
    card.innerHTML = `
      <div class="room-photo ${details.className}" role="img" aria-label="${type} at Yeam Thirty One">
        <span class="room-availability">${availableRooms.length} ROOM${availableRooms.length === 1 ? "" : "S"} AVAILABLE</span>
      </div>
      <div class="room-info">
        <div class="room-overline"><span>${details.label}</span><span>ROOM <span class="room-number"></span></span></div>
        <h3>${type}</h3>
        <p>${details.description}</p>
        <div class="room-card-bottom">
          <span class="room-price"><strong></strong> / night</span>
          <button class="room-book" type="button">Choose this room <span aria-hidden="true">↗</span></button>
        </div>
      </div>`;
    card.querySelector(".room-number").textContent = availableRooms[0].room_number;
    card.querySelector(".room-price strong").textContent = formatMoney(availableRooms[0].nightly_rate);
    card.querySelector(".room-book").addEventListener("click", () => {
      openBooking(availableRooms[0], searchedCheckIn, searchedCheckOut);
    });
    roomGrid.append(card);
  });
}

function roomAvailabilitySnapshot(rooms) {
  return rooms.map((room) => `${room.room_number}:${room.available}`).join("|");
}

async function loadAvailability() {
  const checkIn = checkInInput.value;
  const checkOut = checkOutInput.value;
  const nights = getNights(checkIn, checkOut);
  if (!checkIn || !checkOut || nights < 1) {
    showMessage("Choose a check-out date after your check-in date.", true);
    checkOutInput.focus();
    return;
  }

  searchedCheckIn = checkIn;
  searchedCheckOut = checkOut;
  const requestId = ++availabilityRequestId;
  document.querySelector("#rooms").scrollIntoView({ behavior: "smooth", block: "start" });
  showMessage("Finding your room…");
  roomGrid.innerHTML = '<article class="room-card room-skeleton" aria-label="Loading available rooms"></article><article class="room-card room-skeleton" aria-label="Loading available rooms"></article><article class="room-card room-skeleton" aria-label="Loading available rooms"></article>';
  try {
    const query = new URLSearchParams({ check_in: checkIn, check_out: checkOut });
    const response = await fetch(`/api/rooms?${query}`);
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "We couldn’t check those dates.");
    if (
      requestId !== availabilityRequestId ||
      checkInInput.value !== checkIn ||
      checkOutInput.value !== checkOut
    ) return;
    lastAvailabilitySnapshot = roomAvailabilitySnapshot(payload.rooms);
    renderRooms(payload.rooms);
    const count = payload.rooms.filter((room) => room.available).length;
    showMessage(count ? `${count} room${count === 1 ? "" : "s"} available for ${nights} night${nights === 1 ? "" : "s"} · ${formatDate(checkIn)} – ${formatDate(checkOut)}` : `No rooms available for ${formatDate(checkIn)} – ${formatDate(checkOut)}. Try different dates.`);
  } catch (error) {
    if (
      requestId !== availabilityRequestId ||
      checkInInput.value !== searchedCheckIn ||
      checkOutInput.value !== searchedCheckOut
    ) return;
    roomGrid.replaceChildren();
    showMessage(`${error.message} Please make sure the Yeam Thirty One website server is running.`, true);
  }
}

async function refreshLiveAvailability() {
  if (
    document.hidden ||
    !searchedCheckIn ||
    checkInInput.value !== searchedCheckIn ||
    checkOutInput.value !== searchedCheckOut
  ) return;

  const requestId = availabilityRequestId;
  try {
    const query = new URLSearchParams({
      check_in: searchedCheckIn,
      check_out: searchedCheckOut
    });
    const response = await fetch(`/api/rooms?${query}`);
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Room availability could not be refreshed.");
    if (
      requestId !== availabilityRequestId ||
      checkInInput.value !== searchedCheckIn ||
      checkOutInput.value !== searchedCheckOut
    ) return;
    const snapshot = roomAvailabilitySnapshot(payload.rooms);
    if (snapshot !== lastAvailabilitySnapshot) {
      lastAvailabilitySnapshot = snapshot;
      renderRooms(payload.rooms);
    }
    const count = payload.rooms.filter((room) => room.available).length;
    showMessage(
      count
        ? `${count} room${count === 1 ? "" : "s"} available · Live updates`
        : "No rooms are available for these dates. Live updates are on."
    );
  } catch (error) {
    if (
      requestId !== availabilityRequestId ||
      checkInInput.value !== searchedCheckIn ||
      checkOutInput.value !== searchedCheckOut
    ) return;
    showMessage(`Live room availability could not be refreshed: ${error.message}`, true);
  }
}

function openBooking(room, checkIn, checkOut) {
  selectedRoom = room;
  reservationForm.reset();
  reservationForm.elements.room_number.value = room.room_number;
  reservationForm.elements.check_in.min = localDate(new Date());
  reservationForm.elements.check_in.value = checkIn;
  reservationForm.elements.check_out.value = checkOut;
  setCheckoutMinimum(reservationForm.elements.check_in, reservationForm.elements.check_out);
  checkInInput.value = checkIn;
  checkOutInput.value = checkOut;
  setCheckoutMinimum(checkInInput, checkOutInput);
  updateAvailabilityStaySummary();
  const guests = document.querySelector("#adults").value;
  reservationForm.elements.adults.value = guests;
  const dinnerGuests = reservationForm.elements.sky_dinner_guests;
  dinnerGuests.replaceChildren(new Option("No sky dinner", "0"));
  for (let count = 1; count <= Number(guests); count += 1) {
    const packageLabel = count === 1 ? "single" : count === 2 ? "couple" : `${count} guests`;
    dinnerGuests.add(new Option(
      `${count} ${count === 1 ? "guest" : "guests"} · ${packageLabel} · ${formatMoney(5000 * count)}`,
      String(count)
    ));
  }
  dinnerGuests.value = "0";
  updateBookingSummary();
  formError.textContent = "";
  bookingFormView.hidden = false;
  bookingSuccess.hidden = true;
  updateBillEstimate();
  bookingDialog.showModal();
}

function updateBookingSummary() {
  if (!selectedRoom) return;
  const checkIn = reservationForm.elements.check_in.value;
  const checkOut = reservationForm.elements.check_out.value;
  const guests = reservationForm.elements.adults.value;
  const stay = stayLengthText(checkIn, checkOut);
  document.querySelector("#booking-stay-summary").textContent = stay;
  const dateRange = getNights(checkIn, checkOut) >= 1
    ? ` · ${formatDate(checkIn)} to ${formatDate(checkOut)}`
    : "";
  document.querySelector("#dialog-summary").textContent =
    `${selectedRoom.room_type}${dateRange} · ${stay} · ${guests} guest${guests === "1" ? "" : "s"}`;
}

availabilityForm.addEventListener("submit", (event) => {
  event.preventDefault();
  loadAvailability();
});

function markAvailabilitySearchStale() {
  updateAvailabilityStaySummary();
  if (searchedCheckIn && (
    checkInInput.value !== searchedCheckIn ||
    checkOutInput.value !== searchedCheckOut
  )) {
    roomGrid.replaceChildren();
    showMessage("Dates changed. Search again to check availability for these dates.");
  }
}

checkInInput.addEventListener("change", () => {
  setCheckoutMinimum(checkInInput, checkOutInput);
  markAvailabilitySearchStale();
});
checkOutInput.addEventListener("change", markAvailabilitySearchStale);

function handleReservationDateChange(event) {
  if (event.target === reservationForm.elements.check_in) {
    setCheckoutMinimum(reservationForm.elements.check_in, reservationForm.elements.check_out);
  }
  checkInInput.value = reservationForm.elements.check_in.value;
  checkOutInput.value = reservationForm.elements.check_out.value;
  setCheckoutMinimum(checkInInput, checkOutInput);
  updateBookingSummary();
  updateBillEstimate();
  markAvailabilitySearchStale();
}

reservationForm.elements.check_in.addEventListener("change", handleReservationDateChange);
reservationForm.elements.check_out.addEventListener("change", handleReservationDateChange);

reservationForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  formError.textContent = "";
  const submitButton = reservationForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  submitButton.textContent = "Preparing your bill…";
  const reservation = Object.fromEntries(new FormData(reservationForm));
  reservation.adults = Number(reservationForm.elements.adults.value);
  reservation.breakfast = reservationForm.elements.breakfast.checked;
  reservation.parking = reservationForm.elements.parking.checked;
  reservation.pool_access = reservationForm.elements.pool_access.checked;
  reservation.gym_access = reservationForm.elements.gym_access.checked;
  reservation.sky_dinner_guests = Number(reservationForm.elements.sky_dinner_guests.value);

  try {
    const response = await fetch("/api/bookings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reservation)
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Your reservation could not be saved.");
    bookingFormView.hidden = true;
    bookingSuccess.hidden = false;
    document.querySelector("#success-copy").textContent = `Reservation ${payload.booking_id} is saved. We’ve reserved your ${payload.room_type.toLowerCase()} for ${formatDate(payload.check_in)}.`;
    renderBill(
      document.querySelector("#success-bill"),
      payload.billing,
      payload.billing.payment_method_label,
      payload.booking_id
    );
    const bookingSlip = document.querySelector("#success-bill");
    bookingSlip.focus({ preventScroll: true });
    bookingSlip.scrollIntoView({ block: "start" });
    loadAvailability();
  } catch (error) {
    formError.textContent = error.message;
  } finally {
    submitButton.disabled = false;
    submitButton.innerHTML = 'Confirm booking &amp; view slip <span aria-hidden="true">↗</span>';
  }
});

reservationForm.addEventListener("change", updateBillEstimate);

document.querySelector(".dialog-close").addEventListener("click", () => bookingDialog.close());
document.querySelector("#success-close").addEventListener("click", () => bookingDialog.close());
bookingDialog.addEventListener("click", (event) => {
  if (event.target === bookingDialog) bookingDialog.close();
});
bookingDialog.addEventListener("close", () => {
  bookingFormView.hidden = false;
  bookingSuccess.hidden = true;
  selectedRoom = null;
});

function selectAccountMode(mode) {
  document.querySelectorAll(".account-tab").forEach((tab) => {
    const selected = tab.dataset.accountMode === mode;
    tab.classList.toggle("is-active", selected);
    tab.setAttribute("aria-selected", String(selected));
  });
  document.querySelector("#signin-form").hidden = mode !== "signin";
  document.querySelector("#signup-form").hidden = mode !== "signup";
  accountError.textContent = "";
}

function updateAccountUI() {
  document.querySelector("#account-logged-out").hidden = Boolean(currentAccount);
  document.querySelector("#account-logged-in").hidden = !currentAccount;
  document.querySelector("#account-trigger").textContent = currentAccount
    ? `Hi, ${currentAccount.full_name.split(" ")[0]}`
    : "Sign in";
  if (currentAccount) {
    const welcome = document.querySelector("#account-welcome");
    const name = document.createElement("em");
    name.textContent = `${currentAccount.full_name.split(" ")[0]}.`;
    welcome.replaceChildren(document.createTextNode("Hello, "), name);
    document.querySelector("#account-email").textContent = currentAccount.email;
    document.querySelector("#review-account-hint").textContent =
      `Signed in as ${currentAccount.email}. You can now share a review.`;
  } else {
    document.querySelector("#review-account-hint").textContent =
      "Create an account or sign in to share a review after your stay.";
  }
}

async function loadAccount() {
  try {
    const response = await fetch("/api/session");
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Account status could not be checked.");
    currentAccount = payload.account;
    updateAccountUI();
  } catch (error) {
    accountError.textContent = error.message;
  }
}

async function loadReviews() {
  try {
    const response = await fetch("/api/reviews");
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Guest reviews could not be loaded.");
    reviewList.replaceChildren();
    if (!payload.reviews.length) {
      const empty = document.createElement("p");
      empty.className = "empty-reviews";
      empty.textContent = "The first guest note could be yours. Sign in to share a thoughtful review.";
      reviewList.append(empty);
      return;
    }
    payload.reviews.forEach((review) => {
      const card = document.createElement("article");
      card.className = "review-card";
      const stars = document.createElement("div");
      stars.className = "review-stars";
      stars.setAttribute("aria-label", `${review.rating} out of 5 stars`);
      stars.textContent = `${"★".repeat(review.rating)}${"☆".repeat(5 - review.rating)}`;
      const quote = document.createElement("blockquote");
      quote.textContent = `“${review.review}”`;
      const byline = document.createElement("div");
      byline.className = "review-byline";
      const reviewer = document.createElement("span");
      reviewer.textContent = review.reviewer;
      const date = document.createElement("time");
      date.dateTime = review.created_at;
      date.textContent = formatDate(review.created_at);
      byline.append(reviewer, date);
      card.append(stars, quote, byline);
      reviewList.append(card);
    });
  } catch (error) {
    reviewList.replaceChildren();
    const message = document.createElement("p");
    message.className = "empty-reviews";
    message.textContent = error.message;
    reviewList.append(message);
  }
}

document.querySelector("#account-trigger").addEventListener("click", () => {
  selectAccountMode("signin");
  accountDialog.showModal();
});
document.querySelector("#account-close").addEventListener("click", () => accountDialog.close());
document.querySelectorAll(".account-tab").forEach((tab) => {
  tab.addEventListener("click", () => selectAccountMode(tab.dataset.accountMode));
});

async function submitAccountForm(event, endpoint) {
  event.preventDefault();
  accountError.textContent = "";
  const form = event.currentTarget;
  const button = form.querySelector('button[type="submit"]');
  const originalLabel = button.innerHTML;
  button.disabled = true;
  button.textContent = "One moment…";
  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(form)))
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Your account request could not be completed.");
    currentAccount = payload.account;
    updateAccountUI();
    form.reset();
    accountDialog.close();
    if (pendingReview) {
      pendingReview = false;
      reviewDialog.showModal();
    }
  } catch (error) {
    accountError.textContent = error.message;
  } finally {
    button.disabled = false;
    button.innerHTML = originalLabel;
  }
}

document.querySelector("#signin-form").addEventListener("submit", (event) => {
  submitAccountForm(event, "/api/session");
});
document.querySelector("#signup-form").addEventListener("submit", (event) => {
  submitAccountForm(event, "/api/accounts");
});
document.querySelector("#signout-button").addEventListener("click", async () => {
  try {
    const response = await fetch("/api/logout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}"
    });
    if (!response.ok) throw new Error("You could not be signed out. Please try again.");
    currentAccount = null;
    updateAccountUI();
    accountDialog.close();
  } catch (error) {
    accountError.textContent = error.message;
  }
});

function openReviewForm() {
  if (!currentAccount) {
    pendingReview = true;
    selectAccountMode("signup");
    accountDialog.showModal();
    return;
  }
  reviewDialog.showModal();
}

document.querySelector("#write-review").addEventListener("click", openReviewForm);
accountDialog.addEventListener("close", () => {
  if (!currentAccount) pendingReview = false;
});
document.querySelector("#account-review").addEventListener("click", () => {
  accountDialog.close();
  reviewDialog.showModal();
});
document.querySelector("#review-close").addEventListener("click", () => reviewDialog.close());
document.querySelector("#review-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const errorMessage = document.querySelector("#review-error");
  const button = form.querySelector('button[type="submit"]');
  const originalLabel = button.innerHTML;
  errorMessage.textContent = "";
  button.disabled = true;
  button.textContent = "Sharing your note…";
  const body = Object.fromEntries(new FormData(form));
  body.rating = Number(body.rating);
  try {
    const response = await fetch("/api/reviews", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Your review could not be shared.");
    form.reset();
    reviewDialog.close();
    await loadReviews();
  } catch (error) {
    errorMessage.textContent = error.message;
  } finally {
    button.disabled = false;
    button.innerHTML = originalLabel;
  }
});

const menuToggle = document.querySelector(".menu-toggle");
const primaryNav = document.querySelector("#primary-nav");
menuToggle.addEventListener("click", () => {
  const isOpen = menuToggle.getAttribute("aria-expanded") === "true";
  menuToggle.setAttribute("aria-expanded", String(!isOpen));
  primaryNav.classList.toggle("is-open", !isOpen);
});
primaryNav.addEventListener("click", (event) => {
  if (event.target.closest("a")) {
    menuToggle.setAttribute("aria-expanded", "false");
    primaryNav.classList.remove("is-open");
  }
});

const heroSlides = Array.from(document.querySelectorAll(".hero-slide"));
let activeHeroSlide = 0;
if (heroSlides.length > 1) {
  window.setInterval(() => {
    heroSlides[activeHeroSlide].classList.remove("is-active");
    heroSlides[activeHeroSlide].setAttribute("aria-hidden", "true");
    activeHeroSlide = (activeHeroSlide + 1) % heroSlides.length;
    heroSlides[activeHeroSlide].classList.add("is-active");
    heroSlides[activeHeroSlide].setAttribute("aria-hidden", "false");
  }, 6000);
}

const filmVideo = document.querySelector("#hotel-film");
const filmScenes = [
  {
    source: "https://videos.pexels.com/video-files/19403230/19403230-hd_1920_1080_25fps.mp4",
    poster: "https://images.pexels.com/videos/19403230/hotel-interior-hotel-rooms-19403230.jpeg?cs=tinysrgb&w=1600",
    caption: "ROOMS MADE FOR REST"
  },
  {
    source: "https://videos.pexels.com/video-files/5371661/5371661-uhd_2732_1440_25fps.mp4",
    poster: "https://images.pexels.com/videos/5371661/pexels-photo-5371661.jpeg?auto=compress&cs=tinysrgb&w=1800",
    caption: "ROOM SERVICE, WITH CARE"
  }
];
let activeFilmScene = 0;

function showFilmScene(index, shouldPlay) {
  activeFilmScene = (index + filmScenes.length) % filmScenes.length;
  const scene = filmScenes[activeFilmScene];
  filmVideo.pause();
  filmVideo.src = scene.source;
  filmVideo.poster = scene.poster;
  filmVideo.load();
  document.querySelector("#film-scene-count").textContent =
    `${String(activeFilmScene + 1).padStart(2, "0")} / ${String(filmScenes.length).padStart(2, "0")}`;
  document.querySelector("#film-scene-label").textContent = scene.caption;
  filmVideo.setAttribute("aria-label", `Illustrative hotel video: ${scene.caption.toLowerCase()}`);
  if (shouldPlay) {
    filmVideo.play().catch(() => {
      document.querySelector("#film-credit").textContent =
        "The preview could not start automatically. Use the video play control to continue.";
    });
  }
}

document.querySelector("#film-next").addEventListener("click", () => {
  showFilmScene(activeFilmScene + 1, true);
});
filmVideo.addEventListener("ended", () => showFilmScene(activeFilmScene + 1, true));

document.querySelector("#current-year").textContent = new Date().getFullYear();
setDefaultDates();
loadAvailability();
window.setInterval(refreshLiveAvailability, 5000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refreshLiveAvailability();
});
loadAccount();
loadReviews();
