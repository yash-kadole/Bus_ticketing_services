import React, { useState } from 'react';
import apiClient from '../api/client';

const BusCard = ({ bus, onBookingSuccess }) => {
  const [isBooking, setIsBooking] = useState(false);
  const [passengerName, setPassengerName] = useState('');
  const [passengerAge, setPassengerAge] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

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

  const handleBookSubmit = async (e) => {
    e.preventDefault();
    if (!passengerName.trim() || !passengerAge) {
      setError('Please fill in all fields');
      return;
    }
    setError('');
    setLoading(true);

    try {
      const response = await apiClient.post('/bookings', {
        bus_id: bus.id,
        passenger_name: passengerName,
        passenger_age: parseInt(passengerAge),
      });
      
      // Reset form
      setPassengerName('');
      setPassengerAge('');
      setIsBooking(false);
      
      // Notify parent list to update remaining seats and show success
      if (onBookingSuccess) {
        onBookingSuccess(response.data);
      }
    } catch (err) {
      const errorMsg = err.response?.data?.message || 'Failed to book ticket';
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={`bus-card ${bus.match_score ? 'has-score' : ''}`}>
      {bus.match_score !== undefined && (
        <div className={`match-badge score-${Math.floor(bus.match_score / 10) * 10}`}>
          🤖 Match Score: {bus.match_score}%
        </div>
      )}
      
      <div className="bus-card-header">
        <h3 className="bus-name">{bus.name}</h3>
        <span className="bus-type-badge">{bus.bus_type}</span>
      </div>

      <div className="bus-route-details">
        <div className="route-point">
          <span className="label">Origin</span>
          <span className="value">{bus.origin}</span>
        </div>
        <div className="route-arrow">➔</div>
        <div className="route-point">
          <span className="label">Destination</span>
          <span className="value">{bus.destination}</span>
        </div>
      </div>

      <div className="bus-meta-grid">
        <div className="meta-item">
          <span className="meta-label">Departure</span>
          <span className="meta-value">{formatDateTime(bus.departure_time)}</span>
        </div>
        <div className="meta-item text-right">
          <span className="meta-label">Available Seats</span>
          <span className={`meta-value seats-count ${bus.available_seats < 5 ? 'critical' : ''}`}>
            {bus.available_seats} / {bus.total_seats}
          </span>
        </div>
      </div>

      <hr className="divider" />

      <div className="bus-card-footer">
        <div className="price-tag">
          <span className="currency">₹</span>
          <span className="price-val">{bus.price}</span>
        </div>
        
        {!isBooking ? (
          <button 
            onClick={() => setIsBooking(true)} 
            className="btn btn-primary"
            disabled={bus.available_seats === 0}
          >
            {bus.available_seats === 0 ? 'Sold Out' : 'Book Seat'}
          </button>
        ) : (
          <button 
            onClick={() => { setIsBooking(false); setError(''); }} 
            className="btn btn-secondary"
          >
            Cancel
          </button>
        )}
      </div>

      {isBooking && (
        <form onSubmit={handleBookSubmit} className="booking-form-inline">
          <h4>Passenger Details</h4>
          {error && <div className="alert alert-danger">{error}</div>}
          
          <div className="form-group-inline">
            <input 
              type="text" 
              placeholder="Passenger Name" 
              value={passengerName}
              onChange={(e) => setPassengerName(e.target.value)}
              required
              disabled={loading}
            />
            <input 
              type="number" 
              placeholder="Age" 
              min="1" 
              max="120"
              value={passengerAge}
              onChange={(e) => setPassengerAge(e.target.value)}
              required
              disabled={loading}
            />
            <button type="submit" className="btn btn-success" disabled={loading}>
              {loading ? 'Booking...' : 'Confirm'}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};

export default BusCard;
