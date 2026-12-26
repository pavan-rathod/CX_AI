import React, { useState, useEffect } from "react";
import { Box, Card, CardContent, TextField, Button, Typography, Link, Alert, MenuItem, InputAdornment, IconButton } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { useNavigate, Link as RouterLink } from "react-router-dom";
import { register, clearError } from "../../store/slices/authSlice";
import { roleHomePath } from "../../utils/helpers";

const ROLES = [
    { value:"customer", label:"Customer" },
    { value:"agent", label:"Support Agent" },
    { value:"team_leader", label:"Team Leader" },
    { value:"manager", label:"Manager" },
    { value:"executive", label:"Executive" },
];

const RegisterPage = () => {
    const dispatch = useDispatch();
    const navigate = useNavigate();
    const { loading, error, user } = useSelector((s) => s.auth);
    const [ form, setForm ] = useState({ email:"", password:"", full_name:"", role:"customer" });
    const [ showPwd, setShowPwd ] = useState(false);

    useEffect(() => {
        if (user) navigate(roleHomePath(user.role), { replace:true });
        return () => dispatch(clearError());
    }, [user, navigate, dispatch]);

    const handleSubmit = (e) => {
        e.preventDefault();
        dispatch(register(form));
    };

    const set = (key) => (e) => setForm((p) => ({ ...p, [key]:e.target.value }));

    return (
        <Box sx={{ minHeight:"100vh", display:"flex", alignItems:"center", justifyContent:"center", background:"linear-gradient(135deg,#1e1b4b 0%,#312e81 50%,#4333ca 100%)" }}>
            <Card sx={{ width:"100%", maxWidth:440, mx:2 }}>
                <CardContent sx={{ p:4 }}>
                    <Box sx={{ textAlign:"center", mb:3 }}>
                        <Box sx={{ display:"inline-flex", alignItems:"center", justifyContent:"center", width:52, height:52, borderRadius:2, background:"linear-gradient(135deg,#4f46e5,#4f46e5,#7c3aed)", mb:1.5 }}>
                            <i className="ti ti-brain" style={{ fontSize:25, color:"#fff" }} />
                        </Box>
                        <Typography variant="h5" fontWeight={700}>Create Account</Typography>
                        <Typography variant="body2" color="text.secondary">Join CX AI Platform</Typography>
                    </Box>

                    {error && <Alert severity="error" sx={{ mb:2, borderRadius:2 }}>{error}</Alert>}

                    <form onSubmit={handleSubmit}>
                        <TextField fullWidth label="Full Name" value={form.full_name}
                        onChange={set("full_name")} sx={{ mb:2 }}/>

                        <TextField fullWidth label="Email" type="email" value={form.email}
                        onChange={set("email")} sx={{ mb:2 }} required />

                        <TextField fullWidth label="Password" type={showPwd?"text":"password"} helperText="At least 8 characters"
                        value={form.password} onChange={set("password")} sx={{ mb:2 }} required
                        
                        InputProps={{ endAdornment:(
                            <InputAdornment position="end">
                                <IconButton onClick={() => setShowPwd((p) => !p)} edge="end">
                                  <i className={`ti ${showPwd?"ti-eye-off":"ti-eye"}`} style={{ fontSize:18 }} />  
                                </IconButton>
                            </InputAdornment>
                        )}}
                        />

                        <TextField fullWidth select label="Role" value={form.role}
                        onChange={set("role")} sx={{ mb:3 }}>
                            {ROLES.map((r) => <MenuItem key={r.value} value={r.value}>{r.label}</MenuItem> )}
                        </TextField>

                        <Button fullWidth variant="contained" type="submit" size="large"
                        disabled={loading} sx={{ py:1.4, mb:2 }}>
                            {loading ? "Creating account..." : "Create Account"}
                        </Button>
                    </form>
                    <Typography variant="body2" textAlign="center" color="text.secondary">
                        Already have an account?{" "}
                        <Link component={RouterLink} to="/login" fontWeight={600}>Sign In</Link>
                    </Typography>
                </CardContent>
            </Card>
        </Box>
    );
};

export default RegisterPage;