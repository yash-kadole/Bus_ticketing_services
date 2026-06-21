import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';

// Components
import Navbar from './components/Navbar';
import ProtectedRoute from './components/ProtectedRoute';

// Pages
import Login from './pages/Login';
import Register from './pages/Register';
import CustomerHome from './pages/CustomerHome';
import BookingHistory from './pages/BookingHistory';
import AdminDashboard from './pages/AdminDashboard';
import AdminBusForm from './pages/AdminBusForm';

// Styles
import './index.css';

function App() {
  return (
    <AuthProvider>
      <Router>
        <Routes>
          {/* Public Auth Routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Customer Portal Protected Routes */}
          <Route
            path="/"
            element={
              <ProtectedRoute allowedRoles={['customer']}>
                <div className="app-layout">
                  <Navbar />
                  <main className="app-main-content">
                    <CustomerHome />
                  </main>
                </div>
              </ProtectedRoute>
            }
          />
          <Route
            path="/bookings"
            element={
              <ProtectedRoute allowedRoles={['customer']}>
                <div className="app-layout">
                  <Navbar />
                  <main className="app-main-content">
                    <BookingHistory />
                  </main>
                </div>
              </ProtectedRoute>
            }
          />

          {/* Admin Portal Protected Routes */}
          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <div className="app-layout">
                  <Navbar />
                  <main className="app-main-content">
                    <AdminDashboard />
                  </main>
                </div>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/buses/new"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <div className="app-layout">
                  <Navbar />
                  <main className="app-main-content">
                    <AdminBusForm />
                  </main>
                </div>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/buses/edit/:id"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <div className="app-layout">
                  <Navbar />
                  <main className="app-main-content">
                    <AdminBusForm />
                  </main>
                </div>
              </ProtectedRoute>
            }
          />

          {/* Catch-all Redirect */}
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;
