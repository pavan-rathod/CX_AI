import React, { useCallback, useEffect, useState } from "react";
import {
    Alert, Box, Button, Checkbox, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, Grid, LinearProgress,
    MenuItem, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography, CircularProgress,
} from "@mui/material";
import api, { errorMessage } from "../../services/api";

const NONE = "none";

const ColumnSelect = ({ label, value, onChange, columns, optional, helper }) => (
    <TextField select fullWidth size="small" label={label} value={value} onChange={(e) => onChange(e.target.value)} helperText={helper}>
        {optional && <MenuItem value={NONE}><em>Not in this file</em></MenuItem>}
        {columns.map((c) => <MenuItem key={c.index} value={String(c.index)}>{c.name}</MenuItem>)}
    </TextField>
);

/** Step 1: detect the layout of the chosen file. Step 2: confirm columns + industry and run the analysis. */
const UploadAnalyzeDialog = ({ file, onClose, onDone }) => {
    const [preview, setPreview] = useState(null);
    const [error, setError] = useState(null);
    const [loading, setLoading] = useState(false);
    const [analysing, setAnalysing] = useState(false);
    const [name, setName] = useState("");
    const [industry, setIndustry] = useState("auto");
    const [header, setHeader] = useState("auto"); // auto | yes | no
    const [cols, setCols] = useState({ text: "", date: NONE, rating: NONE, customer: NONE });

    const buildForm = useCallback((extra = {}) => {
        const form = new FormData();
        form.append("file", file);
        Object.entries(extra).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== "") form.append(k, v); });
        return form;
    }, [file]);

    const runPreview = useCallback(async (hdr) => {
        setLoading(true);
        setError(null);
        try {
            const { data } = await api.post("/insights/preview", buildForm({ header: hdr }));
            const p = data.data.preview;
            setPreview(p);
            const pick = (v) => (v === null || v === undefined ? NONE : String(v));
            setCols({ text: String(p.text_column), date: pick(p.date_column), rating: pick(p.rating_column), customer: pick(p.customer_column) });
        } catch (err) {
            setError(errorMessage(err, "Could not read the file"));
        } finally {
            setLoading(false);
        }
    }, [buildForm]);

    useEffect(() => {
        if (!file) return;
        setPreview(null);
        setName(file.name.replace(/\.[^.]+$/, ""));
        setIndustry("auto");
        setHeader("auto");
        runPreview("auto");
    }, [file, runPreview]);

    const analyse = async () => {
        setAnalysing(true);
        setError(null);
        try {
            const { data } = await api.post("/insights/analyze", buildForm({
                name, industry, header, text_column: cols.text, date_column: cols.date, rating_column: cols.rating, customer_column: cols.customer,
            }), { timeout: 300000 });
            onDone(data.data.run.id);
        } catch (err) {
            setError(errorMessage(err, "The analysis failed"));
            setAnalysing(false);
        }
    };

    const headerChecked = header === "yes" || (header === "auto" && Boolean(preview?.has_header));
    const rowsToAnalyse = preview ? Math.min(preview.total_rows, preview.max_rows) : 0;

    return (
        <Dialog open={Boolean(file)} onClose={analysing ? undefined : onClose} fullWidth maxWidth="md">
            <DialogTitle>Analyze feedback file</DialogTitle>
            <DialogContent dividers>
                {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
                {!preview && !error && <Box sx={{ textAlign: "center", py: 6 }}><CircularProgress /><Typography sx={{ mt: 2 }} color="text.secondary">Reading {file?.name}...</Typography></Box>}
                {preview && (
                    <>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                            <b>{preview.filename}</b>: {preview.total_rows.toLocaleString()} rows, {preview.format.toUpperCase()}
                            {preview.delimiter ? ` (${preview.delimiter})` : ""}. We detected the columns below. Change anything that looks wrong.
                        </Typography>
                        {preview.total_rows > preview.max_rows && (
                            <Alert severity="warning" sx={{ mb: 2 }}>This file has more than {preview.max_rows.toLocaleString()} rows. Only the first {preview.max_rows.toLocaleString()} will be analysed.</Alert>
                        )}
                        <Grid container spacing={2} sx={{ mb: 2 }}>
                            <Grid item xs={12} md={6}>
                                <TextField fullWidth size="small" label="Analysis name" value={name} onChange={(e) => setName(e.target.value)} />
                            </Grid>
                            <Grid item xs={12} md={6}>
                                <TextField select fullWidth size="small" label="Industry" value={industry} onChange={(e) => setIndustry(e.target.value)}
                                    helperText={`Detected: ${preview.industry.label} (${preview.industry.confidence} confidence)`}>
                                    {preview.industries.map((i) => <MenuItem key={i.key} value={i.key}>{i.label}</MenuItem>)}
                                </TextField>
                            </Grid>
                            <Grid item xs={12} sm={6} md={3}>
                                <ColumnSelect label="Feedback text column" value={cols.text} columns={preview.columns} onChange={(v) => setCols((c) => ({ ...c, text: v }))} />
                            </Grid>
                            <Grid item xs={12} sm={6} md={3}>
                                <ColumnSelect label="Date column" optional value={cols.date} columns={preview.columns} onChange={(v) => setCols((c) => ({ ...c, date: v }))} helper="For trends" />
                            </Grid>
                            <Grid item xs={12} sm={6} md={3}>
                                <ColumnSelect label="Rating column" optional value={cols.rating} columns={preview.columns} onChange={(v) => setCols((c) => ({ ...c, rating: v }))} helper="Stars or score" />
                            </Grid>
                            <Grid item xs={12} sm={6} md={3}>
                                <ColumnSelect label="Customer ID column" optional value={cols.customer} columns={preview.columns} onChange={(v) => setCols((c) => ({ ...c, customer: v }))} helper="Finds who may leave" />
                            </Grid>
                        </Grid>
                        <FormControlLabel
                            control={<Checkbox size="small" checked={headerChecked} disabled={loading || analysing}
                                onChange={(e) => { const next = e.target.checked ? "yes" : "no"; setHeader(next); runPreview(next); }} />}
                            label="First row contains column names" />
                        <TableContainer sx={{ maxHeight: 230, mt: 1 }}>
                            <Table size="small" stickyHeader>
                                <TableHead>
                                    <TableRow>
                                        {preview.columns.map((c) => (
                                            <TableCell key={c.index} sx={String(c.index) === cols.text ? { bgcolor: "#ede9fe !important", color: "#4f46e5" } : undefined}>{c.name}</TableCell>
                                        ))}
                                    </TableRow>
                                </TableHead>
                                <TableBody>
                                    {preview.preview_rows.map((row, ri) => (
                                        <TableRow key={ri}>
                                            {row.map((v, ci) => (
                                                <TableCell key={ci} sx={{ maxWidth: 240, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", bgcolor: String(ci) === cols.text ? "#f5f3ff" : undefined }}>{v}</TableCell>
                                            ))}
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                        </TableContainer>
                    </>
                )}
                {analysing && (
                    <Box sx={{ mt: 2 }}>
                        <LinearProgress />
                        <Typography variant="caption" color="text.secondary">Analysing sentiment, issues and churn signals. Large files can take up to a minute...</Typography>
                    </Box>
                )}
            </DialogContent>
            <DialogActions sx={{ px: 3, py: 2 }}>
                <Button onClick={onClose} disabled={analysing}>Cancel</Button>
                <Button variant="contained" onClick={analyse} disabled={!preview || loading || analysing || !cols.text}>
                    {analysing ? "Analysing..." : `Analyze ${rowsToAnalyse.toLocaleString()} comments`}
                </Button>
            </DialogActions>
        </Dialog>
    );
};

export default UploadAnalyzeDialog;
