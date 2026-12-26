// Login Page 
import React, { useState, useEffect } from "react";
import { Box, Card, CardContent, TextField, Button, Typography, Link, Alert, InputAdornment, IconButton, Divider } from "@mui/material";
import { useDispatch, useSelector } from "react-redux";
import { useNavigate, Link as RouterLink } from "react-router-dom";
import { login, clearError } from "../../store/slices/authSlice";
import { roleHomePath } from "../../utils/helpers";

const LoginPage = () => {
    const dispatch = useDispatch();
    const navigate = useNavigate();
    const { loading, error, user } = useSelector((s) => s.auth);
    const [form, setForm] = useState({ email:"", password:"" });
    const [showPwd, setShowPwd] = useState(false);

    useEffect(() => {
        if (user) navigate(roleHomePath(user.role), { replace:true });
        return () => dispatch(clearError());
    }, [user, navigate, dispatch]);

    const handleSubmit = (e) => {
        e.preventDefault();
        dispatch(login(form));
    };

    const demoLogin = (role) => {
        dispatch(login({ email:`${role}@demo.cx`, password:"Demo@1234" }));
    };

    return (
        <Box sx={{ minHeight:"100vh", display:"flex", alignItems:"center", justifyContent:"center", background:"linear-gradient(135deg,#1e1b4b 0%,#312e81 50%,#4338ca 100%)" }} >
            <Card sx={{ width:"100%", maxWidth:420, mx:2 }}>
                <CardContent sx={{ p:4 }}>

                    {/* Brand */}
                    <Box sx={{ textAlign:"center", mb:4 }}>
                        <Box sx={{ display:"inline-flex", alignItems:"center", justifyContent:"center", width:56, height:56, borderRadius:2, background:"linear-gradient(135deg,#4f46e5,#7c3aed)", mb:2}}>
                            <i className="ti ti-brain" style={{ fontSize:28, color:"#fff" }} />
                        </Box>
                        <Typography variant="h5" fontWeight={700}>CX AI</Typography>
                        <Typography variant="body2" color="text.secondary">Customer Experience Intelligence</Typography>
                    </Box>

                    {error && <Alert severity="error" sx={{ mb:2, borderRadius:2 }}>{error}</Alert>}
                    <form onSubmit={handleSubmit}>
                        <TextField fullWidth label="Email" type="email" value={form.email}
                        onChange={(e) => setForm((p) => ({ ...p, email:e.target.value }))}
                        sx={{ mb:2 }} required autoFocus />

                        <TextField fullWidth label="Password" type={showPwd ? "text":"password"}
                        value={form.password}
                        onChange={(e) => setForm((p) => ({ ...p, password:e.target.value }))}
                        sx={{ mb:3 }} required
                        InputProps={{ endAdornment:(
                            <InputAdornment position="end">
                                <IconButton onClick={() => setShowPwd((p) => !p)} edge="end">
                                    <i className={`ti ${showPwd?"ti-eye-off":"ti-eye"}`} style={{ fontSize:18 }} />
                                </IconButton>
                            </InputAdornment>
                        )}}
                        />

                        <Button fullWidth variant="contained" type="submit" size="large" disabled={loading} sx={{ py:1.4, mb:2 }}>
                            {loading ? "Signing in..." : "Sign In"}
                        </Button>
                    </form>

                    <Divider sx={{ my:2 }}>
                        <Typography variant="caption" color="text.secondary">
                            Demo Accounts 
                        </Typography>
                    </Divider>

                    <Box sx={{ display:"flex", flexWrap:"wrap", gap:1, justifyContent:"center", mb:2 }}>
                        {["customer","agent","team_leader","manager","executive","admin"].map((role) => (
                            <Button key={role} size="small" variant="outlined"
                            onClick={() => demoLogin(role)} disabled={loading}
                            sx={{ fontSize:11, borderRadius:2, textTransform:"capitalize", py:0.5 }}
                            >
                                {role.replace("_"," ")}
                            </Button>
                        ))}
                    </Box>

                    <Typography variant="body2" textAlign="center" color="text.secondary">
                        Don&apos;t have an account?{" "}
                        <Link component={RouterLink} to="/register" fontWeight={600}>
                        Register
                        </Link>
                    </Typography>
                </CardContent>
            </Card>
        </Box>
    );
};

export default LoginPage;