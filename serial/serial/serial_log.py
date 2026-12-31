"""Logs each line that a serial adapter receives, and waits for it when it is gone."""

import os
import signal
import sys
import time

import serial

# The path in the container (compose.yaml).
PORT = os.environ.get("SERIAL_PORT") or "/dev/ttyUSB0"
# A sender that never ends a line must not fill the memory.
LONGEST = 1024


def log(text):
    print(text, flush=True)


def plain(line):
    """What comes over the wire is not trusted: no control characters in the log."""
    text = line.decode("utf-8", "replace").rstrip("\r")
    return "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in text)


def read(port):
    buffer = b""
    while True:
        # Raises when the adapter is pulled out.
        buffer += port.read(port.in_waiting or 1)
        *lines, buffer = buffer.split(b"\n")
        for line in lines:
            log(f"received: {plain(line[:LONGEST])}")
        if len(buffer) > LONGEST:
            log(f"received: {plain(buffer[:LONGEST])}")
            buffer = b""


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    speed = os.environ.get("SERIAL_BAUD") or "9600"
    if not (speed.isascii() and speed.isdigit()):
        sys.exit("SERIAL_BAUD is not a number")
    said = None
    while True:
        try:
            with serial.Serial(PORT, int(speed), timeout=1, exclusive=True) as port:
                log(f"reading {PORT} at {speed} baud")
                said = None
                read(port)
        except (OSError, ValueError, serial.SerialException) as error:
            if str(error) != said:
                said = str(error)
                log(f"cannot read the adapter: {said}; trying again every 2 seconds")
            time.sleep(2)


main()
