document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const dateInput = document.getElementById('booking-date');
    const movieItems = document.querySelectorAll('.movie-select-item');
    const timeSlots = document.querySelectorAll('.time-slot');
    const seatGrid = document.getElementById('seatGridContainer');
    
    // Invoice DOM Elements
    const invoiceMovie = document.getElementById('invoice-movie-title');
    const invoiceDateTime = document.getElementById('invoice-datetime');
    const invoiceSeats = document.getElementById('invoice-seats');
    const invoiceSubtotal = document.getElementById('invoice-subtotal');
    const invoiceGst = document.getElementById('invoice-gst');
    const invoiceTotal = document.getElementById('invoice-total');
    const checkoutBtn = document.getElementById('btn-proceed-checkout');
    
    // Hidden inputs
    const formMovieId = document.getElementById('form-movie-id');
    const formShowDate = document.getElementById('form-show-date');
    const formShowTime = document.getElementById('form-show-time');
    const formSelectedSeats = document.getElementById('form-selected-seats');

    // Current State
    let selectedMovieId = '';
    let selectedMovieTitle = '';
    let selectedDate = '';
    let selectedTime = '10:00 AM'; // Default
    let selectedSeats = [];
    let bookedSeatsList = [];

    const TICKET_PRICE = 250.00;

    // Set Date range (Min: today, Max: 7 days from now)
    const today = new Date();
    const minDateStr = today.toISOString().split('T')[0];
    dateInput.value = minDateStr;
    dateInput.min = minDateStr;
    
    const maxDate = new Date();
    maxDate.setDate(today.getDate() + 7);
    dateInput.max = maxDate.toISOString().split('T')[0];
    
    selectedDate = minDateStr;

    // Init movie from pre-selected items
    const initialMovieItem = document.querySelector('.movie-select-item.selected');
    if (initialMovieItem) {
        selectedMovieId = initialMovieItem.getAttribute('data-movie-id');
        selectedMovieTitle = initialMovieItem.getAttribute('data-movie-title');
    }

    // Movie selection triggers
    movieItems.forEach(item => {
        item.addEventListener('click', () => {
            movieItems.forEach(i => i.classList.remove('selected'));
            item.classList.add('selected');
            selectedMovieId = item.getAttribute('data-movie-id');
            selectedMovieTitle = item.getAttribute('data-movie-title');
            selectedSeats = []; // Clear seat selection on movie change
            updateBookingData();
        });
    });

    // Time slots selection triggers
    timeSlots.forEach(slot => {
        slot.addEventListener('click', () => {
            timeSlots.forEach(s => s.classList.remove('selected'));
            slot.classList.add('selected');
            selectedTime = slot.getAttribute('data-time');
            selectedSeats = [];
            updateBookingData();
        });
    });

    // Date trigger
    dateInput.addEventListener('change', () => {
        selectedDate = dateInput.value;
        selectedSeats = [];
        updateBookingData();
    });

    // Fetch and redraw seat layout
    function updateBookingData() {
        if (!selectedMovieId || !selectedDate || !selectedTime) return;

        // Fetch booked seats from backend
        fetch(`/api/booked-seats?movie_id=${selectedMovieId}&show_date=${selectedDate}&show_time=${encodeURIComponent(selectedTime)}`)
            .then(res => res.json())
            .then(data => {
                bookedSeatsList = data.seats || [];
                renderSeatGrid();
                updateInvoice();
            })
            .catch(err => {
                console.error("Error fetching booked seats:", err);
                bookedSeatsList = [];
                renderSeatGrid();
                updateInvoice();
            });
    }

    // Create a 4x5 seat layout grid
    function renderSeatGrid() {
        seatGrid.innerHTML = '';
        const rows = ['A', 'B', 'C', 'D'];
        const cols = [1, 2, 3, 4, 5];

        rows.forEach(row => {
            cols.forEach(col => {
                const seatId = `${row}${col}`;
                const seatBtn = document.createElement('button');
                seatBtn.type = 'button';
                seatBtn.className = 'seat';
                seatBtn.innerText = seatId;
                seatBtn.setAttribute('data-seat-id', seatId);

                // Check status
                if (bookedSeatsList.includes(seatId)) {
                    seatBtn.classList.add('booked');
                    seatBtn.disabled = true;
                } else if (selectedSeats.includes(seatId)) {
                    seatBtn.classList.add('selected');
                } else {
                    seatBtn.classList.add('available');
                }

                // Click event
                seatBtn.addEventListener('click', () => {
                    if (seatBtn.classList.contains('booked')) return;

                    if (seatBtn.classList.contains('selected')) {
                        seatBtn.classList.remove('selected');
                        seatBtn.classList.add('available');
                        selectedSeats = selectedSeats.filter(s => s !== seatId);
                    } else {
                        seatBtn.classList.remove('available');
                        seatBtn.classList.add('selected');
                        selectedSeats.push(seatId);
                    }
                    updateInvoice();
                });

                seatGrid.appendChild(seatBtn);
            });
        });
    }

    // Update Billing details & Form hidden values
    function updateInvoice() {
        // Display details
        invoiceMovie.innerText = selectedMovieTitle || '-';
        
        if (selectedDate && selectedTime) {
            invoiceDateTime.innerText = `${selectedDate} | ${selectedTime}`;
        } else {
            invoiceDateTime.innerText = '-';
        }

        if (selectedSeats.length > 0) {
            invoiceSeats.innerText = selectedSeats.join(', ');
        } else {
            invoiceSeats.innerText = 'None';
        }

        // Calculation
        const subtotalVal = selectedSeats.length * TICKET_PRICE;
        const gstVal = subtotalVal * 0.18;
        const totalVal = subtotalVal + gstVal;

        invoiceSubtotal.innerText = `INR ${subtotalVal.toFixed(2)}`;
        invoiceGst.innerText = `INR ${gstVal.toFixed(2)}`;
        invoiceTotal.innerText = `INR ${totalVal.toFixed(2)}`;

        // Button state
        if (selectedSeats.length > 0) {
            checkoutBtn.disabled = false;
        } else {
            checkoutBtn.disabled = true;
        }

        // Form Inputs
        formMovieId.value = selectedMovieId;
        formShowDate.value = selectedDate;
        formShowTime.value = selectedTime;
        formSelectedSeats.value = selectedSeats.join(',');
    }

    // Initial Trigger
    updateBookingData();
});
