// -------------------------------
// Root router + role-based routing
// -------------------------------
import React, { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { ThemeProvider } from "@mui/material/styles";
import { CssBaseline } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { theme } from "./theme";
import { fetchMe } from "./store/slices/authSlice";
import { AGENT_ROLES, EXECUTIVE_ROLES, LEADER_ROLES, roleHomePath } from "./utils/helpers";

// Auth pages
import LoginPage from "./pages/auth/LoginPage";
import RegisterPage from "./pages/auth/RegisterPage";

// Layout + guard
import DashboardLayout from "./pages/dashboard/DashboardLayout";
import ProtectedRoute from "./components/common/ProtectedRoute";

// Dashboards
import CustomerDashboard from "./components/dashboards/customer/CustomerDashboard";
import AgentDashboard from "./components/dashboards/agent/AgentDashboard";
import LeaderDashboard from "./components/dashboards/leader/LeaderDashboard";
import ExecutiveDashboard from "./components/dashboards/executive/ExecutiveDashboard";

// Other pages
import FeedbackPage from "./pages/dashboard/FeedbackPage";
import TicketsPage from "./pages/dashboard/TicketsPage";
import KnowledgeBasePage from "./pages/dashboard/KnowledgeBasePage";
import SettingsPage from "./pages/dashboard/SettingsPage";
import InsightsPage from "./pages/dashboard/InsightsPage";
import InsightDetailPage from "./pages/dashboard/InsightDetailPage";
import NotFoundPage from "./pages/dashboard/NotFoundPage";

function AppRoutes() {
    const { user, initialized } = useSelector((s) => s.auth);

    if (!initialized) return null; // bootstrap auth before rendering routes

    const home = user ? roleHomePath(user.role) : "/login";

    return (
        <Routes>
            {/* Public */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* Root redirect */}
            <Route path="/" element={<Navigate to={home} replace />} />

            {/* Protected app */}
            <Route
                path="/dashboard/*"
                element={
                    <ProtectedRoute>
                        <DashboardLayout>
                            <Routes>
                                <Route index element={<Navigate to={home} replace />} />

                                <Route path="customer" element={<CustomerDashboard />} />

                                <Route path="agent" element={
                                    <ProtectedRoute allowedRoles={AGENT_ROLES}><AgentDashboard /></ProtectedRoute>
                                } />
                                <Route path="leader" element={
                                    <ProtectedRoute allowedRoles={LEADER_ROLES}><LeaderDashboard /></ProtectedRoute>
                                } />
                                <Route path="executive" element={
                                    <ProtectedRoute allowedRoles={EXECUTIVE_ROLES}><ExecutiveDashboard /></ProtectedRoute>
                                } />

                                <Route path="feedback" element={<FeedbackPage />} />
                                <Route path="tickets" element={<TicketsPage />} />
                                <Route path="kb" element={
                                    <ProtectedRoute allowedRoles={AGENT_ROLES}><KnowledgeBasePage /></ProtectedRoute>
                                } />
                                <Route path="insights" element={
                                    <ProtectedRoute allowedRoles={LEADER_ROLES}><InsightsPage /></ProtectedRoute>
                                } />
                                <Route path="insights/:runId" element={
                                    <ProtectedRoute allowedRoles={LEADER_ROLES}><InsightDetailPage /></ProtectedRoute>
                                } />
                                <Route path="settings" element={<SettingsPage />} />

                                <Route path="*" element={<NotFoundPage />} />
                            </Routes>
                        </DashboardLayout>
                    </ProtectedRoute>
                }
            />

            {/* Catch-all */}
            <Route path="*" element={<NotFoundPage />} />
        </Routes>
    );
}

function App() {
    const dispatch = useDispatch();

    useEffect(() => {
        // Re-hydrate the user from the stored token on every page load
        if (localStorage.getItem("access_token")) {
            dispatch(fetchMe());
        } else {
            // No token: mark auth as initialised so the routes render
            dispatch({ type: "auth/fetchMe/rejected" });
        }
    }, [dispatch]);

    return (
        <ThemeProvider theme={theme}>
            <CssBaseline />
            <BrowserRouter>
                <AppRoutes />
            </BrowserRouter>
        </ThemeProvider>
    );
}

export default App;
