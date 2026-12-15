#!/usr/bin/env python3
"""Rocky's Wi-Fi console: the same commands as the Serial Monitor, from a laptop.

Join Rocky's network first ("Rocky"; the password is WIFI_AP_PASS in firmware/rocky/config.h), then:

    python3 rocky_udp.py                      type commands; Ctrl+C to quit
    python3 rocky_udp.py emote wave           one command, then exit

With Rocky on a phone hotspot instead (WIFI_STA_SSID set), give its address first:

    python3 rocky_udp.py --host rocky.local   (or the IP that `wifi` prints on the serial console)

Plain Python 3, nothing to install.
"""

import argparse
import socket

PORT = 4210  # UDP_PORT in config.h


def main():
    ap = argparse.ArgumentParser(description="Rocky's Wi-Fi console")
    ap.add_argument("--host", default="192.168.4.1", help="Rocky's address (its own network: 192.168.4.1)")
    ap.add_argument("command", nargs="*", help="one command to send, e.g. emote wave")
    a = ap.parse_args()

    addr = (socket.gethostbyname(a.host), PORT)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(line):
        sock.sendto(line.encode() + b"\n", addr)
        sock.settimeout(1.0)  # the first reply comes within a few ms; a long one may follow in pieces
        got = False
        try:
            while True:
                data, _ = sock.recvfrom(2048)
                got = True
                print(data.decode(errors="replace"), end="")
                sock.settimeout(0.2)
        except socket.timeout:
            if not got:
                print("(no reply: is this laptop on Rocky's network?)")

    if a.command:
        send(" ".join(a.command))
        return
    print(f"Rocky at {addr[0]}, UDP {PORT}. Type h for the commands, Ctrl+C to quit.")
    try:
        while True:
            line = input("> ").strip()
            if line:
                send(line)
    except (KeyboardInterrupt, EOFError):
        print()


if __name__ == "__main__":
    main()
