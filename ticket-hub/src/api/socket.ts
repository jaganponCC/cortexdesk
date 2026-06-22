import { io, type Socket } from "socket.io-client";
import { getBoot } from "@/api/frappe";

let socket: Socket | null = null;

export function getSocketUrl(): string {
  const siteName = getBoot().site_name;
  const { protocol, hostname, port, origin } = window.location;
  if (port === "8000" || port === "8080" || port === "8081") {
    return `${protocol}//${hostname}:9000/${siteName}`;
  }
  return `${origin}/${siteName}`;
}

export function initSocket(): Socket {
  if (socket) return socket;

  socket = io(getSocketUrl(), {
    withCredentials: true,
    reconnectionAttempts: 5,
  });

  socket.on("connect_error", (err) => {
    console.warn("TicketFlow socket connect error:", err.message);
  });

  return socket;
}

export function getSocket(): Socket {
  return socket ?? initSocket();
}
