import socket
import threading

HOST = '127.0.0.1'
PORT = 5000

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

def receive_messages(client_socket):
    buffer = ''
    try:
        while True:
            lines, buffer, closed = receive_lines(client_socket, buffer)
            if closed:
                print('\nServer closed the connection.')
                break
            for line in lines:
                if line == 'Enter your username:':
                    print(line, end=' ', flush=True)
                else:
                    print(line)
    except (ConnectionResetError, OSError):
        pass

def main():
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((HOST, PORT))
    print(f'Connected to server at {HOST}:{PORT}')

    receive_thread = threading.Thread(target=receive_messages, args=(client_socket,), daemon=True)
    receive_thread.start()

    try:
        while True:
            message = input()
            if message == 'exit':
                break
            send_line(client_socket, message)
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        client_socket.close()


if __name__ == '__main__':
    main()