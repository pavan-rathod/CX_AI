// ---------------------------
// FEEDBACK PAGE - submit feedback, see it analysed instantly, browse history
// ---------------------------
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
    Alert, Box, Button, Card, CardContent, Checkbox, Chip, CircularProgress, Dialog, DialogActions, DialogContent,
    DialogTitle, FormControlLabel, Grid, MenuItem, Table, TableBody, TableCell, TableContainer, TableHead,
    TablePagination, TableRow, TextField, Typography,
} from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { clearLastIngest, fetchFeedback, ingestFeedback } from "../../store/slices/feedbackSlice";
import { showSnackbar } from "../../store/slices/uiSlice";
import api, { errorMessage } from "../../services/api";
import SentimentBadge from "../../components/common/SentimentBadge";
import SeverityBadge from "../../components/common/SeverityBadge";
import EmptyState from "../../components/common/EmptyState";
import { fmtDateTime, isStaff } from "../../utils/helpers";

const SOURCES = [
    { value: "api", label: "Web form" },
    { value: "email", label: "Email" },
    { value: "chat", label: "Chat" },
    { value: "social_media", label: "Social media" },
    { value: "call_transcript", label: "Call transcript" },
];

const FeedbackPage = () => {
    const dispatch = useDispatch();
    const { user } = useSelector((s) => s.auth);
    const { items, total, loading, error, submitting, lastIngest, liveItems } = useSelector((s) => s.feedback);

    const [text, setText] = useState("");
    const [source, setSource] = useState("api");
    const [formError, setFormError] = useState(null);

    const [page, setPage] = useState(0);
    const [rowsPerPage, setRowsPerPage] = useState(10);
    const [sentiment, setSentiment] = useState("");
    const [search, setSearch] = useState("");
    const [uploading, setUploading] = useState(false);
    const fileInput = useRef(null);

    // file import (any CSV / TSV / TXT): pick file -> preview -> confirm the text column -> import
    const [importFile, setImportFile] = useState(null);
    const [importPreview, setImportPreview] = useState(null);
    const [importColumn, setImportColumn] = useState("");
    const [importHeader, setImportHeader] = useState("auto"); // auto | yes | no
    const [onePerLine, setOnePerLine] = useState(false);

    const load = useCallback(() => {
        const params = { page: page + 1, limit: rowsPerPage };
        if (sentiment) params.sentiment = sentiment;
        if (search.trim()) params.q = search.trim();
        dispatch(fetchFeedback(params));
    }, [dispatch, page, rowsPerPage, sentiment, search]);

    useEffect(() => { load(); }, [load]);
    useEffect(() => () => { dispatch(clearLastIngest()); }, [dispatch]);
    // staff: refresh when the backend pushes a newly analysed item
    useEffect(() => { if (isStaff(user?.role) && liveItems.length) load(); }, [liveItems.length]); // eslint-disable-line react-hooks/exhaustive-deps

    const handleSubmit = async (e) => {
        e.preventDefault();
        setFormError(null);
        if (text.trim().length < 5) {
            setFormError("Please write at least 5 characters.");
            return;
        }
        const result = await dispatch(ingestFeedback({ text: text.trim(), source }));
        if (ingestFeedback.fulfilled.match(result)) {
            setText("");
            setPage(0);
            load();
        } else {
            setFormError(result.payload || "Could not submit feedback");
        }
    };

    const buildForm = (file, opts) => {
        const form = new FormData();
        form.append("file", file);
        if (opts.textColumn !== undefined && opts.textColumn !== "") form.append("text_column", String(opts.textColumn));
        form.append("header", opts.header || "auto");
        form.append("one_per_line", opts.onePerLine ? "true" : "false");
        return form;
    };

    // Ask the backend to detect the layout of the file (nothing is saved yet)
    const runPreview = async (file, opts) => {
        setUploading(true);
        try {
            const { data } = await api.post("/feedback/bulk/preview", buildForm(file, opts));
            setImportPreview(data.data.preview);
            setImportColumn(String(data.data.preview.text_column));
            return true;
        } catch (err) {
            dispatch(showSnackbar({ message: errorMessage(err, "Could not read the file"), severity: "error" }));
            return false;
        } finally {
            setUploading(false);
        }
    };

    const closeImport = () => {
        setImportFile(null);
        setImportPreview(null);
        setImportColumn("");
        setImportHeader("auto");
        setOnePerLine(false);
    };

    const handleFilePicked = async (e) => {
        const file = e.target.files?.[0];
        e.target.value = "";
        if (!file) return;
        setImportPreview(null);
        setImportHeader("auto");
        setOnePerLine(false);
        setImportFile(file);
        const ok = await runPreview(file, { header: "auto", onePerLine: false });
        if (!ok) closeImport();
    };

    // "first row is a header" / "each line is one feedback" change the layout, so re-detect
    const changeOptions = async (nextHeader, nextOnePerLine) => {
        setImportHeader(nextHeader);
        setOnePerLine(nextOnePerLine);
        await runPreview(importFile, { header: nextHeader, onePerLine: nextOnePerLine });
    };

    const confirmImport = async () => {
        setUploading(true);
        try {
            const { data } = await api.post("/feedback/bulk", buildForm(importFile, { textColumn: importColumn, header: importHeader, onePerLine }));
            dispatch(showSnackbar({
                message: `${data.data.created} rows imported from "${data.data.text_column}" and analysed`
                    + (data.data.truncated ? ` (first ${data.data.created} of ${data.data.total_in_file} rows)` : ""),
                severity: data.data.truncated ? "warning" : "success",
            }));
            closeImport();
            setPage(0);
            load();
        } catch (err) {
            dispatch(showSnackbar({ message: errorMessage(err, "Import failed"), severity: "error" }));
        } finally {
            setUploading(false);
        }
    };

    const headerChecked = importPreview ? importHeader === "yes" || (importHeader === "auto" && importPreview.has_header) : false;

    const result = lastIngest?.feedback;

    return (
        <Box>
            <Typography variant="h5" fontWeight={700} mb={0.5}>Feedback</Typography>
            <Typography variant="body2" color="text.secondary" mb={3}>
                Share your experience - every submission is analysed instantly for sentiment, emotion and root cause.
            </Typography>

            <Grid container spacing={2.5} mb={3}>
                <Grid item xs={12} md={7}>
                    <Card sx={{ height: "100%" }}>
                        <CardContent sx={{ p: 3 }}>
                            <Typography variant="h6" fontWeight={600} mb={2}>Submit feedback</Typography>
                            {formError && <Alert severity="error" sx={{ mb: 2 }}>{formError}</Alert>}
                            <form onSubmit={handleSubmit}>
                                <TextField fullWidth multiline rows={4} value={text} onChange={(e) => setText(e.target.value)}
                                    placeholder="e.g. Payment failed three times but money was deducted from my account." sx={{ mb: 2 }} />
                                <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap", alignItems: "center" }}>
                                    <TextField select size="small" label="Channel" value={source}
                                        onChange={(e) => setSource(e.target.value)} sx={{ minWidth: 160 }}>
                                        {SOURCES.map((s) => <MenuItem key={s.value} value={s.value}>{s.label}</MenuItem>)}
                                    </TextField>
                                    <Button type="submit" variant="contained" disabled={submitting}>
                                        {submitting ? <CircularProgress size={16} sx={{ mr: 1, color: "#fff" }} /> : null}
                                        Submit &amp; analyse
                                    </Button>
                                    {isStaff(user?.role) && (
                                        <>
                                            <input ref={fileInput} type="file" accept=".csv,.tsv,.txt" hidden onChange={handleFilePicked} />
                                            <Button variant="outlined" disabled={uploading} onClick={() => fileInput.current?.click()}>
                                                <i className="ti ti-upload" style={{ marginRight: 6 }} />
                                                {uploading ? "Reading..." : "Import file"}
                                            </Button>
                                        </>
                                    )}
                                </Box>
                                {isStaff(user?.role) && (
                                    <Typography variant="caption" color="text.secondary" display="block" mt={1}>
                                        Import any CSV, TSV or TXT file (any column names). You confirm which column holds the feedback. Max 2000 rows.
                                    </Typography>
                                )}
                            </form>
                        </CardContent>
                    </Card>
                </Grid>

                <Grid item xs={12} md={5}>
                    <Card sx={{ height: "100%" }}>
                        <CardContent sx={{ p: 3 }}>
                            <Typography variant="h6" fontWeight={600} mb={2}>Latest analysis</Typography>
                            {!result
                                ? <EmptyState icon="ti-sparkles" title="Nothing analysed yet" subtitle="Submit feedback to see the AI result here" />
                                : (
                                    <Box>
                                        <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap", mb: 1.5 }}>
                                            <SentimentBadge label={result.sentiment_label} size="medium" />
                                            {result.emotion && <Chip label={result.emotion} size="small" sx={{ bgcolor: "#ede9fe", color: "#4f46e5", textTransform: "capitalize" }} />}
                                            {result.root_cause_result?.severity && <SeverityBadge label={result.root_cause_result.severity} />}
                                        </Box>
                                        {result.root_cause_result && (
                                            <Typography variant="body2" sx={{ mb: 0.5 }}>
                                                <b>Likely cause:</b> {result.root_cause_result.root_cause || "-"}
                                            </Typography>
                                        )}
                                        {result.root_cause_result?.department && (
                                            <Typography variant="body2" sx={{ mb: 0.5 }}>
                                                <b>Department:</b> {result.root_cause_result.department}
                                            </Typography>
                                        )}
                                        {result.ticket
                                            ? <Alert severity="info" sx={{ mt: 1.5 }}>A support ticket was opened ({result.ticket.status.replace("_", " ")}). Track it under Tickets.</Alert>
                                            : <Alert severity="success" sx={{ mt: 1.5 }}>Thanks! No action needed - glad to hear it.</Alert>}
                                        {!lastIngest.processed && (
                                            <Alert severity="warning" sx={{ mt: 1.5 }}>Queued - the analysis will appear shortly.</Alert>
                                        )}
                                    </Box>
                                )}
                        </CardContent>
                    </Card>
                </Grid>
            </Grid>

            <Card>
                <CardContent sx={{ p: 3 }}>
                    <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 1.5, mb: 2 }}>
                        <Typography variant="h6" fontWeight={600}>
                            {user?.role === "customer" ? "My feedback" : "All feedback"}
                        </Typography>
                        <Box sx={{ display: "flex", gap: 1.5 }}>
                            <TextField size="small" placeholder="Search text..." value={search}
                                onChange={(e) => { setSearch(e.target.value); setPage(0); }} />
                            <TextField select size="small" label="Sentiment" value={sentiment} sx={{ minWidth: 140 }}
                                onChange={(e) => { setSentiment(e.target.value); setPage(0); }}>
                                <MenuItem value="">All</MenuItem>
                                <MenuItem value="POSITIVE">Positive</MenuItem>
                                <MenuItem value="NEUTRAL">Neutral</MenuItem>
                                <MenuItem value="NEGATIVE">Negative</MenuItem>
                            </TextField>
                        </Box>
                    </Box>

                    {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
                    {loading && items.length === 0
                        ? <Box sx={{ textAlign: "center", py: 6 }}><CircularProgress /></Box>
                        : items.length === 0
                            ? <EmptyState icon="ti-message-dots" title="No feedback found" subtitle="Try another filter or submit some feedback above" />
                            : (
                                <TableContainer>
                                    <Table size="small">
                                        <TableHead>
                                            <TableRow>
                                                <TableCell>Feedback</TableCell>
                                                <TableCell>Sentiment</TableCell>
                                                <TableCell>Emotion</TableCell>
                                                <TableCell>Channel</TableCell>
                                                <TableCell>Date</TableCell>
                                            </TableRow>
                                        </TableHead>
                                        <TableBody>
                                            {items.map((f) => (
                                                <TableRow key={f.id} hover>
                                                    <TableCell sx={{ maxWidth: 420 }}>
                                                        <Typography variant="body2" sx={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                                            {f.raw_text}
                                                        </Typography>
                                                    </TableCell>
                                                    <TableCell>
                                                        {f.sentiment_label
                                                            ? <SentimentBadge label={f.sentiment_label} />
                                                            : <Chip label={f.status} size="small" variant="outlined" sx={{ fontSize: 10 }} />}
                                                    </TableCell>
                                                    <TableCell sx={{ textTransform: "capitalize" }}>{f.emotion || "-"}</TableCell>
                                                    <TableCell sx={{ textTransform: "capitalize" }}>{(f.source || "").replace("_", " ")}</TableCell>
                                                    <TableCell>
                                                        <Typography variant="caption" color="text.secondary">{fmtDateTime(f.created_at)}</Typography>
                                                    </TableCell>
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

            <Dialog open={Boolean(importFile && importPreview)} onClose={closeImport} fullWidth maxWidth="md">
                <DialogTitle>Import feedback file</DialogTitle>
                <DialogContent dividers>
                    {importPreview && (
                        <>
                            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                                <b>{importFile?.name}</b>: {importPreview.total_rows} rows, separator: {importPreview.delimiter}.
                                Choose the column that contains the feedback text. Cells shorter than 5 characters are skipped.
                            </Typography>
                            {importPreview.max_rows && importPreview.usable_rows > importPreview.max_rows && (
                                <Alert severity="warning" sx={{ mb: 2 }}>
                                    This file has {importPreview.usable_rows} usable rows. Only the first {importPreview.max_rows} will be
                                    imported per upload; split the file to import the rest.
                                </Alert>
                            )}
                            <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap", alignItems: "center", mb: 2 }}>
                                <TextField select size="small" label="Feedback text column" value={importColumn}
                                    onChange={(e) => setImportColumn(e.target.value)} sx={{ minWidth: 260 }}>
                                    {importPreview.columns.map((col) => (
                                        <MenuItem key={col.index} value={String(col.index)}>{col.name}</MenuItem>
                                    ))}
                                </TextField>
                                <FormControlLabel
                                    control={<Checkbox size="small" checked={headerChecked} disabled={uploading || onePerLine}
                                        onChange={(e) => changeOptions(e.target.checked ? "yes" : "no", onePerLine)} />}
                                    label="First row contains column names" />
                                <FormControlLabel
                                    control={<Checkbox size="small" checked={onePerLine} disabled={uploading}
                                        onChange={(e) => changeOptions(importHeader, e.target.checked)} />}
                                    label="Each line is one feedback" />
                            </Box>
                            <TableContainer sx={{ maxHeight: 260 }}>
                                <Table size="small" stickyHeader>
                                    <TableHead>
                                        <TableRow>
                                            {importPreview.columns.map((col) => (
                                                <TableCell key={col.index}
                                                    sx={String(col.index) === importColumn ? { bgcolor: "#ede9fe !important", color: "#4f46e5" } : undefined}>
                                                    {col.name}
                                                </TableCell>
                                            ))}
                                        </TableRow>
                                    </TableHead>
                                    <TableBody>
                                        {importPreview.preview_rows.map((row, ri) => (
                                            <TableRow key={ri}>
                                                {row.map((value, ci) => (
                                                    <TableCell key={ci}
                                                        sx={{ maxWidth: 260, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap",
                                                            bgcolor: String(ci) === importColumn ? "#f5f3ff" : undefined }}>
                                                        {value}
                                                    </TableCell>
                                                ))}
                                            </TableRow>
                                        ))}
                                    </TableBody>
                                </Table>
                            </TableContainer>
                        </>
                    )}
                </DialogContent>
                <DialogActions sx={{ px: 3, py: 2 }}>
                    <Button onClick={closeImport}>Cancel</Button>
                    <Button variant="contained" disabled={uploading || !importPreview || importPreview.total_rows === 0} onClick={confirmImport}>
                        {uploading ? "Working..." : `Import ${importPreview ? Math.min(importPreview.total_rows, importPreview.max_rows || importPreview.total_rows) : 0} rows`}
                    </Button>
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default FeedbackPage;
