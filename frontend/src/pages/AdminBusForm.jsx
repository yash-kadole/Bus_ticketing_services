import React, { useState, useEffect } from 'react';
import { useNavigate, useParams, Link } from 'react-router-dom';
import apiClient from '../api/client';

const AdminBusForm = () => {
  const { id } = useParams();
  const isEditMode = !!id;
  
  const [name, setName] = useState('');
  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [departureTime, setDepartureTime] = useState('');
  const [busType, setBusType] = useState('AC');
  const [totalSeats, setTotalSeats] = useState('');
  const [price, setPrice] = useState('');
  const [isActive, setIsActive] = useState(true);

  const [loading, setLoading] = useState(false);
  const [fetchLoading, setFetchLoading] = useState(false);
  const [error, setError] = useState('');

  const navigate = useNavigate();

  useEffect(() => {
    if (isEditMode) {
      fetchBusDetails();
    }
  }, [id]);

  const fetchBusDetails = async () => {
    setFetchLoading(true);
    setError('');
    try {
      const response = await apiClient.get(`/buses/${id}`);
      const bus = response.data;
      
      setName(bus.name);
      setOrigin(bus.origin);
      setDestination(bus.destination);
      setBusType(bus.bus_type);
      setTotalSeats(bus.total_seats.toString());
      setPrice(bus.price.toString());
      setIsActive(bus.is_active);
      
      // Convert standard ISO UTC format to local datetime-local input format: "YYYY-MM-DDTHH:MM"
      if (bus.departure_time) {
        const dateObj = new Date(bus.departure_time);
        // Offset time manually to get the local time representation in ISO format
        const offset = dateObj.getTimezoneOffset();
        const localDate = new Date(dateObj.getTime() - (offset * 60 * 1000));
        setDepartureTime(localDate.toISOString().substring(0, 16));
      }
    } catch (err) {
      setError('Failed to load bus details. It may have been deleted.');
    } finally {
      setFetchLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name || !origin || !destination || !departureTime || !totalSeats || !price) {
      setError('Please fill in all required fields');
      return;
    }
    
    setError('');
    setLoading(true);

    const payload = {
      name,
      origin,
      destination,
      departure_time: new Date(departureTime).toISOString(),
      bus_type: busType,
      total_seats: parseInt(totalSeats),
      price: parseFloat(price),
    };

    if (isEditMode) {
      payload.is_active = isActive;
    }

    try {
      if (isEditMode) {
        await apiClient.put(`/buses/${id}`, payload);
      } else {
        await apiClient.post('/buses', payload);
      }
      navigate('/admin');
    } catch (err) {
      const errorMsg = err.response?.data?.message || 'Failed to save bus details. Validate input parameters.';
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  if (fetchLoading) {
    return (
      <div className="loading-spinner-container">
        <div className="spinner"></div>
        <p>Loading service specifications...</p>
      </div>
    );
  }

  return (
    <div className="form-page-container">
      <div className="form-card">
        <div className="form-header">
          <h2>{isEditMode ? `Edit Bus Service #${id}` : 'Create New Bus Service'}</h2>
          <p>{isEditMode ? 'Modify timing, price, or details of this run.' : 'Fill in coordinates and schedules to release a new service.'}</p>
        </div>

        {error && <div className="alert alert-danger">{error}</div>}

        <form onSubmit={handleSubmit} className="admin-form">
          <div className="form-group">
            <label htmlFor="name">Bus / Operator Name</label>
            <input
              type="text"
              id="name"
              placeholder="e.g. Express 101"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              disabled={loading}
            />
          </div>

          <div className="form-row">
            <div className="form-group col">
              <label htmlFor="origin">Origin City</label>
              <input
                type="text"
                id="origin"
                placeholder="e.g. Hyderabad"
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
                required
                disabled={loading}
              />
            </div>
            <div className="form-group col">
              <label htmlFor="destination">Destination City</label>
              <input
                type="text"
                id="destination"
                placeholder="e.g. Bangalore"
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
                required
                disabled={loading}
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group col">
              <label htmlFor="departureTime">Departure Date & Time</label>
              <input
                type="datetime-local"
                id="departureTime"
                value={departureTime}
                onChange={(e) => setDepartureTime(e.target.value)}
                required
                disabled={loading}
              />
            </div>
            <div className="form-group col">
              <label htmlFor="busType">Class Type</label>
              <select
                id="busType"
                value={busType}
                onChange={(e) => setBusType(e.target.value)}
                disabled={loading}
              >
                <option value="AC">AC</option>
                <option value="Non-AC">Non-AC</option>
                <option value="Sleeper">Sleeper</option>
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group col">
              <label htmlFor="totalSeats">Total Seat Capacity</label>
              <input
                type="number"
                id="totalSeats"
                min="1"
                placeholder="e.g. 40"
                value={totalSeats}
                onChange={(e) => setTotalSeats(e.target.value)}
                required
                disabled={loading}
              />
            </div>
            <div className="form-group col">
              <label htmlFor="price">Ticket Price (₹)</label>
              <input
                type="number"
                id="price"
                min="0.01"
                step="0.01"
                placeholder="e.g. 950.00"
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                required
                disabled={loading}
              />
            </div>
          </div>

          {isEditMode && (
            <div className="form-group checkbox-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={isActive}
                  onChange={(e) => setIsActive(e.target.checked)}
                  disabled={loading}
                />
                Active (suspends booking and listings if unchecked)
              </label>
            </div>
          )}

          <div className="form-actions-row">
            <Link to="/admin" className="btn btn-secondary" style={{ marginRight: '10px' }}>Cancel</Link>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Saving...' : 'Save Bus Service'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default AdminBusForm;
