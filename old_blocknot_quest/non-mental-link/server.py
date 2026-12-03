import json
import math
import socket
import threading


HOST = "127.0.0.1"
PORT = 9000


def is_finite_number(value):
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and (isinstance(value, int) or math.isfinite(value))
    )


class Client:
    def __init__(self, connection):
        self.connection = connection
        self.name = None
        self.send_lock = threading.Lock()


class ChatServer:
    def __init__(self):
        self.lock = threading.Lock()
        self.event_lock = threading.RLock()
        self.clients = {}
        self.positions = {}

    def send(self, client, message):
        data = (json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8")
        try:
            with client.send_lock:
                client.connection.sendall(data)
            return True
        except OSError:
            return False

    def broadcast(self, message, recipients):
        for client in recipients:
            if not self.send(client, message):
                self.disconnect(client)

    def disconnect(self, client):
        with self.event_lock:
            with self.lock:
                if self.clients.get(client.connection) is not client:
                    name = None
                    recipients = []
                else:
                    del self.clients[client.connection]
                    name = client.name
                    if name is not None:
                        self.positions.pop(name, None)
                    recipients = list(self.clients.values())

            try:
                client.connection.close()
            except OSError:
                pass

            if name is not None:
                self.broadcast({"type": "leave", "name": name}, recipients)

    def handle_join(self, client, message):
        name = message.get("name")
        if not isinstance(name, str) or not name.strip():
            self.send(client, {"type": "error", "reason": "Ім'я має бути непорожнім рядком."})
            return False
        name = name.strip()

        with self.lock:
            if client.name is not None:
                self.send(client, {"type": "error", "reason": "Повторна реєстрація не дозволена."})
                return False
            if any(existing.name == name for existing in self.clients.values()):
                self.send(client, {"type": "error", "reason": "Це ім'я вже використовується."})
                return False

            client.name = name
            self.positions[name] = (0, 0)
            snapshot = {participant: list(position) for participant, position in self.positions.items()}
            recipients = [
                existing
                for existing in self.clients.values()
                if existing is not client
            ]
            self.clients[client.connection] = client
            sent_state = self.send(client, {"type": "state", "positions": snapshot})

        if not sent_state:
            self.disconnect(client)
            return False

        self.broadcast(
            {"type": "move", "name": name, "x": 0, "y": 0},
            recipients,
        )
        return True

    def handle_message(self, client, message):
        with self.event_lock:
            self._handle_message(client, message)

    def _handle_message(self, client, message):
        if not isinstance(message, dict):
            self.send(client, {"type": "error", "reason": "Повідомлення має бути JSON-об'єктом."})
            return

        message_type = message.get("type")
        if client.name is None:
            if message_type == "join":
                self.handle_join(client, message)
            else:
                self.send(client, {"type": "error", "reason": "Спочатку надішліть join."})
            return

        if message_type == "join":
            self.send(client, {"type": "error", "reason": "Повторна реєстрація не дозволена."})
            return

        if message.get("name") != client.name:
            self.send(client, {"type": "error", "reason": "Поле name має відповідати зареєстрованому імені."})
            return

        if message_type == "move":
            x = message.get("x")
            y = message.get("y")
            if not is_finite_number(x) or not is_finite_number(y):
                self.send(client, {"type": "error", "reason": "Координати x та y мають бути скінченними числами."})
                return

            with self.lock:
                if self.clients.get(client.connection) is not client:
                    return
                self.positions[client.name] = (x, y)
                recipients = [
                    existing
                    for existing in self.clients.values()
                    if existing is not client
                ]
            self.broadcast(
                {"type": "move", "name": client.name, "x": x, "y": y},
                recipients,
            )
            return

        if message_type == "chat":
            text = message.get("text")
            if not isinstance(text, str) or not text:
                self.send(client, {"type": "error", "reason": "Текст повідомлення має бути непорожнім рядком."})
                return
            with self.lock:
                recipients = [
                    existing
                    for existing in self.clients.values()
                    if existing is not client
                ]
            self.broadcast(
                {"type": "chat", "name": client.name, "text": text},
                recipients,
            )
            return

        self.send(client, {"type": "error", "reason": "Невідомий тип повідомлення."})

    def handle_connection(self, connection):
        client = Client(connection)
        buffer = b""
        try:
            while True:
                chunk = connection.recv(4096)
                if not chunk:
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    if not line.strip():
                        self.send(client, {"type": "error", "reason": "Порожній рядок не є повідомленням."})
                        continue
                    try:
                        message = json.loads(line.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        self.send(client, {"type": "error", "reason": "Невалідний JSON або кодування UTF-8."})
                        continue
                    self.handle_message(client, message)
        except OSError:
            pass
        finally:
            self.disconnect(client)

    def serve_forever(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((HOST, PORT))
            server_socket.listen()
            print(f"Сервер слухає {HOST}:{PORT}")
            try:
                while True:
                    connection, _ = server_socket.accept()
                    threading.Thread(
                        target=self.handle_connection,
                        args=(connection,),
                        daemon=True,
                    ).start()
            except KeyboardInterrupt:
                print("\nЗавершення роботи сервера.")


if __name__ == "__main__":
    ChatServer().serve_forever()
