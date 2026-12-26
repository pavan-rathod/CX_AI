import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../../services/api";

export const fetchCustomerDashboard = createAsyncThunk("dashboard/customer",
    async () => (await api.get("/dashboard/customer")).data.data
);

export const fetchAgentDashboard = createAsyncThunk("dashboard/agent",
    async () => (await api.get("/dashboard/agent")).data.data 
);

export const fetchLeaderDashboard = createAsyncThunk("dashboard/leader",
    async (days=7) => (await api.get("/dashboard/leader", { params:{days}})).data.data 
);

export const fetchExecutiveDashboard = createAsyncThunk("dashboard/executive",
    async (days=30) => (await api.get("/dashboard/executive", { params:{days}})).data.data
);

export const fetchTrends = createAsyncThunk("dashboard/trends",
    async (period="30d") => (await api.get("/dashboard/analytics/trends", { params:{period}})).data.data 
);

const dashboardSlice = createSlice({
    name: "dashboard",
    initialState: {
        customer: null, agent: null, leader: null, executive: null, trends: null, loading: false, error: null,
    },
    reducers: {},
    extraReducers: (builder) => {
        const cases = [
            [fetchCustomerDashboard, "customer"],
            [fetchAgentDashboard, "agent"],
            [fetchLeaderDashboard, "leader"],
            [fetchExecutiveDashboard, "executive"],
            [fetchTrends, "trends"],
        ];
        cases.forEach(([thunk, key]) => {
            builder
                .addCase(thunk.pending, (state) => { state.loading = true; state.error = null; })
                .addCase(thunk.fulfilled, (state, { payload }) => { state.loading = false; state[key] = payload; })
                .addCase(thunk.rejected, (state, action) => {
                    state.loading = false;
                    state.error = action.error?.message || "Failed to load data";
                });
        });
    },
});

export default dashboardSlice.reducer;

