import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import apiClient from '../api/client';

const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const navigate = useNavigate();

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await apiClient.get('/admin/dashboard');
      setStats(response.data);
    } catch (err) {
      setError('Failed to fetch dashboard metrics. Check admin permissions.');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteBus = async (busId) => {
    if (!window.confirm('Are you sure you want to suspend/delete this bus service? (Soft Delete)')) {
      return;
    }
    setError('');
    setSuccess('');

    try {
      await apiClient.delete(`/buses/${busId}`);
      setSuccess(`Bus ID #${busId} suspended successfully.`);
      // Refresh statistics and list
      fetchStats();
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to delete bus');
    }
  };

  const formatDateTime = (isoString) => {
    return new Date(isoString).toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (loading && !stats) {
    return (
      <div className="loading-spinner-container">
        <div className="spinner"></div>
        <p>Loading administrative dashboard...</p>
      </div>
    );
  }

  return (
    <div className="admin-container">
      <div className="admin-header-row">
        <h2>Admin Management Dashboard</h2>
        <div className="admin-header-actions">
          <button onClick={fetchStats} className="btn btn-secondary btn-sm" style={{ marginRight: '10px' }}>🔄 Refresh</button>
          <Link to="/admin/buses/new" className="btn btn-success btn-sm">➕ Add Bus Service</Link>
        </div>
      </div>

      {success && <div className="alert alert-success">{success}</div>}
      {error && <div className="alert alert-danger">{error}</div>}

      {/* Stats Cards Row */}
      {stats && (
        <>
          <div className="stats-grid">
            <div className="stat-card">
              <span className="stat-icon">🎟️</span>
              <div className="stat-info">
                <span className="stat-label">Bookings Today</span>
                <span className="stat-value">{stats.total_bookings_today}</span>
              </div>
            </div>
            
            <div className="stat-card">
              <span className="stat-icon">💰</span>
              <div className="stat-info">
                <span className="stat-label">Revenue Today</span>
                <span className="stat-value">₹{stats.revenue_today}</span>
              </div>
            </div>
            
            <div className="stat-card">
              <span className="stat-icon">📈</span>
              <div className="stat-info">
                <span className="stat-label">Total Revenue</span>
                <span className="stat-value">₹{stats.total_revenue_all_time}</span>
              </div>
            </div>
            
            <div className="stat-card">
              <span className="stat-icon">🚍</span>
              <div className="stat-info">
                <span className="stat-label">Active Buses</span>
                <span className="stat-value">{stats.total_active_buses}</span>
              </div>
            </div>
          </div>

          <div className="admin-reports-grid">
            {/* Top Routes */}
            <div className="report-card">
              <h3>Top Selling Routes</h3>
              {stats.top_routes.length === 0 ? (
                <p className="text-muted">No booking data available yet.</p>
              ) : (
                <ul className="top-routes-list">
                  {stats.top_routes.map((route, i) => (
                    <li key={i} className="route-item">
                      <span className="rank-num">#{i+1}</span>
                      <span className="route-name">{route.route}</span>
                      <span className="booking-count-badge">{route.booking_count} tickets</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* Recent Bookings */}
            <div className="report-card">
              <h3>Recent Confirmed Bookings</h3>
              {stats.recent_bookings.length === 0 ? (
                <p className="text-muted">No recent bookings found.</p>
              ) : (
                <div className="table-responsive">
                  <table className="admin-table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Passenger</th>
                        <th>Bus</th>
                        <th>Fare</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.recent_bookings.map((booking) => (
                        <tr key={booking.id}>
                          <td>#{booking.id}</td>
                          <td>
                            <div className="cell-main">{booking.passenger_name}</div>
                            <div className="cell-sub">{booking.passenger_age} yrs</div>
                          </td>
                          <td>
                            <div className="cell-main">{booking.bus?.name || 'Bus Service'}</div>
                            <div className="cell-sub">{booking.bus ? `${booking.bus.origin}➔${booking.bus.destination}` : ''}</div>
                          </td>
                          <td>₹{booking.total_price}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          {/* Buses by Occupancy */}
          <div className="buses-occupancy-section">
            <h3>Active Buses & Occupancy</h3>
            {stats.buses_by_occupancy.length === 0 ? (
              <div className="empty-results-card">
                <p>No active bus services registered.</p>
                <Link to="/admin/buses/new" className="btn btn-primary">Create Bus</Link>
              </div>
            ) : (
              <div className="table-responsive">
                <table className="admin-table buses-table">
                  <thead>
                    <tr>
                      <th>Bus ID</th>
                      <th>Bus Name</th>
                      <th>Route</th>
                      <th>Total Capacity</th>
                      <th>Available Seats</th>
                      <th>Occupancy %</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.buses_by_occupancy.map((bus) => (
                      <tr key={bus.bus_id}>
                        <td>#{bus.bus_id}</td>
                        <td><strong>{bus.name}</strong></td>
                        <td>{bus.route}</td>
                        <td>{bus.total_seats} seats</td>
                        <td>
                          <span className={`seats-badge ${bus.available_seats < 5 ? 'critical' : 'good'}`}>
                            {bus.available_seats} left
                          </span>
                        </td>
                        <td>
                          <div className="occupancy-progress-wrapper">
                            <span className="occupancy-val">{bus.occupancy_pct}%</span>
                            <div className="progress-bar-bg">
                              <div 
                                className={`progress-bar-fill ${bus.occupancy_pct > 80 ? 'high' : bus.occupancy_pct > 40 ? 'medium' : 'low'}`}
                                style={{ width: `${bus.occupancy_pct}%` }}
                              ></div>
                            </div>
                          </div>
                        </td>
                        <td>
                          <div className="table-actions">
                            <button 
                              onClick={() => navigate(`/admin/buses/edit/${bus.bus_id}`)}
                              className="btn btn-secondary btn-xs"
                              style={{ marginRight: '5px' }}
                            >
                              Edit
                            </button>
                            <button 
                              onClick={() => handleDeleteBus(bus.bus_id)}
                              className="btn btn-danger btn-xs"
                            >
                              Suspend
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};

export default AdminDashboard;
