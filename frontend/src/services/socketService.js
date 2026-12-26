import { io } from "socket.io-client";

const SOCKET_URL = process.env.REACT_APP_SOCKET_URL || "http://localhost:5000";

let socket = null;

export const connectSocket = () => {
    if (!socket) {
        socket = io(SOCKET_URL, {
            auth: { token: localStorage.getItem("access_token") },
            // default transports (polling -> websocket upgrade) work with every backend async mode
            reconnection: true,
            reconnectionDelay: 2000,
            reconnectionAttempts: 10,
        });

        socket.on("connect", () => console.log("WebSocket connected:", socket.id));
        socket.on("disconnect", () => console.log("WebSocket disconnected"));
        socket.on("connect_error", (err) => console.warn("WebSocket error:", err.message));
    }
    return socket;
};

export const disconnectSocket = () => {
    if (socket) {
        socket.disconnect();
        socket = null;
    }
};

export const getSocket = () => socket;
