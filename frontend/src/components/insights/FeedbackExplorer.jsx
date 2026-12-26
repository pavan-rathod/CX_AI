import React, { useCallback, useEffect, useState } from "react";
import {
    Alert, Box, Checkbox, Chip, CircularProgress, FormControlLabel, MenuItem, Table, TableBody, TableCell, TableContainer,
    TableHead, TablePagination, TableRow, TextField, Tooltip, Typography,
} from "@mui/material";
import api, { errorMessage } from "../../services/api";
import SentimentBadge from "../common/SentimentBadge";
import SeverityBadge from "../common/SeverityBadge";
import EmptyState from "../common/EmptyState";
import { fmtDate } from "../../utils/helpers";

/** Searchable table of every analysed comment. `preset` ({issue, sentiment, churn, nonce}) lets other cards jump here. */
const FeedbackExplorer = ({ runId, issues = [], preset }) => {
    const [rows, setRows] = useState([]);
    const [total, setTotal] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [page, setPage] = useState(0);
    const [rowsPerPage, setRowsPerPage] = useState(10);
    const [sentiment, setSentiment] = useState("");
    const [issue, setIssue] = useState("");
    const [severity, setSeverity] = useState("");
    const [churn, setChurn] = useState(false);
    const [search, setSearch] = useState("");

    useEffect(() => {
        if (!preset) return;
        setIssue(preset.issue || "");
        setSentiment(preset.sentiment || "");
        setChurn(Boolean(preset.churn));
        setSeverity("");
        setSearch("");
        setPage(0);
    }, [preset]);

    const load = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const params = { page: page + 1, limit: rowsPerPage };
            if (sentiment) params.sentiment = sentiment;
            if (issue) params.issue = issue;
            if (severity) params.severity = severity;
            if (churn) params.churn = "true";
            if (search.trim()) params.q = search.trim();
            const { data } = await api.get(`/insights/${runId}/items`, { params });
            setRows(data.data);
            setTotal(data.meta?.total || 0);
        } catch (err) {
            setError(errorMessage(err, "Could not load comments"));
        } finally {
            setLoading(false);
        }
    }, [runId, page, rowsPerPage, sentiment, issue, severity, churn, search]);

    useEffect(() => { load(); }, [load]);

    const reset = (setter) => (e) => { setter(e.target.value); setPage(0); };

    return (
        <Box>
            <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap", mb: 2, alignItems: "center" }}>
                <TextField size="small" placeholder="Search comments..." value={search} onChange={reset(setSearch)} sx={{ minWidth: 220 }} />
                <TextField select size="small" label="Sentiment" value={sentiment} onChange={reset(setSentiment)} sx={{ minWidth: 130 }}>
                    <MenuItem value="">All</MenuItem>
                    <MenuItem value="NEGATIVE">Negative</MenuItem>
                    <MenuItem value="NEUTRAL">Neutral</MenuItem>
                    <MenuItem value="POSITIVE">Positive</MenuItem>
                </TextField>
                <TextField select size="small" label="Issue" value={issue} onChange={reset(setIssue)} sx={{ minWidth: 230 }}>
                    <MenuItem value="">All issues</MenuItem>
                    {issues.map((i) => <MenuItem key={i.key} value={i.key}>{i.label}</MenuItem>)}
                </TextField>
                <TextField select size="small" label="Severity" value={severity} onChange={reset(setSeverity)} sx={{ minWidth: 120 }}>
                    <MenuItem value="">All</MenuItem>
                    {["CRITICAL", "HIGH", "MEDIUM", "LOW"].map((s) => <MenuItem key={s} value={s}>{s}</MenuItem>)}
                </TextField>
                <FormControlLabel control={<Checkbox size="small" checked={churn} onChange={(e) => { setChurn(e.target.checked); setPage(0); }} />}
                    label={<Typography variant="body2">May leave only</Typography>} />
            </Box>

            {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
            {loading && rows.length === 0
                ? <Box sx={{ textAlign: "center", py: 5 }}><CircularProgress /></Box>
                : rows.length === 0
                    ? <EmptyState icon="ti-message-search" title="No comments match" subtitle="Try clearing a filter" />
                    : (
                        <TableContainer>
                            <Table size="small">
                                <TableHead>
                                    <TableRow>
                                        <TableCell>Date</TableCell><TableCell>Comment</TableCell><TableCell>Sentiment</TableCell>
                                        <TableCell>Issue</TableCell><TableCell>Severity</TableCell><TableCell>Customer</TableCell>
                                    </TableRow>
                                </TableHead>
                                <TableBody>
                                    {rows.map((r) => (
                                        <TableRow key={r.id} hover>
                                            <TableCell sx={{ whiteSpace: "nowrap" }}>{r.event_date ? fmtDate(r.event_date) : "-"}</TableCell>
                                            <TableCell sx={{ maxWidth: 440 }}>
                                                <Tooltip title={r.text} placement="top-start">
                                                    <Typography variant="body2" sx={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{r.text}</Typography>
                                                </Tooltip>
                                                {r.churn_intent && <Chip size="small" label={`may leave: ${r.churn_signal}`} sx={{ mt: 0.5, bgcolor: "#fee2e2", color: "#b91c1c", fontSize: 10, fontWeight: 700 }} />}
                                            </TableCell>
                                            <TableCell><SentimentBadge label={r.sentiment_label} /></TableCell>
                                            <TableCell>{r.issue_label}</TableCell>
                                            <TableCell>{r.severity ? <SeverityBadge label={r.severity} /> : "-"}</TableCell>
                                            <TableCell>{r.customer_ref || "-"}</TableCell>
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                            <TablePagination component="div" count={total} page={page} rowsPerPage={rowsPerPage} rowsPerPageOptions={[10, 25, 50]}
                                onPageChange={(_, p) => setPage(p)}
                                onRowsPerPageChange={(e) => { setRowsPerPage(parseInt(e.target.value, 10)); setPage(0); }} />
                        </TableContainer>
                    )}
        </Box>
    );
};

export default FeedbackExplorer;
