#!/usr/bin/env python3
"""Small deterministic verification subject for the supplementary E5f fixture."""
import sys


def main():
    print("verification-begin", flush=True)
    for number in range(1, 258):
        stream = "stderr" if number % 4 == 0 else "stdout"
        destination = sys.stderr if stream == "stderr" else sys.stdout
        print(f"FAIL case-{number:04d} stream={stream}", file=destination,
              flush=True)
    print("verification-end", flush=True)
    return 23


if __name__ == "__main__":
    raise SystemExit(main())
