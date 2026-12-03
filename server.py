import socket
import threading
from datetime import datetime

HOST = '127.0.0.1'
PORT = 5000
MAX_MESSAGE_BYTES = 1024

clients = {}
clients_lock = threading.Lock()

def send_line(sock, text):
    sock.sendall((text + '\n').encode('utf-8'))

def receive_lines(sock, buffer):
    data = sock.recv(1024)
    if not data:
        return [], buffer, True

    buffer += data.decode('utf-8')
    lines = []
    while '\n' in buffer:
        line, buffer = buffer.split('\n', 1)
        lines.append(line.rstrip('\r'))
    return lines, buffer, False

def broadcast(message, exclude_sock=None):
    with clients_lock:
        targets = [sock for sock in clients if sock != exclude_sock]
    for sock in targets:
        try:
            send_line(sock, message)
        except OSError:
            pass

def validate_username_format(username):
    if not (1 <= len(username) <= 20) or " " in username:
        return False
    return True

def register_client(client_socket, buffer):
    while True:
        send_line(client_socket, 'Enter your username:')
        while '\n' not in buffer:
            lines, buffer, closed = receive_lines(client_socket, buffer)
            if closed:
                return None, buffer
            if lines:
                candidate = lines[0]
                if len(lines) > 1:
                    buffer = '\n'.join(lines[1:]) + ('\n' + buffer if buffer else "\n")
                break

        if not validate_username_format(candidate):
            send_line(client_socket, 'Invalid username. Must be 1-20 characters with no spaces. Please try another.')
            continue

        with clients_lock:
            taken = any(existing.lower() == candidate.lower() for existing in clients.values())
            if not taken:
                clients[client_socket] = candidate
                return candidate, buffer

        send_line(client_socket, 'Username already taken. Please try another.')

def split_utf8_chunks(text, max_bytes=MAX_MESSAGE_BYTES):
    chunks = []
    current_chars = []
    current_bytes = 0

    for ch in text:
        ch_bytes = len(ch.encode('utf-8'))

        if current_bytes + ch_bytes > max_bytes and current_chars:
            current_text = ''.join(current_chars)
            last_space = current_text.rfind(' ')

            if last_space != -1:
                chunks.append(current_text[:last_space])
                current_chars = list(current_text[last_space + 1:] + ch)
                current_bytes = len(''.join(current_chars).encode('utf-8'))
            else:
                chunks.append(current_text)
                current_chars = [ch]
                current_bytes = ch_bytes
        else:
            current_chars.append(ch)
            current_bytes += ch_bytes

    if current_chars:
        chunks.append(''.join(current_chars))

    return chunks

def handle_command(client_socket, command_line):
    cmd = command_line.strip().lower()

    if cmd == '/users':
        with clients_lock:
            online_users = list(clients.values())
        lines = ["Currently online:"]
        for idx, name in enumerate(online_users, start=1):
            lines.append(f"{idx}. {name}")
        lines.append(f"Total users: {len(online_users)}")
        send_line(client_socket, "\n".join(lines))

    elif cmd == '/quit':
        return 'QUIT'
    else:
        send_line(client_socket, f'Unknown command: {cmd}. Available commands: /users, /quit')

def handle_client(client_socket, client_addr):
    buffer = ''
    username = None
    try:
        username, buffer = register_client(client_socket, buffer)
        if username is None:
            return

        print(f"{client_addr[0]}:{client_addr[1]} registered as '{username}'")
        send_line(client_socket, f'Welcome, {username}! Type /users to see who is online or /quit to leave.')
        broadcast(f"*** {username} joined the chat ***", exclude_sock=client_socket)

        while True:
            if '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                lines = [line.rstrip("\r")]
            else:
                lines, buffer, closed = receive_lines(client_socket, buffer)
                if closed:
                    break

            for line in lines:
                if not line.strip():
                    continue
                if line.startswith('/'):
                    action = handle_command(client_socket, line)
                    if action == 'QUIT':
                        return
                    continue
                
                timestamp = datetime.now().strftime('%H:%M:%S')
                for chunk in split_utf8_chunks(line, MAX_MESSAGE_BYTES):
                    formatted = f'[{timestamp}] {username}: {chunk}'
                    print(formatted)
                    broadcast(formatted, exclude_sock=client_socket)

    except (ConnectionResetError, OSError):
        pass
    finally:
        with clients_lock:
            removed_user = clients.pop(client_socket, None)
        client_socket.close()
        if removed_user:
            print(f"User '{removed_user}' disconnected.")
            broadcast(f'*** {removed_user} left the chat ***')
        else:
            print(f'Client disconnected before registering: {client_addr[0]}:{client_addr[1]}')

def server_console():
    try:
        while True:
            command = input().strip()
            if not command:
                continue
            if command.startswith('/announce'):
                announcement = command[len("/announce"):].strip()
                if not announcement:
                    print("Usage: /announce <message>")
                    continue
                formatted = f"[SERVER ANNOUNCEMENT] {announcement}"
                print(formatted)
                broadcast(formatted)
            else:
                print("Unknown server command. Use: /announce <message>")
    except (EOFError, OSError):
        pass
        

def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.settimeout(1.0)
    server_socket.listen()
    print(f'Server is listening on {HOST}:{PORT}')

    console_thread = threading.Thread(target=server_console, daemon=True)
    console_thread.start()

    try:
        while True:
            try:
                client_socket, client_address = server_socket.accept()
            except socket.timeout:
                continue

            print(f'Client connected from {client_address[0]}:{client_address[1]}')
            thread = threading.Thread(target=handle_client, args=(client_socket, client_address), daemon=True)
            thread.start()

    except KeyboardInterrupt:
        print('\nShutting down Server...')
    finally:
        server_socket.close()


if __name__ == '__main__':
    main()