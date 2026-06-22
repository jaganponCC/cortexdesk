import { io, Socket } from "socket.io-client";
import { socketio_port } from "../../../../sites/common_site_config.json";

declare global {
  interface Window {
    site_name: string;
  }
}

let socket: Socket | null = null;

export function initSocket(): Socket {
  if (socket) {
    return socket;
  }

  const siteName = window.site_name || window.location.hostname;
  let url = `${window.location.origin}/${siteName}`;

  // Local Vite dev: connect to bench Socket.IO port directly (matches frappe.realtime.get_host)
  if (import.meta.env.DEV && window.location.port) {
    const port = socketio_port || "9000";
    url = `${window.location.protocol}//${window.location.hostname}:${port}/${siteName}`;
  }

  const opts: Parameters<typeof io>[1] = {
    withCredentials: true,
    reconnectionAttempts: 3,
    // Frappe realtime auth compares Host vs Origin; browsers omit Origin on same-origin polling.
    extraHeaders: {
      Origin: window.location.origin,
    },
  };
  if (window.location.protocol === "https:") {
    opts.secure = true;
  }

  socket = io(url, opts);

  socket.on("connect_error", (err) => {
    console.error("Error connecting to socket.io:", err.message);
  });

  return socket;
}

export function getSocket(): Socket {
  return socket ?? initSocket();
}
