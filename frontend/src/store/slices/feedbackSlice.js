import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import api from "../../services/api";

export const fetchFeedback = createAsyncThunk(
    "feedback/fetchAll",
    async (params = {}, { rejectWithValue }) => {
        try {
            const { data } = await api.get("/feedback/", { params });
            return data;
        } catch (err) {
            return rejectWithValue(err.response?.data?.message || "Failed to fetch feedback");
        }
    }
);

export const ingestFeedback = createAsyncThunk(
    "feedback/ingest",
    async (payload, { rejectWithValue }) => {
        try {
            const { data } = await api.post("/feedback/ingest", payload);
            return data.data;
        } catch (err) {
            return rejectWithValue(err.response?.data?.message || "Ingest failed");
        }
    }
);

export const analyzeSentiment = createAsyncThunk(
    "feedback/analyze",
    async (text, { rejectWithValue }) => {
        try {
            const { data } = await api.post("/sentiment/analyze", { text });
            return data.data;
        } catch (err) {
            return rejectWithValue("Analysis failed");
        }
    }
);

const feedbackSlice = createSlice({
    name: "feedback",
    initialState: {
        items: [],
        total: 0,
        page: 1,
        loading: false,
        error: null,
        liveItems: [],  // real-time WebSocket items
        analysis: null,
        submitting: false,
        lastIngest: null,
    },
    reducers: {
        addLiveItem(state, { payload }) {
            state.liveItems.unshift(payload);
            if (state.liveItems.length > 50) state.liveItems.pop();
        },
        clearAnalysis(state) { state.analysis = null; },
        clearLastIngest(state) { state.lastIngest = null; },
    },
    extraReducers: (builder) => {
        builder
            .addCase(fetchFeedback.pending, (state) => { state.loading = true; })
            .addCase(fetchFeedback.fulfilled, (state, { payload }) => {
                state.loading = false;
                state.items = payload.data;
                state.total = payload.meta?.total || 0;
                state.page = payload.meta?.page || 1;
            })
            .addCase(fetchFeedback.rejected, (state, { payload }) => {
                state.loading = false; state.error = payload;
            })
            .addCase(analyzeSentiment.fulfilled, (state, { payload }) => {
                state.analysis = payload.result;
            })
            .addCase(ingestFeedback.pending, (state) => { state.submitting = true; })
            .addCase(ingestFeedback.fulfilled, (state, { payload }) => {
                state.submitting = false;
                state.lastIngest = payload;
            })
            .addCase(ingestFeedback.rejected, (state) => { state.submitting = false; });
    },
});

export const { addLiveItem, clearAnalysis, clearLastIngest } = feedbackSlice.actions;
export default feedbackSlice.reducer;