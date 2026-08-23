import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import RegisterMember from "./pages/RegisterMember";
import Members from "./pages/Members";
import Alerts from "./pages/Alerts";
import Navbar from "./components/Navbar";
import PrivateRoute from "./components/PrivateRoute";
import Register from "./pages/Register";

export default function App() {
  return (
    <Router>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/" element={<PrivateRoute><Navbar /><Dashboard /></PrivateRoute>} />
        <Route path="/register" element={<PrivateRoute><Navbar /><RegisterMember /></PrivateRoute>} />
        <Route path="/members" element={<PrivateRoute><Navbar /><Members /></PrivateRoute>} />
        <Route path="/alerts" element={<PrivateRoute><Navbar /><Alerts /></PrivateRoute>} />
        <Route path="/signup" element={<Register />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </Router>
  );
}
