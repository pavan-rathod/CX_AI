import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
    palette: {
        mode: "light",
        primary: { main: "#4f46e5", light: "#818cf8", dark: "#3730a3" },
        secondary: { main: "#06b6d4", light: "#67e8f9", dark: "#0891b2"},
        success: { main: "#10b981", light: "#6ee7b7", dark: "#059669" },
        warning: { main: "#f59e0b", light: "#fcd34d", dark: "#d97706" },
        error: { main: "#ef4444", light: "#fca5a5", dark: "#dc2626" },
        background: { default: "#f8fafc", paper: "#ffffff" },
        text: { primary: "#0f172a", secondary: "#475569" },
    },
    typography: {
        fontFamily: "'Inter', sans-serif",
        h4: { fontWeight: 700 },
        h5: { fontWeight: 600 },
        h6: { fontWeight: 600 },
        subtitle1: { fontWeight: 500 },
        button: { textTransform: "none", fontWeight: 500 },
    },
    shape: { borderRadius: 12 },
    components: {
        MuiCard: {
            styleOverrides: {
                root: {
                    boxShadow: "0 1px 3px rgba(0,0,0,.08), 0 1px 2px rgba(0,0,0,.06)",
                    borderRadius: 16,              
                },
            },
        },
        MuiButton: {
            styleOverrides: {
                root: { borderRadius: 8, padding: "8px 20px" },
                containedPrimary: {
                    background: "linear-gradient(135deg,#4f46e5,#7c3aed)",
                    "&:hover": { background: "linear-gradient(135deg,#4338ca,#6d28d9)" },
                },
            },
        },
        MuiChip: {
            styleOverrides: { root: { borderRadius: 6, fontWeight: 500 } },
        },
        MuiTableCell: {
            styleOverrides: {
                head: { fontWeight: 600, background: "#f1f5f9" },
            },
        },
    },
});