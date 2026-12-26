import React from "react";
import { Snackbar, Alert } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { hideSnackbar } from "../../store/slices/uiSlice";

const SnackbarAlert = () => {
    const dispatch = useDispatch();
    const { open, message, severity } = useSelector((s) => s.ui.snackbar);
    return (
        <Snackbar open={open} autoHideDuration={4000}
            onClose={() => dispatch(hideSnackbar())}
            anchorOrigin={{ vertical:"bottom", horizontal:"right" }}
        >
            <Alert onClose={() => dispatch(hideSnackbar())} severity={severity} variant="filled" sx={{ borderRadius: 2 }}>
                {message}
            </Alert>
        </Snackbar>
    );
};

export default SnackbarAlert;