// ---------------------------
// INSIGHTS STUDIO - upload any feedback file, get an executive dashboard. Lists previous analyses.
// ---------------------------
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
    Alert, Box, Button, Card, CardContent, Chip, CircularProgress, Dialog, DialogActions, DialogContent, DialogContentText,
    DialogTitle, Grid, IconButton, Typography,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import { useDispatch } from "react-redux";
import api, { errorMessage } from "../../services/api";
import { showSnackbar } from "../../store/slices/uiSlice";
import UploadAnalyzeDialog from "../../components/insights/UploadAnalyzeDialog";
import { fmtDateTime } from "../../utils/helpers";

const FORMATS = ["CSV", "Excel (.xlsx)", "JSON", "TXT", "TSV"];

const RunCard = ({ run, onOpen, onDelete }) => {
    const h = run.headline || {};
    const nssColor = (h.nss || 0) >= 0 ? "#10b981" : "#ef4444";
    return (
        <Card sx={{ height: "100%", cursor: "pointer" }} onClick={() => onOpen(run.id)}>
            <CardContent sx={{ p: 2.5 }}>
                <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 1 }}>
                    <Box sx={{ minWidth: 0 }}>
                        <Typography fontWeight={700} noWrap>{run.name}</Typography>
                        <Typography variant="caption" color="text.secondary" noWrap display="block">{run.filename} &middot; {fmtDateTime(run.created_at)}</Typography>
                    </Box>
                    <IconButton size="small" onClick={(e) => { e.stopPropagation(); onDelete(run); }}><i className="ti ti-trash" style={{ fontSize: 18 }} /></IconButton>
                </Box>
                <Box sx={{ display: "flex", gap: 0.8, flexWrap: "wrap", my: 1.5 }}>
                    <Chip size="small" label={run.industry_label || run.industry} sx={{ bgcolor: "#ede9fe", color: "#4f46e5", fontWeight: 600 }} />
                    <Chip size="small" variant="outlined" label={`${(run.row_count || 0).toLocaleString()} comments`} />
                </Box>
                <Box sx={{ display: "flex", gap: 3, mb: 1.5 }}>
                    <Box><Typography variant="h6" fontWeight={800} sx={{ color: "#ef4444" }}>{h.negative_pct ?? "-"}%</Typography><Typography variant="caption" color="text.secondary">negative</Typography></Box>
                    <Box><Typography variant="h6" fontWeight={800} sx={{ color: nssColor }}>{(h.nss || 0) > 0 ? "+" : ""}{h.nss ?? "-"}</Typography><Typography variant="caption" color="text.secondary">net sentiment</Typography></Box>
                    <Box><Typography variant="h6" fontWeight={800}>{h.churn_intent_count ?? 0}</Typography><Typography variant="caption" color="text.secondary">may leave</Typography></Box>
                </Box>
                {h.top_issue && <Typography variant="body2" color="text.secondary" noWrap>Top problem: <b>{h.top_issue}</b></Typography>}
            </CardContent>
        </Card>
    );
};

const InsightsPage = () => {
    const navigate = useNavigate();
    const dispatch = useDispatch();
    const inputRef = useRef(null);
    const [runs, setRuns] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [file, setFile] = useState(null);
    const [dragOver, setDragOver] = useState(false);
    const [toDelete, setToDelete] = useState(null);

    const load = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const { data } = await api.get("/insights/");
            setRuns(data.data.runs);
        } catch (err) {
            setError(errorMessage(err, "Could not load analyses"));
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => { load(); }, [load]);

    const pick = (f) => { if (f) setFile(f); };

    const confirmDelete = async () => {
        try {
            await api.delete(`/insights/${toDelete.id}`);
            dispatch(showSnackbar({ message: "Analysis deleted", severity: "success" }));
            setToDelete(null);
            load();
        } catch (err) {
            dispatch(showSnackbar({ message: errorMessage(err, "Could not delete"), severity: "error" }));
        }
    };

    return (
        <Box>
            <Typography variant="h5" fontWeight={700} mb={0.5}>Insights Studio</Typography>
            <Typography variant="body2" color="text.secondary" mb={3}>
                Upload customer feedback in any format and get an executive dashboard: sentiment, the problems customers report,
                who may leave, and a recommended solution for every issue. Works for any industry.
            </Typography>

            <input ref={inputRef} type="file" hidden accept=".csv,.tsv,.txt,.json,.jsonl,.xlsx"
                onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
            <Card sx={{ mb: 3, border: `2px dashed ${dragOver ? "#4f46e5" : "#c7d2fe"}`, bgcolor: dragOver ? "#eef2ff" : "#fafaff", boxShadow: "none" }}
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }} onDragLeave={() => setDragOver(false)}
                onDrop={(e) => { e.preventDefault(); setDragOver(false); pick(e.dataTransfer.files?.[0]); }}>
                <CardContent sx={{ textAlign: "center", py: 5 }}>
                    <i className="ti ti-cloud-upload" style={{ fontSize: 46, color: "#4f46e5" }} />
                    <Typography variant="h6" fontWeight={700} mt={1}>Drop a feedback file here</Typography>
                    <Typography variant="body2" color="text.secondary" mb={2}>or choose one from your computer. Column names can be anything; we detect them and you confirm.</Typography>
                    <Button variant="contained" onClick={() => inputRef.current?.click()}><i className="ti ti-file-analytics" style={{ marginRight: 8 }} />Choose file</Button>
                    <Box sx={{ display: "flex", gap: 0.8, justifyContent: "center", flexWrap: "wrap", mt: 2 }}>
                        {FORMATS.map((f) => <Chip key={f} size="small" label={f} variant="outlined" />)}
                    </Box>
                </CardContent>
            </Card>

            <Typography variant="h6" fontWeight={700} mb={1.5}>Previous analyses</Typography>
            {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
            {loading
                ? <Box sx={{ textAlign: "center", py: 5 }}><CircularProgress /></Box>
                : runs.length === 0
                    ? <Typography color="text.secondary">Nothing analysed yet. Upload a file above.</Typography>
                    : (
                        <Grid container spacing={2.5}>
                            {runs.map((r) => (
                                <Grid item xs={12} md={6} lg={4} key={r.id}>
                                    <RunCard run={r} onOpen={(id) => navigate(`/dashboard/insights/${id}`)} onDelete={setToDelete} />
                                </Grid>
                            ))}
                        </Grid>
                    )}

            <UploadAnalyzeDialog file={file} onClose={() => setFile(null)} onDone={(id) => { setFile(null); navigate(`/dashboard/insights/${id}`); }} />

            <Dialog open={Boolean(toDelete)} onClose={() => setToDelete(null)}>
                <DialogTitle>Delete this analysis?</DialogTitle>
                <DialogContent><DialogContentText>"{toDelete?.name}" and all its analysed comments will be removed. The original file is not affected.</DialogContentText></DialogContent>
                <DialogActions>
                    <Button onClick={() => setToDelete(null)}>Cancel</Button>
                    <Button color="error" onClick={confirmDelete}>Delete</Button>
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default InsightsPage;
