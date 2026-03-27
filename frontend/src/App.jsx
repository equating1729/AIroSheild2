import { useState, useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Navbar from "./components/Navbar";
import LoginPage from "./pages/LoginPage";
import RoutePlannerPage from "./pages/RoutePlannerPage";
import CivicDashboardPage from "./pages/CivicDashboardPage";
import PredictionPage from "./pages/PredictionPage";
import "leaflet/dist/leaflet.css";
import "./App.css";

export default function App() {
  const [user, setUser] = useState(null);

  useEffect(() => {
    const stored = localStorage.getItem("user");
    if (stored) {
      try { setUser(JSON.parse(stored)); } catch { /* ignore */ }
    }
  }, []);

  const handleLogin = (userData) => setUser(userData);
  const handleLogout = () => setUser(null);

  return (
    <BrowserRouter>
      {user && <Navbar user={user} onLogout={handleLogout} />}
      <div className="app">
        <Routes>
          <Route path="/login" element={
            user ? <Navigate to="/route-planner" /> : <LoginPage onLogin={handleLogin} />
          } />
          <Route path="/route-planner" element={
            user ? <RoutePlannerPage /> : <Navigate to="/login" />
          } />
          <Route path="/civic-dashboard" element={
            user ? <CivicDashboardPage /> : <Navigate to="/login" />
          } />
          <Route path="/prediction" element={
            user ? <PredictionPage /> : <Navigate to="/login" />
          } />
          <Route path="*" element={<Navigate to={user ? "/route-planner" : "/login"} />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
