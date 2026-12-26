import React, { useState } from "react";
import { Box, Typography, Card, CardContent, TextField, Button, Alert, Chip, Divider } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import api, { errorMessage } from "../../services/api";
import { fetchMe } from "../../store/slices/authSlice";
import { showSnackbar } from "../../store/slices/uiSlice";

const SettingsPage = () => {
    const dispatch = useDispatch();
    const { user } = useSelector((s) => s.auth);
    const [fullName, setFullName] = useState(user?.full_name || "");
    const [password, setPassword] = useState("");
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState(null);

    const handleSave = async (e) => {
        e.preventDefault();
        setSaving(true);
        setError(null);
        try {
            const payload = { full_name: fullName };
            if (password) payload.password = password;
            await api.patch("/auth/me", payload);
            await dispatch(fetchMe());
            setPassword("");
            dispatch(showSnackbar({ message: "Profile updated", severity: "success" }));
        } catch (err) {
            setError(errorMessage(err, "Could not update profile"));
        } finally {
            setSaving(false);
        }
    };

    return (
        <Box sx={{ maxWidth: 560 }}>
            <Typography variant="h5" fontWeight={700} mb={3}>Settings</Typography>
            <Card>
                <CardContent sx={{ p: 3 }}>
                    <Typography variant="h6" fontWeight={600} mb={0.5}>Profile</Typography>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
                        <Typography variant="body2" color="text.secondary">{user?.email}</Typography>
                        <Chip label={user?.role?.replace("_", " ")} size="small"
                            sx={{ bgcolor: "#ede9fe", color: "#4f46e5", fontWeight: 600, fontSize: 10, textTransform: "capitalize" }} />
                    </Box>
                    <Divider sx={{ mb: 2 }} />
                    {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
                    <form onSubmit={handleSave}>
                        <TextField fullWidth label="Full name" value={fullName}
                            onChange={(e) => setFullName(e.target.value)} sx={{ mb: 2 }} />
                        <TextField fullWidth label="New password" type="password" value={password}
                            onChange={(e) => setPassword(e.target.value)} sx={{ mb: 3 }}
                            helperText="Leave blank to keep your current password (min 8 characters)" />
                        <Button type="submit" variant="contained" disabled={saving}>
                            {saving ? "Saving..." : "Save changes"}
                        </Button>
                    </form>
                </CardContent>
            </Card>
        </Box>
    );
};

export default SettingsPage;
