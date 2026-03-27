import { NavLink, useNavigate } from "react-router-dom";

export default function Navbar({ user, onLogout }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    onLogout();
    navigate("/login");
  };

  return (
    <nav className="navbar">
      <div className="nav-brand">
        <span className="nav-logo">🌫️</span>
        <span className="nav-title">Delhi Air Health</span>
      </div>

      <div className="nav-links">
        <NavLink to="/route-planner" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>
          🗺️ Route Planner
        </NavLink>
        <NavLink to="/civic-dashboard" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>
          📊 Civic Dashboard
        </NavLink>
        <NavLink to="/prediction" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>
          📈 AQI Prediction
        </NavLink>
      </div>

      <div className="nav-user">
        {user && (
          <>
            <span className="nav-username">{user.name}</span>
            <span className="nav-role">{user.role === "civic_official" ? "👔 Official" : "👤 Citizen"}</span>
            <button className="btn btn-sm" onClick={handleLogout}>Logout</button>
          </>
        )}
      </div>
    </nav>
  );
}
