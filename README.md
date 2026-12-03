# Campus Connect — Multi-Client TCP Communication System

A command-line multi-client TCP chat application built with Python's built-in `socket` and `threading` libraries for the Computer Networks Socket Programming Assignment (K. N. Toosi University of Technology).

Multiple clients connect to a central server over TCP (`127.0.0.1:5000`), register unique usernames, exchange timestamped group messages, query active users, and receive server announcements.

---

## Features

* **Centralized Multi-Client TCP Architecture:** Uses IPv4 TCP (`AF_INET`, `SOCK_STREAM`) with `SO_REUSEADDR` enabled and one dedicated daemon thread per connected client.
* **Newline-Delimited UTF-8 Message Framing:** Every message in both directions is UTF-8 encoded and terminated with `\n`. Both server and client maintain independent receive buffers to extract complete lines across arbitrary TCP `recv()` boundaries.
* **Username Registration & Validation:**
  * Enforces 1–20 characters with no spaces.
  * Case-insensitive uniqueness across currently connected users (e.g., `Alice` and `alice` conflict).
  * Rejects invalid or taken names and prompts the user to retry on the same connection.
  * Automatically releases usernames upon disconnection.
* **Group Chat with Server Timestamps & UTF-8 Chunking:**
  * Broadcasts non-command messages to all other connected clients in `[HH:MM:SS] <username>: <message>` format (excluding the sender).
  * Ignores empty/whitespace-only lines.
  * Automatically splits messages exceeding 1024 UTF-8 bytes along valid character and word boundaries without corrupting multi-byte characters.
* **Client Commands:**
  * `/users` — Returns a numbered list of currently online users and total count exclusively to the requesting client.
  * `/quit` — Cleanly disconnects the client, closes sockets on both ends, and notifies remaining users.
* **Server Operator Announcements:**
  * Dedicated server console thread supports `/announce <message>` to broadcast `[SERVER ANNOUNCEMENT] <message>` to all online clients.
* **Graceful & Abrupt Disconnect Handling:**
  * Detects voluntary `/quit`, `Ctrl+C`, closed terminals, and socket resets, removing the user from shared state (protected by `threading.Lock`) and notifying remaining clients (`*** <username> left the chat ***`).
  * Handles connection refusal and server shutdowns cleanly on the client without unhandled tracebacks.

---

## Prerequisites

* **Python:** Python 3.8 or higher (tested with Python 3.x)
* **Dependencies:** None — uses only Python standard library modules (`socket`, `threading`, `datetime`, `os`).

---

## Project Structure

```text
campus_connect/
├── server.py      # Central multi-threaded TCP server
├── client.py      # Command-line TCP chat client
└── README.md      # Project documentation and usage guide
```

---

## How to Run

Open separate terminal windows for the server and each client (at least 3 clients recommended for full testing).

### 1. Start the Server

In the first terminal window:

```bash
python server.py
```

*(Use `python3 server.py` on macOS/Linux if `python` points to Python 2.)*

Expected output:
```text
Server is listening on 127.0.0.1:5000
```

### 2. Start One or More Clients

In each additional terminal window:

```bash
python client.py
```

When prompted, enter a valid username (1–20 characters, no spaces):

```text
Connected to server at 127.0.0.1:5000
Enter your username: Alice
Welcome, Alice! Type /users to see who is online or /quit to leave.
```

---

## Usage & Commands

### Client Commands
| Input | Behavior |
| :--- | :--- |
| `<text>` | Sends a group message broadcast to all other connected clients as `[HH:MM:SS] <username>: <text>`. |
| `/users` | Displays the numbered list of currently online users and total count (visible only to you). |
| `/quit` | Disconnects from the server and exits the client cleanly. |

### Server Console Commands
While `server.py` is running, type directly into the server terminal:

| Command | Behavior |
| :--- | :--- |
| `/announce <message>` | Broadcasts `[SERVER ANNOUNCEMENT] <message>` to all connected clients. |
| `Ctrl+C` | Shuts down the server cleanly. |

---

## Configuration

Host and port constants are defined at the top of both `server.py` and `client.py`:

```python
HOST = '127.0.0.1'
PORT = 5000
```

To test across machines on a local network, update `HOST` in `server.py` to `'0.0.0.0'` (or the server's LAN IP) and set `HOST` in `client.py` to the server's IP address.

---

## Future Improvements & Next Steps

While this version intentionally keeps the architecture focused on core TCP socket fundamentals, here are several natural extensions for future iterations:

* **Direct / Private Messaging (`/msg <user> <text>`):** Route private messages exclusively between two specific online users instead of broadcasting to the entire room.
* **Chat Rooms & Channels (`/join <room>`, `/rooms`):** Partition users into separate topic channels so messages are scoped to the active room.
* **Encrypted Connections (`ssl` / TLS):** Wrap TCP sockets with Python's built-in `ssl` module using self-signed or CA certificates to protect messages in transit.
* **Message History & Persistence:** Store recent messages in memory or SQLite so newly connected clients receive the last $N$ messages upon joining.
* **Event-Driven I/O (`selectors` or `asyncio`):** Replace the thread-per-client model with non-blocking I/O multiplexing to scale efficiently to thousands of concurrent connections.
* **Heartbeat / Idle Timeout Detection:** Add periodic `PING`/`PONG` health checks to detect half-open TCP connections when a client loses network connectivity silently.
* **Command-Line Arguments (`argparse`):** Allow configuring `--host` and `--port` at startup without editing top-of-file constants.
* **Rich Terminal UI (`curses` / `rich`):** Separate the incoming message feed from the active input line so incoming broadcasts never interrupt mid-sentence typing.