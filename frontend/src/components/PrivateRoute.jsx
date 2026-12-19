import { Navigate } from "react-router-dom";
import { isLoggedIn } from "../api/api";

// A page opens only with a login that is still valid; otherwise go to the login page.
export default function PrivateRoute({ children }) {
  return isLoggedIn() ? children : <Navigate to="/login" replace />;
}
