// -------------------------------
// PROTECTED ROUTE
// -------------------------------
import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useSelector } from "react-redux";
import { roleHomePath } from "../../utils/helpers";

const ProtectedRoute = ({ children, allowedRoles }) => {
    const { user, token, initialized } = useSelector((s) => s.auth);
    const location = useLocation();

    if (!initialized) return null; // wait for fetchMe to complete

    if (!token || !user) {
        return <Navigate to="/login" state={{ from: location }} replace />;
    }

    // Signed in but not allowed here: send them to their own dashboard
    if (allowedRoles && !allowedRoles.includes(user.role)) {
        return <Navigate to={roleHomePath(user.role)} replace />;
    }

    return children;
};

export default ProtectedRoute;
