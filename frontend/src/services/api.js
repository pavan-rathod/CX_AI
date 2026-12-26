import axios from "axios";

const API_URL = process.env.REACT_APP_API_URL || "http://localhost:5000/api/v1";

// No default Content-Type on purpose: axios sets application/json for plain-object bodies by itself,
// and for FormData (file uploads) the browser must set multipart/form-data with its boundary.
const api = axios.create({
    baseURL: API_URL,
    timeout: 30000,
});

// Attach the access token to every request
api.interceptors.request.use((config) => {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
});

// Endpoints where a 401 means "wrong credentials", not "expired session"
const AUTH_URLS = ["/auth/login", "/auth/register", "/auth/refresh"];

// On 401: try ONE silent token refresh, then retry the original request
api.interceptors.response.use(
    (res) => res,
    async (err) => {
        const original = err.config;
        const refreshToken = localStorage.getItem("refresh_token");
        const isAuthCall = AUTH_URLS.some((u) => original?.url?.includes(u));

        if (err.response?.status === 401 && original && !original._retry && !isAuthCall && refreshToken) {
            original._retry = true;
            try {
                const { data } = await axios.post(
                    `${API_URL}/auth/refresh`,
                    {},
                    { headers: { Authorization: `Bearer ${refreshToken}` } }
                );
                localStorage.setItem("access_token", data.data.access_token);
                original.headers.Authorization = `Bearer ${data.data.access_token}`;
                return api(original);
            } catch {
                localStorage.removeItem("access_token");
                localStorage.removeItem("refresh_token");
                window.location.href = "/login";
            }
        }
        return Promise.reject(err);
    }
);

export const errorMessage = (err, fallback = "Something went wrong") =>
    err?.response?.data?.message || err?.message || fallback;

export default api;
