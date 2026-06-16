#!/usr/bin/env python3
"""Control channel 1 of an HMP2020 power supply over its USB serial port."""

from __future__ import annotations

import argparse
import sys
import time

import serial


DEFAULT_DEVICE = "/dev/serial/by-id/usb-HAMEG_HAMEG_HO720_100029404217-if00-port0"


class HMP2020:
    def __init__(self, device: str, baudrate: int = 9600, timeout: float = 1.0) -> None:
        self.ser = serial.Serial(
            port=device,
            baudrate=baudrate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=timeout,
            write_timeout=timeout,
        )

    def close(self) -> None:
        self.ser.close()

    def write(self, command: str) -> None:
        self.ser.write(f"{command}\n".encode("ascii"))
        self.ser.flush()
        time.sleep(0.05)

    def query(self, command: str) -> str:
        self.write(command)
        response = self.ser.readline().decode("ascii", errors="replace").strip()
        if not response:
            raise RuntimeError(f"No response for query: {command}")
        return response

    def select_channel_1(self) -> None:
        self.write("INST OUT1")

    def apply_channel_1(self, voltage: float, current: float) -> None:
        self.select_channel_1()
        self.write(f"APPL {voltage:.3f},{current:.3f}")

    def set_channel_1_output(self, enabled: bool) -> None:
        self.select_channel_1()
        self.write(f"OUTP {'ON' if enabled else 'OFF'}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Control HMP2020 channel 1 over the USB serial interface."
    )
    parser.add_argument(
        "state",
        choices=("on", "off"),
        help="Turn channel 1 on or off after applying the configured voltage/current.",
    )
    parser.add_argument(
        "--device",
        default=DEFAULT_DEVICE,
        help=f"Serial device path. Default: {DEFAULT_DEVICE}",
    )
    parser.add_argument(
        "--voltage",
        type=float,
        default=5.0,
        help="Voltage to apply to channel 1 in volts. Default: 5.0",
    )
    parser.add_argument(
        "--current",
        type=float,
        default=3.0,
        help="Current limit to apply to channel 1 in amps. Default: 3.0",
    )
    parser.add_argument(
        "--baudrate",
        type=int,
        default=9600,
        help="Serial baud rate for the virtual COM port. Default: 9600",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not 0.0 <= args.voltage <= 32.05:
        raise SystemExit("--voltage must be between 0.0 and 32.05 V")
    if not 0.0 < args.current <= 5.0:
        raise SystemExit("--current must be between 0.0 and 5.0 A for an HMP2020")

    supply = HMP2020(args.device, baudrate=args.baudrate)
    try:
        idn = supply.query("*IDN?")
        supply.set_channel_1_output(False)
        supply.apply_channel_1(args.voltage, args.current)
        supply.set_channel_1_output(args.state == "on")
    finally:
        supply.close()

    print(f"Connected to: {idn}")
    print(
        f"Channel 1 set to {args.voltage:.3f} V, {args.current:.3f} A; output {args.state.upper()}."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except serial.SerialException as exc:
        print(f"Serial error: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except RuntimeError as exc:
        print(f"Instrument error: {exc}", file=sys.stderr)
        raise SystemExit(1)
