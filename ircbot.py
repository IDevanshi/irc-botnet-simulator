import argparse
import socket
import random
from time import sleep
from hashlib import sha256


# Our global variables since we use these in multiple functions and need to keep note of.
nickname = f"bot{random.randint(1,1000)}"
nonces = set()
command_count = 0


def dbg(*args):
    if dbg.enabled:
        print(dbg.prefix, *args)
dbg.prefix = "dbg:"
dbg.enabled = True


# Parses command line arguments.
def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("host", help="hostname:port")
    parser.add_argument("channel", help="IRC channel, e.g., #test")
    parser.add_argument("secret", help="shared secret for command authentication")
    parser.add_argument("-d", "--debug", action="store_true")
    return parser.parse_args()


def sep_args(args):
    if ":" not in args.host:        # Error checking for incorrect input for host. 
        print("wrong format friend, use hostname:port")
        exit(-1)
    
    # Separating the hostname:port argument so it's easy to connect to it when needed.
    host, port = args.host.split(":")
    return host, int(port), args.channel, args.secret


def cmd_auth(nonce, mac, cmd, secret):
    global command_count

    if nonce in nonces:
        dbg("Rejected: nonce already used.")
        return False
    
    mac2 = sha256((nonce + secret).encode()).hexdigest()[:8]        # Calculate hash and take the first 8 characters from it.

    if mac2 != mac:         # Don't accept any wrong macs. 
        dbg(f"Rejected: MAC mismatch {mac} != {mac2}")
        return False
    
    nonces.add(nonce)
    command_count += 1      # Increase command count since the command is authenticated and correct. 
    dbg(f"Authenticated command {cmd} with nonce {nonce}")

    return True


def check_server_alive(host, port, timeout=3):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception as e:
        # Any failure means the server isn't reachable, so just return False instead of crashing.
        dbg(f"Server check failed: {e}")
        return False


def handle_command(line, sock, secret, channel):
    parts = line.strip().split()
    if len(parts) < 3:
        dbg("Invalid command format")
        return

    nonce, mac, cmd, *args = parts
    if not cmd_auth(nonce, mac, cmd, secret):   # Drop the command if it doesn't authenticate.
        return

    if cmd == "status":
        sock.sendall(f"PRIVMSG {channel} :-status {nickname} {command_count}\r\n".encode())

    elif cmd == "shutdown":
        sock.sendall(f"PRIVMSG {channel} :-shutdown {nickname}\r\n".encode())
        return "shutdown"           # Signal to the main loop to exit cleanly.

    elif cmd == "attack" and args:
        try:
            host, port = args[0].split(":")         # Get the host and port to attack. 
            port = int(port)

            if not check_server_alive(host, port):  # No point attacking if the target is already down.
                sock.sendall(f"PRIVMSG {channel} :-attack {nickname} FAIL unreachable\r\n".encode())
                return

            with socket.create_connection((host, port), timeout=3) as s:
                s.sendall(f"{nickname} {nonce}\n".encode())

            sock.sendall(f"PRIVMSG {channel} :-attack {nickname} OK\r\n".encode())  # Sends attack message specified in the 
                                                                                    # requirements to destination host.
        except Exception as e:
            sock.sendall(f"PRIVMSG {channel} :-attack {nickname} FAIL {e}\r\n".encode())
            dbg(f"Attack failed: {e}")

    elif cmd == "move" and args:
        host, port = args[0].split(":")
        port = int(port)

        if not check_server_alive(host, port):
            sock.sendall("PRIVMSG {channel} :-move {nickname} FAIL unreachable\r\n".encode())
            return
        sock.sendall(f"PRIVMSG {channel} :-move {nickname}\r\n".encode())
        # Also send this one to the main loop since it also involves changing the state of the bots.
        return ("move", host, port)


def irc_connect(host, port, channel):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((host, port))
    sock.sendall(f"NICK {nickname}\r\n".encode())
    sock.sendall(f"USER {nickname} 0 * :bot\r\n".encode())
    sock.sendall(f"JOIN {channel}\r\n".encode())
    return sock


def main():
    # Get all arguments and separate them into their respective variables. 
    args = parse_args()
    host, port, channel, secret = sep_args(args)
    dbg.enabled = args.debug

    while True: # Handling reconnects, we keep trying until shutdown or KeyboardInterrupt.
        try:
            sock = irc_connect(host, port, channel)
            print(f"Connected to {host}:{port} as {nickname} and joined {channel}")
            buf = ""

            while True:
                data = sock.recv(4096)

                if not data:        # Empty recv means the server closed the connection, break to trigger a reconnect.
                    print("Disconnected.")
                    break

                buf += data.decode(errors="ignore")

                while "\n" in buf:      
                    line, buf = buf.split("\n", 1)      # Peeling off one line at a time, and keep the rest for later.
                    line = line.strip()
                    if not line:
                        continue

                    if line.startswith("PING"):
                        sock.sendall(f"PONG {line.split()[1]}\r\n".encode())
                        continue

                    if "PRIVMSG" in line:
                        try:
                            msg = line.split(" :", 1)[1]
                            result = handle_command(msg, sock, secret, channel)
                            if result == "shutdown":
                                print("Shutting down bot.")
                                sock.close()
                                return
                            elif isinstance(result, tuple) and result[0] == "move": # Get the new host and port and break to reconnect.
                                _, host, port = result
                                print(f"Moving bot to {host}:{port}")
                                sock.close()
                                break
                        except IndexError:
                            continue
        except KeyboardInterrupt:
            print("\nBot signing off (by choice)...")   # Bot decides to leave (this way it's a clean exit).
            try:
                sock.sendall(f"QUIT :Client exiting\r\n".encode())
                sock.close()
            except:
                pass
            break
        
        except Exception as e:
            print("Failed to connect:", e)

        finally:
            try:
                sock.close()
            except:
                pass

        sleep(5)

if __name__ == "__main__":
    main()