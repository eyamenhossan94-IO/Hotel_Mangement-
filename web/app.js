const state = {
  data: null,
  activePage: 'overview',
  bookingQuery: '',
  guestQuery: ''
};

const money = amount => new Intl.NumberFormat('en-AU', {
  style: 'currency',
  currency: 'AUD',
  maximumFractionDigits: 0
}).format(amount || 0);

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, character => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[character]);
}

function initials(name) {
  return String(name || '?').trim().split(/\s+/).slice(0, 2).map(part => part[0] || '').join('');
}

function formatDate(value, options = { day: 'numeric', month: 'short', year: 'numeric' }) {
  if (!value) return '—';
  return new Intl.DateTimeFormat('en-AU', options).format(new Date(`${value}T12:00:00`));
}

function statusPill(status) {
  const known = ['Available', 'Reserved', 'Occupied', 'Active', 'Completed', 'Cancelled'];
  const safeStatus = known.includes(status) ? status : 'Active';
  return `<span class="status-pill ${safeStatus.toLowerCase()}">${escapeHtml(safeStatus)}</span>`;
}

async function request(path, body) {
  const response = await fetch(path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Something went wrong.');
  return result;
}

async function refresh() {
  try {
    state.data = await request('/api/state');
    render();
  } catch (error) {
    showToast(error.message, true);
  }
}

function render() {
  const data = state.data;
  if (!data) return;
  const date = new Date(`${data.today}T12:00:00`);
  const hour = new Date().getHours();
  const greeting = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening';
  document.querySelector('.welcome-row h1').innerHTML = `${greeting}<span class="title-period">.</span>`;
  document.getElementById('welcome-date').textContent =
    date.toLocaleDateString('en-AU', { weekday: 'long', day: 'numeric', month: 'long' }).toUpperCase();
  document.getElementById('today-label').textContent = formatDate(data.today);
  document.getElementById('check-in-input').min = data.today;
  document.getElementById('active-count').textContent = data.summary.active_bookings;
  renderStats();
  renderRecentBookings();
  renderAllBookings();
  renderRooms();
  renderGuests();
  renderReports();
  populateBookingForm();
}

function renderStats() {
  const { summary, rooms } = state.data;
  const occupancy = summary.room_count
    ? Math.round((summary.occupied_rooms / summary.room_count) * 100)
    : 0;
  const stats = [
    { label: 'Total rooms', value: summary.room_count, note: `${summary.available_rooms} ready for a stay`, icon: '⌂' },
    { label: 'Active bookings', value: summary.active_bookings, note: 'Current and upcoming stays', icon: '▤' },
    { label: 'Guests welcomed', value: summary.guest_count, note: 'In your guest directory', icon: '♙' },
    { label: 'Revenue collected', value: money(summary.revenue), note: `${summary.completed_bookings} completed stays`, icon: '$' }
  ];
  document.getElementById('overview-stats').innerHTML = stats.map(item => `
    <article class="stat-card">
      <div class="stat-top"><span>${escapeHtml(item.label)}</span><span class="stat-icon">${escapeHtml(item.icon)}</span></div>
      <div class="stat-value">${escapeHtml(item.value)}</div>
      <div class="stat-note">${escapeHtml(item.note)}</div>
    </article>`).join('');
  const available = rooms.filter(room => room.status === 'Available').length;
  const occupied = rooms.filter(room => room.status === 'Occupied').length;
  document.getElementById('occupancy-summary').innerHTML = `
    <div><strong>${available}<span style="font:500 11px var(--font);color:#909a92"> / ${rooms.length}</span></strong><br><span>rooms available</span></div>
    <span class="occupancy-rate">${occupancy}% occupied</span>`;
  document.getElementById('available-label').textContent = `${available} ${available === 1 ? 'room' : 'rooms'} available`;
  document.getElementById('room-preview').innerHTML = rooms.slice(0, 8).map(room => `
    <div class="room-tile ${room.status === 'Available' ? '' : 'busy'}">
      <strong>${escapeHtml(room.room_number)}</strong><span>${escapeHtml(room.status)}</span>
    </div>`).join('') || '<p class="empty-state">No rooms added yet.</p>';
  document.getElementById('occupancy-summary').dataset.occupied = occupied;
}

function guestCell(name) {
  return `<span class="guest-cell"><span class="mini-avatar">${escapeHtml(initials(name))}</span>${escapeHtml(name)}</span>`;
}

function renderRecentBookings() {
  const bookings = state.data.bookings.slice(0, 5);
  document.getElementById('recent-bookings').innerHTML = bookings.length
    ? bookings.map(booking => `<tr>
        <td>${guestCell(booking.guest_name)}</td>
        <td class="room-cell">${escapeHtml(booking.room_number)} <span class="subtle-cell">· ${escapeHtml(booking.room_type)}</span></td>
        <td class="subtle-cell">${formatDate(booking.check_in, { day: 'numeric', month: 'short' })} · ${booking.nights} nights</td>
        <td>${statusPill(booking.status)}</td>
      </tr>`).join('')
    : '<tr><td class="empty-state" colspan="4">No bookings yet. Your next great stay starts here.</td></tr>';
}

function renderAllBookings() {
  const query = state.bookingQuery.trim().toLowerCase();
  const bookings = state.data.bookings.filter(booking =>
    [booking.booking_id, booking.guest_name, booking.room_number, booking.status]
      .some(value => String(value).toLowerCase().includes(query))
  );
  document.getElementById('all-bookings').innerHTML = bookings.length
    ? bookings.map(booking => {
      let action = '';
      if (booking.status === 'Active') {
        action = booking.room_type && state.data.rooms.find(room => room.room_number === booking.room_number)?.status === 'Occupied'
          ? `<button class="action-button" data-action="check-out" data-id="${escapeHtml(booking.booking_id)}">Check out</button>`
          : `<button class="action-button" data-action="check-in" data-id="${escapeHtml(booking.booking_id)}">Check in</button>`;
        action += ` <button class="action-button danger" data-action="cancel" data-id="${escapeHtml(booking.booking_id)}">Cancel</button>`;
      } else {
        action = '<span class="subtle-cell">—</span>';
      }
      return `<tr>
        <td class="room-cell">${escapeHtml(booking.booking_id)}</td>
        <td>${guestCell(booking.guest_name)}</td>
        <td>${escapeHtml(booking.room_number)} <span class="subtle-cell">· ${escapeHtml(booking.room_type)}</span></td>
        <td class="subtle-cell">${formatDate(booking.check_in)}</td>
        <td class="subtle-cell">${formatDate(booking.check_out)}</td>
        <td>${statusPill(booking.status)}</td>
        <td><div class="action-buttons">${action}</div></td>
      </tr>`;
    }).join('')
    : '<tr><td class="empty-state" colspan="7">No bookings match your search.</td></tr>';
}

function renderRooms() {
  const icons = { 'Standard Room': '▱', 'Deluxe Room': '⌂', 'Suite': '✧' };
  document.getElementById('all-rooms').innerHTML = state.data.rooms.map(room => `
    <article class="room-card">
      <div class="room-card-top"><span class="room-illustration">${icons[room.room_type] || '⌂'}</span>${statusPill(room.status)}</div>
      <h2>Room ${escapeHtml(room.room_number)}</h2>
      <p>${escapeHtml(room.room_type)}</p>
      <div class="room-rate">${money(room.nightly_rate)} <small>/ night</small></div>
    </article>`).join('') || '<div class="panel empty-state">No rooms available.</div>';
}

function renderGuests() {
  const query = state.guestQuery.trim().toLowerCase();
  const bookingsByGuest = new Map();
  for (const booking of state.data.bookings) {
    bookingsByGuest.set(booking.guest_id, (bookingsByGuest.get(booking.guest_id) || 0) + 1);
  }
  const guests = state.data.guests.filter(guest =>
    [guest.full_name, guest.guest_id, guest.email, guest.phone]
      .some(value => String(value).toLowerCase().includes(query))
  );
  document.getElementById('all-guests').innerHTML = guests.length
    ? guests.map(guest => `<tr>
        <td>${guestCell(guest.full_name)}</td><td class="subtle-cell">${escapeHtml(guest.guest_id)}</td>
        <td class="subtle-cell">${escapeHtml(guest.email)}</td><td class="subtle-cell">${escapeHtml(guest.phone)}</td>
        <td>${bookingsByGuest.get(guest.guest_id) || 0}</td>
      </tr>`).join('')
    : `<tr><td class="empty-state" colspan="5">${query ? 'No guests match your search.' : 'No guests yet. Add your first guest to get started.'}</td></tr>`;
}

function renderReports() {
  const { summary, rooms, bookings } = state.data;
  const statuses = ['Active', 'Completed', 'Cancelled'];
  const statusCounts = statuses.map(status => ({
    name: status,
    count: bookings.filter(booking => booking.status === status).length
  }));
  const maxStatus = Math.max(1, ...statusCounts.map(item => item.count));
  const types = [...new Set(rooms.map(room => room.room_type))].map(type => ({
    name: type,
    count: bookings.filter(booking => booking.room_type === type).length
  }));
  const maxType = Math.max(1, ...types.map(item => item.count));
  const roomStatuses = ['Available', 'Reserved', 'Occupied'].map(status => ({
    name: status,
    count: rooms.filter(room => room.status === status).length
  }));
  const maxRoomStatus = Math.max(1, ...roomStatuses.map(item => item.count));
  const bars = (items, max) => `<div class="report-bars">${items.map(item => `
    <div class="report-bar-row"><span>${escapeHtml(item.name)}</span><span class="report-track"><span class="report-fill" style="display:block;width:${Math.max(item.count ? 6 : 0, item.count / max * 100)}%"></span></span><b>${item.count}</b></div>`).join('')}</div>`;
  document.getElementById('report-content').innerHTML = `
    <article class="report-card"><p class="eyebrow">YOUR REVENUE</p><h2>Revenue collected</h2><div class="report-big">${money(summary.revenue)}</div><p class="report-caption">Across ${summary.completed_bookings} completed stays</p></article>
    <article class="report-card"><p class="eyebrow">BOOKING MIX</p><h2>Booking status</h2>${bars(statusCounts, maxStatus)}</article>
    <article class="report-card"><p class="eyebrow">ROOM PERFORMANCE</p><h2>Bookings by room type</h2>${bars(types, maxType)}</article>
    <article class="report-card"><p class="eyebrow">TODAY</p><h2>Room availability</h2>${bars(roomStatuses, maxRoomStatus)}</article>
    <article class="report-card"><p class="eyebrow">YOUR COMMUNITY</p><h2>Guests welcomed</h2><div class="report-big">${summary.guest_count}</div><p class="report-caption">Registered in your guest directory</p></article>
    <article class="report-card"><p class="eyebrow">AT A GLANCE</p><h2>Total bookings</h2><div class="report-big">${bookings.length}</div><p class="report-caption">All active, completed and cancelled stays</p></article>`;
}

function populateBookingForm() {
  const guestSelect = document.getElementById('booking-guest');
  const roomSelect = document.getElementById('booking-room');
  if (!guestSelect || !roomSelect) return;
  const selectedGuest = guestSelect.value;
  const selectedRoom = roomSelect.value;
  guestSelect.innerHTML = '<option value="">Select a guest</option>' +
    state.data.guests.map(guest =>
      `<option value="${escapeHtml(guest.guest_id)}">${escapeHtml(guest.full_name)} · ${escapeHtml(guest.guest_id)}</option>`
    ).join('');
  if (state.data.guests.some(guest => guest.guest_id === selectedGuest)) guestSelect.value = selectedGuest;
  roomSelect.innerHTML = '<option value="">Select an available room</option>' +
    state.data.rooms.filter(room => room.status === 'Available').map(room =>
      `<option value="${escapeHtml(room.room_number)}" data-rate="${room.nightly_rate}">Room ${escapeHtml(room.room_number)} · ${escapeHtml(room.room_type)} · ${money(room.nightly_rate)}/night</option>`
    ).join('');
  if (state.data.rooms.some(room => room.room_number === selectedRoom && room.status === 'Available')) {
    roomSelect.value = selectedRoom;
  }
  document.getElementById('booking-estimate').textContent = state.data.guests.length
    ? 'Choose a room to see the nightly rate.'
    : 'Add a guest before creating a booking.';
}

function navigate(page) {
  state.activePage = page;
  document.querySelectorAll('.page-section').forEach(section =>
    section.classList.toggle('active', section.id === `page-${page}`)
  );
  document.querySelectorAll('.nav-link').forEach(button =>
    button.classList.toggle('active', button.dataset.page === page)
  );
  const pageName = { overview: 'Overview', bookings: 'Bookings', rooms: 'Rooms', guests: 'Guests', reports: 'Reports' }[page] || 'Overview';
  document.getElementById('breadcrumb').textContent = pageName;
  document.getElementById('sidebar').classList.remove('mobile-open');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function openModal(id) {
  const modal = document.getElementById(id);
  if (!modal) return;
  modal.classList.add('open');
  modal.setAttribute('aria-hidden', 'false');
  const firstInput = modal.querySelector('input, select');
  if (firstInput) window.setTimeout(() => firstInput.focus(), 30);
}

function closeModal(modal) {
  modal.classList.remove('open');
  modal.setAttribute('aria-hidden', 'true');
}

let toastTimer;
function showToast(message, isError = false) {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.classList.toggle('error', isError);
  toast.classList.add('show');
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove('show'), 3200);
}

async function submitForm(form, path, successMessage) {
  const submitButton = form.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  try {
    const body = Object.fromEntries(new FormData(form).entries());
    if (form.id === 'booking-form') body.nights = Number(body.nights);
    await request(path, body);
    closeModal(form.closest('.modal-backdrop'));
    form.reset();
    await refresh();
    showToast(successMessage);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    submitButton.disabled = false;
  }
}

document.addEventListener('click', async event => {
  const navigateButton = event.target.closest('[data-navigate], .nav-link');
  if (navigateButton) {
    navigate(navigateButton.dataset.navigate || navigateButton.dataset.page);
    return;
  }
  const openButton = event.target.closest('[data-open-modal]');
  if (openButton) {
    if (openButton.dataset.openModal === 'booking-modal' && !state.data.guests.length) {
      showToast('Add a guest first, then you can create their booking.');
      openModal('guest-modal');
    } else {
      openModal(openButton.dataset.openModal);
    }
    return;
  }
  if (event.target.matches('[data-close-modal]')) {
    closeModal(event.target.closest('.modal-backdrop'));
    return;
  }
  if (event.target.classList.contains('modal-backdrop')) {
    closeModal(event.target);
    return;
  }
  const actionButton = event.target.closest('[data-action]');
  if (!actionButton) return;
  const { action, id } = actionButton.dataset;
  let payload = {};
  if (action === 'cancel' && !window.confirm(`Cancel booking ${id}?`)) return;
  if (action === 'check-out') {
    const fee = window.prompt('Optional service fee in AUD (enter 0 for none):', '0');
    if (fee === null) return;
    payload.service_fee = fee;
  }
  actionButton.disabled = true;
  try {
    await request(`/api/bookings/${encodeURIComponent(id)}/${action}`, payload);
    await refresh();
    showToast(action === 'check-in' ? 'Guest checked in.' : action === 'check-out' ? 'Check-out complete and payment recorded.' : 'Booking cancelled.');
  } catch (error) {
    showToast(error.message, true);
  }
});

document.getElementById('booking-form').addEventListener('submit', event => {
  event.preventDefault();
  submitForm(event.currentTarget, '/api/bookings', 'Booking created successfully.');
});
document.getElementById('guest-form').addEventListener('submit', event => {
  event.preventDefault();
  submitForm(event.currentTarget, '/api/guests', 'Guest added successfully.');
});
document.getElementById('booking-search').addEventListener('input', event => {
  state.bookingQuery = event.target.value;
  renderAllBookings();
});
document.getElementById('guest-search').addEventListener('input', event => {
  state.guestQuery = event.target.value;
  renderGuests();
});
document.getElementById('booking-room').addEventListener('change', event => {
  const option = event.target.selectedOptions[0];
  const estimate = document.getElementById('booking-estimate');
  estimate.innerHTML = option && option.dataset.rate
    ? `<strong>${money(Number(option.dataset.rate))}</strong> per night · stay total updates at check-out`
    : 'Choose a room to see the nightly rate.';
});
document.getElementById('menu-toggle').addEventListener('click', () =>
  document.getElementById('sidebar').classList.toggle('mobile-open')
);
document.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    document.querySelectorAll('.modal-backdrop.open').forEach(closeModal);
    document.getElementById('sidebar').classList.remove('mobile-open');
  }
});
refresh();
