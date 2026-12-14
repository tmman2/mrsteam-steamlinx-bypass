#!/usr/bin/env python3
"""Decode I2C transactions from a Saleae Logic 2 raw digital CSV export.

Expected columns: Time [s], Channel 0, Channel 1 (SCL), Channel 2 (SDA).
Usage: python3 decode_i2c.py capture.csv [more.csv ...]
Prints one line per transaction: time, R/W, 7-bit address, then data bytes.
A trailing "!" on a byte means NAK.
"""
import csv
import sys


def decode(path, scl_col=2, sda_col=3):
    rows = list(csv.reader(open(path)))[1:]
    scl, sda = int(rows[0][scl_col]), int(rows[0][sda_col])
    txs, cur, bits = [], None, []
    for r in rows[1:]:
        t, nscl, nsda = float(r[0]), int(r[scl_col]), int(r[sda_col])
        if nscl == scl and nsda != sda and scl == 1:
            if nsda == 0:                      # START (SDA falls while SCL high)
                cur = {"t": t, "bytes": []}
                bits = []
                txs.append(cur)
            else:                              # STOP (SDA rises while SCL high)
                cur, bits = None, []
        elif nscl == 1 and scl == 0 and cur is not None:   # SCL rising: sample SDA
            bits.append(nsda)
            if len(bits) == 9:
                val = 0
                for b in bits[:8]:
                    val = (val << 1) | b
                cur["bytes"].append((val, bits[8]))        # (byte, 1 = NAK)
                bits = []
        scl, sda = nscl, nsda
    return txs


def fmt(tx):
    b = tx["bytes"]
    if not b:
        return ""
    a = b[0][0]
    s = "%s 0x%02X%s " % ("R" if a & 1 else "W", a >> 1, "!" if b[0][1] else "")
    return s + " ".join("%02X%s" % (v, "!" if n else "") for v, n in b[1:])


if __name__ == "__main__":
    for p in sys.argv[1:]:
        txs = decode(p)
        print("==", p, len(txs), "transactions")
        for tx in txs:
            print("%.4f" % tx["t"], fmt(tx))
