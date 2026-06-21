import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import apiClient from '../api/client';
import BookingCard from '../components/BookingCard';

const BookingHistory = () => {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    fetchBookings();
  }, []);

  const fetchBookings = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await apiClient.get('/bookings/me');
      setBookings(response.data.bookings);
    } catch (err) {
      setError('Failed to fetch booking history. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleCancelSuccess = (updatedBooking) => {
    // Dynamically replace the booking item with its updated cancelled state
    setBookings((prevBookings) =>
      prevBookings.map((b) => (b.id === updatedBooking.id ? updatedBooking : b))
    );
    setSuccess(`Ticket ID #${updatedBooking.id} cancelled successfully. Refund processed to your account.`);
    
    // Auto clear alert
    setTimeout(() => {
      setSuccess('');
    }, 5000);
  };

  return (
    <div className="bookings-container">
      <div className="bookings-header-row">
        <h2>My Booking History</h2>
        <Link to="/" className="btn btn-secondary btn-sm">➔ Book New Journey</Link>
      </div>

      {success && <div className="alert alert-success">{success}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      {loading ? (
        <div className="loading-spinner-container">
          <div className="spinner"></div>
          <p>Retrieving your ticket histories...</p>
        </div>
      ) : bookings.length === 0 ? (
        <div className="empty-results-card">
          <span className="empty-icon">🎫</span>
          <h3>No Bookings Found</h3>
          <p>You have not booked any bus journeys yet. Find routes and buy tickets today.</p>
          <Link to="/" className="btn btn-primary">Find Buses</Link>
        </div>
      ) : (
        <div className="bookings-layout-grid">
          {bookings.map((booking) => (
            <BookingCard 
              key={booking.id} 
              booking={booking} 
              onCancelSuccess={handleCancelSuccess} 
            />
          ))}
        </div>
      )}
    </div>
  );
};

export default BookingHistory;
