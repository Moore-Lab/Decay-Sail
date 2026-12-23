"""Tiny transports. No pyvisa (not installed on worker2).

UsbTmc   : kernel USB-TMC node (/dev/usbtmc*), os.open/write/read; pattern from lab_utils/scope_rtb.py.
SerialLine: USB CDC-ACM serial (/dev/ttyACM*) via pyserial (imported lazily; available in the `cds` env).
FakeTransport: records writes, returns canned query answers; used by the tests and nowhere near hardware.

All transports expose write(cmd), query(cmd) -> str, close().
"""
import os
import time


class UsbTmc:
    def __init__(self, dev, timeout=3.0):
        self.dev = dev
        self.timeout = timeout
        self.fd = os.open(dev, os.O_RDWR)

    def write(self, cmd):
        os.write(self.fd, (cmd + '\n').encode())

    def query(self, cmd):
        # Blocking read, as in scope_rtb.py: the kernel usbtmc driver requests the reply from the instrument only
        # inside read(), so select() never reports the node readable (worker2, 2026-12-22: *IDN? "timed out").
        # The driver's own timeout (default 5 s) raises OSError(ETIMEDOUT) if the instrument never answers.
        self.write(cmd)
        out = bytearray()
        while not out.endswith(b'\n'):
            try:
                chunk = os.read(self.fd, 4096)
            except OSError as e:
                raise TimeoutError(f'{self.dev}: no reply to {cmd!r} ({e})') from e
            if not chunk:
                break
            out += chunk
        return out.decode(errors='replace').strip()

    def close(self):
        try:
            os.close(self.fd)
        except OSError:
            pass


class SerialLine:
    def __init__(self, dev, baud=115200, timeout=3.0):
        import serial  # pyserial, lazy so the Mac tests need not have it
        self.dev = dev
        self.ser = serial.Serial(dev, baudrate=baud, timeout=timeout)

    def write(self, cmd):
        self.ser.write((cmd + '\n').encode())
        self.ser.flush()

    def query(self, cmd):
        self.ser.reset_input_buffer()
        self.write(cmd)
        line = self.ser.readline()
        if not line:
            raise TimeoutError(f'{self.dev}: no reply to {cmd!r}')
        return line.decode(errors='replace').strip()

    def close(self):
        try:
            self.ser.close()
        except Exception:
            pass


class FakeTransport:
    """Records every write/query. `answers` maps a command (or prefix) to a reply."""

    def __init__(self, answers=None, fail_on=None):
        self.log = []
        self.answers = answers or {}
        self.fail_on = fail_on          # substring: raise IOError when a write contains it
        self.closed = False

    def write(self, cmd):
        if self.fail_on and self.fail_on in cmd:
            raise IOError(f'fake failure on {cmd!r}')
        self.log.append(cmd)

    def query(self, cmd):
        self.log.append(cmd)
        for k, v in self.answers.items():
            if cmd.startswith(k):
                return v
        return '0'

    def close(self):
        self.closed = True
