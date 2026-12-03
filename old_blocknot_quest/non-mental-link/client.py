import json
import math
import socket
import threading


HOST = "127.0.0.1"
PORT = 9000


def send_message(connection, send_lock, message):
    data = (json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8")
    with send_lock:
        connection.sendall(data)


def display_message(message):
    message_type = message.get("type")
    if message_type == "state":
        positions = message.get("positions", {})
        print("Поточні позиції:")
        if not positions:
            print("  Учасників немає.")
        for name, position in positions.items():
            print(f"  {name}: ({position[0]}, {position[1]})")
    elif message_type == "move":
        print(f"[позиція] {message.get('name')}: ({message.get('x')}, {message.get('y')})")
    elif message_type == "chat":
        print(f"[чат] {message.get('name')}: {message.get('text')}")
    elif message_type == "leave":
        print(f"[сервер] {message.get('name')} відключився.")
    elif message_type == "error":
        print(f"[помилка] {message.get('reason')}")
    else:
        print(f"[сервер] {message}")


def receive_messages(connection, stopped):
    try:
        with connection.makefile("rb") as stream:
            for line in stream:
                try:
                    message = json.loads(line.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    print("[помилка] Сервер надіслав невалідне повідомлення.")
                    continue
                if isinstance(message, dict):
                    display_message(message)
                else:
                    print("[помилка] Сервер надіслав повідомлення невідомого формату.")
    except OSError as error:
        if not stopped.is_set():
            print(f"[помилка] З'єднання перервано: {error}")
    finally:
        stopped.set()
        print("[сервер] З'єднання закрито.")


def main():
    name = ""
    while not name:
        name = input("Ваше ім'я: ").strip()
        if not name:
            print("Ім'я не може бути порожнім.")

    try:
        connection = socket.create_connection((HOST, PORT))
    except OSError as error:
        print(f"Не вдалося підключитися до {HOST}:{PORT}: {error}")
        return

    stopped = threading.Event()
    send_lock = threading.Lock()
    try:
        send_message(connection, send_lock, {"type": "join", "name": name})
        threading.Thread(
            target=receive_messages,
            args=(connection, stopped),
            daemon=True,
        ).start()
        print("Введіть текст для чату, /move X Y для зміни позиції або /quit для виходу.")

        while not stopped.is_set():
            try:
                text = input("> ")
            except EOFError:
                break

            if text == "/quit":
                break
            if text.startswith("/move"):
                parts = text.split()
                if len(parts) != 3 or parts[0] != "/move":
                    print("Формат команди: /move X Y")
                    continue
                try:
                    x, y = float(parts[1]), float(parts[2])
                except ValueError:
                    print("Координати мають бути числами.")
                    continue
                if not math.isfinite(x) or not math.isfinite(y):
                    print("Координати мають бути скінченними числами.")
                    continue
                outgoing = {"type": "move", "name": name, "x": x, "y": y}
            else:
                if not text:
                    continue
                outgoing = {"type": "chat", "name": name, "text": text}

            try:
                send_message(connection, send_lock, outgoing)
            except OSError as error:
                print(f"[помилка] Не вдалося надіслати повідомлення: {error}")
                break
    except (OSError, KeyboardInterrupt) as error:
        if isinstance(error, OSError):
            print(f"[помилка] З'єднання перервано: {error}")
    finally:
        stopped.set()
        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        connection.close()


if __name__ == "__main__":
    main()
