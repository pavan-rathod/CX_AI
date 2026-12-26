// ---------------------------
// KNOWLEDGE BASE - search articles, browse documents, (manager/admin) add new ones
// ---------------------------
import React, { useCallback, useEffect, useState } from "react";
import {
    Alert, Box, Button, Card, CardContent, Chip, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle,
    InputAdornment, MenuItem, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import api, { errorMessage } from "../../services/api";
import { showSnackbar } from "../../store/slices/uiSlice";
import EmptyState from "../../components/common/EmptyState";
import { KB_EDITOR_ROLES, fmtDate } from "../../utils/helpers";

const DOC_TYPES = ["faq", "sop", "policy", "manual"];

const AddDocDialog = ({ onClose, onAdded }) => {
    const dispatch = useDispatch();
    const [form, setForm] = useState({ title: "", doc_type: "faq", content: "" });
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState(null);

    const submit = async () => {
        setSaving(true);
        setError(null);
        try {
            await api.post("/rag/ingest-doc", form);
            dispatch(showSnackbar({ message: "Article added to the knowledge base", severity: "success" }));
            onAdded();
            onClose();
        } catch (err) {
            setError(errorMessage(err, "Could not add article"));
        } finally {
            setSaving(false);
        }
    };

    return (
        <Dialog open onClose={onClose} fullWidth maxWidth="sm">
            <DialogTitle>Add knowledge base article</DialogTitle>
            <DialogContent>
                {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
                <TextField fullWidth label="Title" value={form.title} sx={{ mt: 1, mb: 2 }}
                    onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))} />
                <TextField select fullWidth label="Type" value={form.doc_type} sx={{ mb: 2 }}
                    onChange={(e) => setForm((p) => ({ ...p, doc_type: e.target.value }))}>
                    {DOC_TYPES.map((t) => <MenuItem key={t} value={t} sx={{ textTransform: "uppercase" }}>{t}</MenuItem>)}
                </TextField>
                <TextField fullWidth multiline rows={8} label="Content" value={form.content}
                    onChange={(e) => setForm((p) => ({ ...p, content: e.target.value }))} />
            </DialogContent>
            <DialogActions sx={{ px: 3, pb: 2 }}>
                <Button onClick={onClose}>Cancel</Button>
                <Button variant="contained" disabled={saving || !form.title.trim() || !form.content.trim()} onClick={submit}>
                    {saving ? "Saving..." : "Add article"}
                </Button>
            </DialogActions>
        </Dialog>
    );
};

const KnowledgeBasePage = () => {
    const { user } = useSelector((s) => s.auth);
    const canEdit = KB_EDITOR_ROLES.includes(user?.role);

    const [docs, setDocs] = useState([]);
    const [loadingDocs, setLoadingDocs] = useState(true);
    const [docsError, setDocsError] = useState(null);

    const [query, setQuery] = useState("");
    const [results, setResults] = useState(null);
    const [searching, setSearching] = useState(false);
    const [searchError, setSearchError] = useState(null);
    const [adding, setAdding] = useState(false);

    const loadDocs = useCallback(async () => {
        setLoadingDocs(true);
        setDocsError(null);
        try {
            const { data } = await api.get("/rag/documents");
            setDocs(data.data.documents);
        } catch (err) {
            setDocsError(errorMessage(err, "Could not load documents"));
        } finally {
            setLoadingDocs(false);
        }
    }, []);

    useEffect(() => { loadDocs(); }, [loadDocs]);

    const search = async (e) => {
        e.preventDefault();
        if (!query.trim()) return;
        setSearching(true);
        setSearchError(null);
        try {
            const { data } = await api.post("/rag/search", { query: query.trim(), n: 5 });
            setResults(data.data.results);
        } catch (err) {
            setSearchError(errorMessage(err, "Search failed"));
        } finally {
            setSearching(false);
        }
    };

    return (
        <Box>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 3, gap: 2, flexWrap: "wrap" }}>
                <Box>
                    <Typography variant="h5" fontWeight={700} mb={0.5}>Knowledge Base</Typography>
                    <Typography variant="body2" color="text.secondary">Search SOPs, policies and FAQs that power the AI Copilot</Typography>
                </Box>
                {canEdit && (
                    <Button variant="contained" onClick={() => setAdding(true)}>
                        <i className="ti ti-plus" style={{ marginRight: 6 }} /> Add article
                    </Button>
                )}
            </Box>

            <Card sx={{ mb: 2.5 }}>
                <CardContent sx={{ p: 3 }}>
                    <form onSubmit={search}>
                        <TextField fullWidth size="small" placeholder="Search e.g. refund for debited payment..." value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            InputProps={{
                                startAdornment: <InputAdornment position="start"><i className="ti ti-search" /></InputAdornment>,
                                endAdornment: (
                                    <Button type="submit" size="small" disabled={searching || !query.trim()}>
                                        {searching ? <CircularProgress size={16} /> : "Search"}
                                    </Button>
                                ),
                            }} />
                    </form>

                    {searchError && <Alert severity="error" sx={{ mt: 2 }}>{searchError}</Alert>}
                    {results && (
                        <Box sx={{ mt: 2 }}>
                            {results.length === 0
                                ? <Typography variant="body2" color="text.secondary">No matching articles. Try different keywords.</Typography>
                                : results.map((r, i) => (
                                    <Box key={i} sx={{ p: 2, mb: 1.5, bgcolor: "#f8fafc", borderRadius: 2, border: "1px solid #e2e8f0" }}>
                                        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 0.5 }}>
                                            <Typography variant="subtitle2" fontWeight={700}>
                                                {r.metadata?.title || r.metadata?.doc_id || "Article"}
                                            </Typography>
                                            <Chip size="small" label={`${Math.round((1 - (r.distance ?? 1)) * 100)}% match`}
                                                sx={{ bgcolor: "#ede9fe", color: "#4f46e5", fontWeight: 600, fontSize: 11 }} />
                                        </Box>
                                        <Typography variant="body2" color="text.secondary">{r.content}</Typography>
                                    </Box>
                                ))}
                        </Box>
                    )}
                </CardContent>
            </Card>

            <Card>
                <CardContent sx={{ p: 3 }}>
                    <Typography variant="h6" fontWeight={600} mb={2}>Articles ({docs.length})</Typography>
                    {docsError && <Alert severity="error" sx={{ mb: 2 }}>{docsError}</Alert>}
                    {loadingDocs
                        ? <Box sx={{ textAlign: "center", py: 4 }}><CircularProgress /></Box>
                        : docs.length === 0
                            ? <EmptyState icon="ti-book" title="No articles yet" subtitle={canEdit ? "Add your first article" : "A manager can add articles"} />
                            : (
                                <TableContainer>
                                    <Table size="small">
                                        <TableHead>
                                            <TableRow>
                                                <TableCell>Title</TableCell>
                                                <TableCell>Type</TableCell>
                                                <TableCell>Chunks</TableCell>
                                                <TableCell>Added</TableCell>
                                            </TableRow>
                                        </TableHead>
                                        <TableBody>
                                            {docs.map((d) => (
                                                <TableRow key={d.id} hover>
                                                    <TableCell>{d.title}</TableCell>
                                                    <TableCell><Chip size="small" variant="outlined" label={d.doc_type} sx={{ textTransform: "uppercase", fontSize: 10 }} /></TableCell>
                                                    <TableCell>{d.chunk_count}</TableCell>
                                                    <TableCell>{fmtDate(d.created_at)}</TableCell>
                                                </TableRow>
                                            ))}
                                        </TableBody>
                                    </Table>
                                </TableContainer>
                            )}
                </CardContent>
            </Card>

            {adding && <AddDocDialog onClose={() => setAdding(false)} onAdded={loadDocs} />}
        </Box>
    );
};

export default KnowledgeBasePage;
