import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import api from "../../services/api";

export const login = createAsyncThunk("auth/login", async (credentials, { rejectWithValue }) => {
    try {
        const { data } = await api.post("/auth/login", credentials);
        localStorage.setItem("access_token", data.data.access_token);
        localStorage.setItem("refresh_token", data.data.refresh_token);
        return data.data;
    } catch (err) {
        return rejectWithValue(err.response?.data?.message || "Login failed");
    }
});

export const register = createAsyncThunk("auth/register", async (payload, { rejectWithValue }) => {
    try {
        const { data } = await api.post("/auth/register", payload);
        localStorage.setItem("access_token", data.data.access_token);
        localStorage.setItem("refresh_token", data.data.refresh_token);
        return data.data;
    } catch (err) {
        return rejectWithValue(err.response?.data?.message || "Registration failed");
    }
});

export const fetchMe = createAsyncThunk("auth/fetchMe", async (_, { rejectWithValue }) => {
    try {
        const { data } = await api.get("/auth/me");
        return data.data;
    } catch (err) {
        return rejectWithValue("Session expired");
    }
});

const authSlice = createSlice({
    name: "auth",
    initialState: {
        user: null,
        token: localStorage.getItem("access_token"),
        loading: false,
        error: null,
        initialized: false,
    },
    reducers: {
        logout(state) {
            state.user = null;
            state.token = null;
            localStorage.removeItem("access_token");
            localStorage.removeItem("refresh_token");
        },
        clearError(state) { state.error = null; },
    },
    extraReducers: (builder) => {
        const pending = (state) => { state.loading = true; state.error = null; };
        const rejected = (state, { payload }) => { state.loading = false; state.error = payload; };

        builder 
            .addCase(login.pending, pending)
            .addCase(login.fulfilled, (state, {payload}) => {
                state.loading = false;
                state.user = payload.user;
                state.token = payload.access_token;
            })
            .addCase(login.rejected, rejected)

            .addCase(register.pending, pending)
            .addCase(register.fulfilled, (state, {payload}) => {
                state.loading = false;
                state.user = payload.user;
                state.token = payload.access_token;
            })
            .addCase(register.rejected, rejected)

            .addCase(fetchMe.pending, pending)
            .addCase(fetchMe.fulfilled, (state, {payload}) => {
                state.loading = false;
                state.user = payload.user;
                state.initialized = true;
            })
            .addCase(fetchMe.rejected, (state) => {
                state.loading = false;
                state.token = null;
                state.initialized = true;
                localStorage.removeItem("access_token");
            });
    },
});

export const { logout, clearError } = authSlice.actions;
export default authSlice.reducer;

