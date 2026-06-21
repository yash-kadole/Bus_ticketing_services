import React, { useState } from 'react';
import apiClient from '../api/client';

const BookingCard = ({ booking, onCancelSuccess }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const formatDateTime = (isoString) => {
    const options = { 
      weekday: 'short', 
      month: 'short', 
      day: 'numeric', 
      hour: '2-digit', 
      minute: '2-digit' 
    };
    return new Date(isoString).toLocaleDateString('en-US', options);
  };

  const handleCancel = async () => {
    if (!window.confirm('Are you sure you want to cancel this booking?')) {
      return;
    }
    setLoading(true);
    setError('');

    try {
      const response = await apiClient.patch(`/bookings/${booking.id}/cancel`);
      if (onCancelSuccess) {
        onCancelSuccess(response.data);
      }
    } catch (err) {
      const errorMsg = err.response?.data?.message || 'Failed to cancel booking';
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const bus = booking.bus;

  return (
    <div className={`booking-card ${booking.status.toLowerCase()}`}>
      <div className="booking-card-header">
        <div className="ticket-id">Ticket ID: #{booking.id}</div>
        <span className={`status-badge ${booking.status.toLowerCase()}`}>
          {booking.status}
        </span>
      </div>

      {error && <div className="alert alert-danger size-sm">{error}</div>}

      <div className="booking-passenger-info">
        <div className="passenger-row">
          <span className="p-label">Passenger:</span>
          <span className="p-value">{booking.passenger_name} ({booking.passenger_age} yrs)</span>
        </div>
        <div className="passenger-row">
          <span className="p-label">Booked On:</span>
          <span className="p-value">{formatDateTime(booking.booked_at)}</span>
        </div>
      </div>

      {bus ? (
        <div className="booking-bus-details">
          <div className="bus-route-summary">
            <strong>{bus.name}</strong> ({bus.bus_type})
            <div className="route-text">
              {bus.origin} ➔ {bus.destination}
            </div>
            <div className="dep-time">
              Departure: {formatDateTime(bus.departure_time)}
            </div>
          </div>
        </div>
      ) : (
        <div className="booking-bus-details">
          <span className="text-muted">Bus details unavailable</span>
        </div>
      )}

      <div className="booking-card-footer">
        <div className="booking-price">
          Total Price: <strong>₹{booking.total_price}</strong>
        </div>

        {booking.status === 'Confirmed' && (
          <button 
            onClick={handleCancel} 
            className="btn btn-danger btn-sm"
            disabled={loading}
          >
            {loading ? 'Cancelling...' : 'Cancel Booking'}
          </button>
        )}
      </div>
    </div>
  );
};

export default BookingCard;
