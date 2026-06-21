import React, { useState, useEffect } from 'react';
import apiClient from '../api/client';
import BusCard from '../components/BusCard';

const CustomerHome = () => {
  const [query, setQuery] = useState('');
  const [buses, setBuses] = useState([]);
  const [extractedIntent, setExtractedIntent] = useState(null);
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  // Fetch all active buses on component mount by default
  useEffect(() => {
    fetchDefaultBuses();
  }, []);

  const fetchDefaultBuses = async () => {
    setInitialLoading(true);
    setError('');
    try {
      const response = await apiClient.get('/buses');
      setBuses(response.data.buses);
      setExtractedIntent(null);
    } catch (err) {
      setError('Failed to fetch buses. Make sure the backend server is running.');
    } finally {
      setInitialLoading(false);
    }
  };

  const handleSearchSubmit = async (e) => {
    e.preventDefault();
    if (!query.trim()) {
      fetchDefaultBuses();
      return;
    }
    setLoading(true);
    setError('');
    setSuccessMessage('');

    try {
      const response = await apiClient.post('/search/nl', { query });
      setBuses(response.data.results);
      setExtractedIntent(response.data.extracted_intent);
    } catch (err) {
      setError(err.response?.data?.message || 'Search execution failed');
    } finally {
      setLoading(false);
    }
  };

  const handleClearSearch = () => {
    setQuery('');
    fetchDefaultBuses();
  };

  const handleBookingSuccess = (newBooking) => {
    setSuccessMessage(`Success! Ticket booked for ${newBooking.passenger_name} (Seat ID: #${newBooking.id}) on ${newBooking.bus?.name || 'Bus'}.`);
    
    // Smooth scroll to top to view success message
    window.scrollTo({ top: 0, behavior: 'smooth' });

    // Refresh seat counts
    if (query.trim()) {
      // Re-trigger search to update state
      reTriggerSearch();
    } else {
      fetchDefaultBuses();
    }
  };

  const reTriggerSearch = async () => {
    try {
      const response = await apiClient.post('/search/nl', { query });
      setBuses(response.data.results);
    } catch (err) {
      console.error("Failed to re-trigger search", err);
    }
  };

  return (
    <div className="home-container">
      {/* Banner / Search Section */}
      <section className="search-banner">
        <div className="banner-content">
          <h1>Where would you like to go today?</h1>
          <p>Book bus tickets instantly using our AI-powered natural language search.</p>
          
          <form onSubmit={handleSearchSubmit} className="nl-search-form">
            <div className="search-input-wrapper">
              <span className="search-icon">🔍</span>
              <input
                type="text"
                placeholder="e.g. Hyderabad to Bangalore tomorrow morning by AC bus..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                disabled={loading}
              />
              {query && (
                <button type="button" onClick={handleClearSearch} className="clear-btn">✕</button>
              )}
            </div>
            <button type="submit" className="btn btn-primary btn-lg" disabled={loading}>
              {loading ? 'Searching...' : 'Search'}
            </button>
          </form>
          
          <div className="search-suggestions">
            <span className="sug-label">Try:</span>
            <button onClick={() => { setQuery('mumbai to pune today'); }} className="sug-link">"mumbai to pune today"</button>
            <button onClick={() => { setQuery('AC sleeper to Bangalore under 1600'); }} className="sug-link">"AC sleeper to Bangalore under 1600"</button>
            <button onClick={() => { setQuery('Hyderabad to Bangalore tomorrow morning'); }} className="sug-link">"Hyderabad to Bangalore tomorrow morning"</button>
          </div>
        </div>
      </section>

      {/* Main content grid */}
      <div className="main-content-layout">
        {successMessage && (
          <div className="alert alert-success alert-dismissible">
            {successMessage}
            <button onClick={() => setSuccessMessage('')} className="close-alert-btn">✕</button>
          </div>
        )}

        {error && <div className="alert alert-danger">{error}</div>}

        {/* Explainable AI Intent Card */}
        {extractedIntent && (
          <div className="intent-explainer-card">
            <div className="explainer-header">
              <span className="ai-icon">🤖</span>
              <h3>AI Intent Extractor Output</h3>
            </div>
            <p className="explainer-subtitle">Here is how the AI model understood and structured your search query:</p>
            <div className="intent-grid">
              <div className="intent-item">
                <span className="intent-key">Origin</span>
                <span className="intent-val">{extractedIntent.origin || 'Anywhere'}</span>
              </div>
              <div className="intent-item">
                <span className="intent-key">Destination</span>
                <span className="intent-val">{extractedIntent.destination || 'Anywhere'}</span>
              </div>
              <div className="intent-item">
                <span className="intent-key">Travel Date</span>
                <span className="intent-val">{extractedIntent.date || 'Any Date'}</span>
              </div>
              <div className="intent-item">
                <span className="intent-key">Time Slot</span>
                <span className="intent-val capitalize">{extractedIntent.time_preference || 'Any Time'}</span>
              </div>
              <div className="intent-item">
                <span className="intent-key">Bus Type</span>
                <span className="intent-val">{extractedIntent.bus_type || 'Any Class'}</span>
              </div>
              <div className="intent-item">
                <span className="intent-key">Max Budget</span>
                <span className="intent-val">{extractedIntent.max_price ? `₹${extractedIntent.max_price}` : 'No Limit'}</span>
              </div>
            </div>
            <div className="explainer-footer">
              Showing {buses.length} results matching these extracted filters.
            </div>
          </div>
        )}

        {/* Bus List Results */}
        <div className="results-section">
          <h2>
            {query.trim() ? 'Search Results' : 'All Available Bus Routes'}
            <span className="results-count">({buses.length} services found)</span>
          </h2>

          {initialLoading ? (
            <div className="loading-spinner-container">
              <div className="spinner"></div>
              <p>Loading bus itineraries...</p>
            </div>
          ) : buses.length === 0 ? (
            <div className="empty-results-card">
              <span className="empty-icon">📭</span>
              <h3>No Buses Found</h3>
              <p>We couldn't find any active buses matching your criteria. Try adjusting your query or budget filters.</p>
              <button onClick={handleClearSearch} className="btn btn-secondary">Reset Filters</button>
            </div>
          ) : (
            <div className="bus-cards-grid">
              {buses.map((bus) => (
                <BusCard 
                  key={bus.id} 
                  bus={bus} 
                  onBookingSuccess={handleBookingSuccess} 
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default CustomerHome;
