"""main.py - run the production line in the console (no HMI needed).

Examples:
    python main.py                       # 20 pencils at real speed
    python main.py --count 100 --speed 10
    python main.py --no-influx           # run without InfluxDB
    python main.py --fault-after 5       # demo: inject a jam after 5 pencils
"""
import argparse
import logging
import time

from influx_writer import InfluxWriter
from production_line import ProductionLine


def main():
    parser = argparse.ArgumentParser(description="Pencil production line simulation")
    parser.add_argument("--count", type=int, default=20, help="stop after N pencils")
    parser.add_argument("--speed", type=float, default=1.0, help="speed factor (10 = 10x faster)")
    parser.add_argument("--no-influx", action="store_true", help="do not write to InfluxDB")
    parser.add_argument("--fault-after", type=int, default=0, help="inject a jam after N pencils")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s",
                        datefmt="%H:%M:%S")
    line = ProductionLine(writer=InfluxWriter(enabled=False if args.no_influx else None),
                          speed=args.speed)
    line.start()
    injected = False
    try:
        while True:
            time.sleep(0.2)
            snap = line.snapshot()
            if args.fault_after and not injected and snap["produced"] >= args.fault_after:
                line.inject_fault("jam")
                injected = True
            if snap["state"] == "FAULTED":
                print(f"\n*** MACHINE FAULTED: {snap['fault_message']} ***")
                break
            if snap["produced"] >= args.count:
                line.stop()
                break
    except KeyboardInterrupt:
        line.stop()
    time.sleep(0.5)

    snap = line.snapshot()
    print("\n===== SUMMARY =====")
    print(f"State: {snap['state']}  Temperature: {snap['temperature']} C")
    print(f"Produced: {snap['produced']}  Good: {snap['good']}  "
          f"Defective: {snap['defective']} ({snap['defect_rate_pct']} %)")
    for code, n in snap["defect_breakdown"].items():
        print(f"  {code}: {n}")


if __name__ == "__main__":
    main()
