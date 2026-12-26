import { configureStore } from "@reduxjs/toolkit";
import authReducer from "./slices/authSlice";
import feedbackReducer from "./slices/feedbackSlice";
import dashboardReducer from "./slices/dashboardSlice";
import uiReducer from './slices/uiSlice';

export const store = configureStore({
    reducer: {
        auth: authReducer,
        feedback: feedbackReducer,
        dashboard: dashboardReducer,
        ui: uiReducer,
    },
});