import React from "react";
import { Box, Typography, Button } from "@mui/material";
import { useNavigate } from "react-router-dom";
import { useSelector } from "react-redux";
import { roleHomePath } from "../../utils/helpers";

const NotFoundPage = () => {
    const navigate = useNavigate();
    const { user } = useSelector((s) => s.auth);
    return (
        <Box sx={{ textAlign:"center", py:10 }}>
            <Typography variant="h1" fontWeight={800} sx={{ fontSize:80, color:"#e2e8f0" }}>404</Typography>
            <Typography variant="h5" fontWeight={600} mb={1}>Page not found</Typography>
            <Typography color="text.secondary" mb={3}>This page doesn&apos;t exist or you don&apos;t have access.</Typography>
            <Button variant="contained" onClick={() => navigate(roleHomePath(user?.role))}>
                Back to Dashboard 
            </Button>
        </Box>
    );
};

export default NotFoundPage;