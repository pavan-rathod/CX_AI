import React from "react";
import { Box, CircularProgress, Typography } from "@mui/material";

const LoadingSpinner = ({ message = "Loading..." }) => (
    <Box sx={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "60vh", gap: 2 }}>
        <CircularProgress size={48} thickness={3} sx={{ color: "#4f46e5" }} />
        <Typography color="text.secondary">{message}</Typography>
    </Box>
);

export default LoadingSpinner;
