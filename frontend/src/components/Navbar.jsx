import React, { useContext } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AuthContext } from '../context/AuthContext';

const Navbar = () => {
  const { user, logout } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <nav className="navbar">
      <div className="navbar-container">
        <Link to={user?.role === 'admin' ? '/admin' : '/'} className="navbar-brand">
          <span className="emoji">🚌</span>
          <span className="brand-text">AI Bus Lines</span>
        </Link>
        
        <div className="navbar-links">
          {user ? (
            <>
              {user.role === 'customer' ? (
                <>
                  <Link to="/" className="nav-link">Search Buses</Link>
                  <Link to="/bookings" className="nav-link">My Bookings</Link>
                </>
              ) : (
                <>
                  <Link to="/admin" className="nav-link">Admin Dashboard</Link>
                </>
              )}
              
              <div className="user-profile">
                <span className="user-email">{user.email}</span>
                <span className="role-badge">{user.role}</span>
                <button onClick={handleLogout} className="btn btn-secondary btn-sm">Logout</button>
              </div>
            </>
          ) : (
            <>
              <Link to="/login" className="nav-link">Login</Link>
              <Link to="/register" className="btn btn-primary btn-sm">Register</Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
};

export default Navbar;
