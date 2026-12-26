import { createSlice } from "@reduxjs/toolkit";

const uiSlice = createSlice({
    name: "ui",
    initialState: {
        sidebarOpen: true,
        notifications: [],
        snackbar: { open: false, message: "", severity: "info" },
    },
    reducers: {
        toggleSidebar(state) { state.sidebarOpen = !state.sidebarOpen; },
        addNotification(state, { payload }) {
            state.notifications.unshift({ ...payload, id: Date.now() + Math.random(), read: false });
            if (state.notifications.length > 20) state.notifications.pop();
        },
        markAllRead(state) { state.notifications.forEach((n) => { n.read = true; }); },
        showSnackbar(state, { payload }) {
            state.snackbar = { open: true, message: payload.message, severity: payload.severity || "info" };
        },
        hideSnackbar(state) { state.snackbar.open = false; },
    },
});

export const { toggleSidebar, addNotification, markAllRead, showSnackbar, hideSnackbar } = uiSlice.actions;
export default uiSlice.reducer;
