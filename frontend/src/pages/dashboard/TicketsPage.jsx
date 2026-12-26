// ---------------------------
// TICKETS PAGE - role-scoped list + detail dialog with comments and status updates
// customer: own tickets | agent: assigned to me | leaders and above: whole tenant
// ---------------------------
import React, { useCallback, useEffect, useState } from "react";
import {
    Alert, Box, Button, Card, CardContent, Checkbox, Chip, CircularProgress, Dialog, DialogContent, DialogTitle,
    Divider, FormControlLabel, Grid, IconButton, MenuItem, Table, TableBody, TableCell, TableContainer, TableHead,
    TablePagination, TableRow, TextField, Typography,
} from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import api, { errorMessage } from "../../services/api";
import { showSnackbar } from "../../store/slices/uiSlice";
import SeverityBadge from "../../components/common/SeverityBadge";
import EmptyState from "../../components/common/EmptyState";
import { fmtDateTime, isStaff, statusColor } from "../../utils/helpers";

const STATUSES = ["open", "in_progress", "escalated", "resolved", "closed"];

const StatusChip = ({ status }) => (
    <Chip
        label={(status || "").replace("_", " ")}
        size="small"
        sx={{ bgcolor: `${statusColor(status)}18`, color: statusColor(status), fontWeight: 600, fontSize: 11, textTransform: "capitalize" }}
    />
);

const TicketDialog = ({ ticketId, onClose, onChanged }) => {
    const dispatch = useDispatch();
    const { user } = useSelector((s) => s.auth);
    const staff = isStaff(user?.role);

    const [ticket, setTicket] = useState(null);
    const [error, setError] = useState(null);
    const [comment, setComment] = useState("");
    const [internal, setInternal] = useState(false);
    const [status, setStatus] = useState("");
    const [resolution, setResolution] = useState("");
    const [busy, setBusy] = useState(false);

    const apply = useCallback((t) => {
        setTicket(t);
        setStatus(t.status);
        setResolution(t.resolution || "");
    }, []);

    useEffect(() => {
        let cancelled = false;
        api.get(`/tickets/${ticketId}`)
            .then(({ data }) => { if (!cancelled) apply(data.data.ticket); })
            .catch((err) => { if (!cancelled) setError(errorMessage(err, "Could not load ticket")); });
        return () => { cancelled = true; };
    }, [ticketId, apply]);

    const run = async (fn, okMessage) => {
        setBusy(true);
        setError(null);
        try {
            const { data } = await fn();
            apply(data.data.ticket);
            dispatch(showSnackbar({ message: okMessage, severity: "success" }));
            onChanged();
            return true;
        } catch (err) {
            setError(errorMessage(err));
            return false;
        } finally {
            setBusy(false);
        }
    };

    const saveStatus = () => run(() => api.patch(`/tickets/${ticketId}`, { status, resolution }), "Ticket updated");

    const addComment = async () => {
        if (!comment.trim()) return;
        const ok = await run(() => api.post(`/tickets/${ticketId}/comments`, { comment: comment.trim(), is_internal: internal }), "Comment added");
        if (ok) setComment("");
    };

    const suggestReply = async () => {
        setBusy(true);
        setError(null);
        try {
            const { data } = await api.post("/rag/suggest-reply", { ticket_id: ticketId });
            const reply = data.data.suggested_reply;
            setComment(typeof reply === "string" ? reply : reply?.resolution || "");
            setInternal(false);
        } catch (err) {
            setError(errorMessage(err, "Could not generate a reply"));
        } finally {
            setBusy(false);
        }
    };

    return (
        <Dialog open onClose={onClose} fullWidth maxWidth="md">
            <DialogTitle sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", pr: 1 }}>
                <span>Ticket details</span>
                <IconButton onClick={onClose} size="small"><i className="ti ti-x" /></IconButton>
            </DialogTitle>
            <DialogContent dividers>
                {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
                {!ticket
                    ? <Box sx={{ textAlign: "center", py: 6 }}><CircularProgress /></Box>
                    : (
                        <Grid container spacing={3}>
                            <Grid item xs={12} md={7}>
                                <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap", mb: 1.5 }}>
                                    <StatusChip status={ticket.status} />
                                    <SeverityBadge label={ticket.severity} />
                                    {ticket.department && <Chip label={ticket.department} size="small" variant="outlined" />}
                                </Box>
                                <Typography variant="subtitle1" fontWeight={600} mb={1}>{ticket.subject}</Typography>
                                <Typography variant="body2" sx={{ whiteSpace: "pre-wrap", mb: 2 }}>{ticket.description}</Typography>
                                <Typography variant="caption" color="text.secondary" display="block">Root cause: {ticket.root_cause || "-"}</Typography>
                                <Typography variant="caption" color="text.secondary" display="block">Customer: {ticket.customer_email || "-"}</Typography>
                                <Typography variant="caption" color="text.secondary" display="block">Assigned to: {ticket.agent_name || "Unassigned"}</Typography>
                                <Typography variant="caption" color="text.secondary" display="block">Created: {fmtDateTime(ticket.created_at)}</Typography>
                                <Typography variant="caption" color="text.secondary" display="block">Target resolution: {fmtDateTime(ticket.estimated_resolution_at)}</Typography>
                                {ticket.resolution && !staff && (
                                    <Alert severity="success" sx={{ mt: 2 }}>{ticket.resolution}</Alert>
                                )}

                                {staff && (
                                    <Box sx={{ mt: 3 }}>
                                        <Divider sx={{ mb: 2 }} />
                                        <Typography variant="subtitle2" fontWeight={700} mb={1.5}>Update ticket</Typography>
                                        <TextField select size="small" label="Status" value={status} sx={{ minWidth: 180, mb: 2 }}
                                            onChange={(e) => setStatus(e.target.value)}>
                                            {STATUSES.map((s) => <MenuItem key={s} value={s} sx={{ textTransform: "capitalize" }}>{s.replace("_", " ")}</MenuItem>)}
                                        </TextField>
                                        <TextField fullWidth multiline rows={2} size="small" label="Resolution notes" value={resolution}
                                            onChange={(e) => setResolution(e.target.value)} sx={{ mb: 1.5 }} />
                                        <Button variant="contained" size="small" disabled={busy} onClick={saveStatus}>Save changes</Button>
                                    </Box>
                                )}
                            </Grid>

                            <Grid item xs={12} md={5}>
                                <Typography variant="subtitle2" fontWeight={700} mb={1.5}>Conversation</Typography>
                                <Box sx={{ maxHeight: 260, overflowY: "auto", mb: 2 }}>
                                    {ticket.comments?.length === 0 && (
                                        <Typography variant="body2" color="text.secondary">No comments yet.</Typography>
                                    )}
                                    {ticket.comments?.map((c) => (
                                        <Box key={c.id} sx={{ p: 1.5, mb: 1, borderRadius: 2, bgcolor: c.is_internal ? "#fef3c7" : "#f1f5f9" }}>
                                            <Typography variant="caption" fontWeight={700} display="block">
                                                {c.author || "User"}{c.is_internal ? " (internal note)" : ""} - {fmtDateTime(c.created_at)}
                                            </Typography>
                                            <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>{c.comment}</Typography>
                                        </Box>
                                    ))}
                                </Box>
                                <TextField fullWidth multiline rows={3} size="small" placeholder="Write a comment..." value={comment}
                                    onChange={(e) => setComment(e.target.value)} sx={{ mb: 1 }} />
                                <Box sx={{ display: "flex", alignItems: "center", gap: 1, flexWrap: "wrap" }}>
                                    <Button variant="outlined" size="small" disabled={busy || !comment.trim()} onClick={addComment}>Post</Button>
                                    {staff && (
                                        <>
                                            <Button size="small" disabled={busy} onClick={suggestReply}>
                                                <i className="ti ti-sparkles" style={{ marginRight: 4 }} /> AI reply
                                            </Button>
                                            <FormControlLabel
                                                control={<Checkbox size="small" checked={internal} onChange={(e) => setInternal(e.target.checked)} />}
                                                label={<Typography variant="caption">Internal note</Typography>}
                                            />
                                        </>
                                    )}
                                </Box>
                            </Grid>
                        </Grid>
                    )}
            </DialogContent>
        </Dialog>
    );
};

const TicketsPage = () => {
    const { user } = useSelector((s) => s.auth);
    const staff = isStaff(user?.role);

    const [items, setItems] = useState([]);
    const [total, setTotal] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [page, setPage] = useState(0);
    const [rowsPerPage, setRowsPerPage] = useState(10);
    const [status, setStatus] = useState("");
    const [search, setSearch] = useState("");
    const [selected, setSelected] = useState(null);

    const load = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const params = { page: page + 1, limit: rowsPerPage };
            if (status) params.status = status;
            if (search.trim()) params.q = search.trim();
            const { data } = await api.get("/tickets/", { params });
            setItems(data.data);
            setTotal(data.meta?.total || 0);
        } catch (err) {
            setError(errorMessage(err, "Could not load tickets"));
        } finally {
            setLoading(false);
        }
    }, [page, rowsPerPage, status, search]);

    useEffect(() => { load(); }, [load]);

    const scope = user?.role === "customer" ? "Your tickets" : user?.role === "agent" ? "Tickets assigned to you" : "All tickets";

    return (
        <Box>
            <Typography variant="h5" fontWeight={700} mb={0.5}>Tickets</Typography>
            <Typography variant="body2" color="text.secondary" mb={3}>{scope}</Typography>

            <Card>
                <CardContent sx={{ p: 3 }}>
                    <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap", mb: 2 }}>
                        <TextField size="small" placeholder="Search subject..." value={search}
                            onChange={(e) => { setSearch(e.target.value); setPage(0); }} />
                        <TextField select size="small" label="Status" value={status} sx={{ minWidth: 160 }}
                            onChange={(e) => { setStatus(e.target.value); setPage(0); }}>
                            <MenuItem value="">All</MenuItem>
                            {STATUSES.map((s) => <MenuItem key={s} value={s} sx={{ textTransform: "capitalize" }}>{s.replace("_", " ")}</MenuItem>)}
                        </TextField>
                        <Button size="small" onClick={load}><i className="ti ti-refresh" style={{ marginRight: 6 }} />Refresh</Button>
                    </Box>

                    {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
                    {loading && items.length === 0
                        ? <Box sx={{ textAlign: "center", py: 6 }}><CircularProgress /></Box>
                        : items.length === 0
                            ? <EmptyState icon="ti-ticket" title="No tickets found" subtitle="Negative feedback automatically opens a ticket" />
                            : (
                                <TableContainer>
                                    <Table size="small">
                                        <TableHead>
                                            <TableRow>
                                                <TableCell>Subject</TableCell>
                                                <TableCell>Status</TableCell>
                                                <TableCell>Severity</TableCell>
                                                <TableCell>Department</TableCell>
                                                {staff && <TableCell>Customer</TableCell>}
                                                <TableCell>Created</TableCell>
                                            </TableRow>
                                        </TableHead>
                                        <TableBody>
                                            {items.map((t) => (
                                                <TableRow key={t.id} hover sx={{ cursor: "pointer" }} onClick={() => setSelected(t.id)}>
                                                    <TableCell sx={{ maxWidth: 320 }}>
                                                        <Typography variant="body2" fontWeight={500} sx={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                                            {t.subject || "No subject"}
                                                        </Typography>
                                                    </TableCell>
                                                    <TableCell><StatusChip status={t.status} /></TableCell>
                                                    <TableCell><SeverityBadge label={t.severity} /></TableCell>
                                                    <TableCell>{t.department || "-"}</TableCell>
                                                    {staff && <TableCell><Typography variant="caption">{t.customer_email || "-"}</Typography></TableCell>}
                                                    <TableCell><Typography variant="caption" color="text.secondary">{fmtDateTime(t.created_at)}</Typography></TableCell>
                                                </TableRow>
                                            ))}
                                        </TableBody>
                                    </Table>
                                    <TablePagination component="div" count={total} page={page} rowsPerPage={rowsPerPage}
                                        rowsPerPageOptions={[10, 20, 50]}
                                        onPageChange={(_, p) => setPage(p)}
                                        onRowsPerPageChange={(e) => { setRowsPerPage(parseInt(e.target.value, 10)); setPage(0); }} />
                                </TableContainer>
                            )}
                </CardContent>
            </Card>

            {selected && <TicketDialog ticketId={selected} onClose={() => setSelected(null)} onChanged={load} />}
        </Box>
    );
};

export default TicketsPage;
