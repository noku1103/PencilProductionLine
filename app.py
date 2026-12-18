"""app.py - the HMI web server (Flask).

Run:   python app.py
Open:  http://localhost:5000

The browser page (templates/index.html) sends commands to the /api/... URLs
below and polls /api/status to show the live state of the ProductionLine.
"""
import logging
import os

from flask import Flask, jsonify, render_template

from influx_writer import InfluxWriter
from production_line import ProductionLine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s",
                    datefmt="%H:%M:%S")

app = Flask(__name__)

# One production line shared by all browser clients.
# SPEED: 1.0 = real time, 5.0 = five times faster (handy for demos).
line = ProductionLine(writer=InfluxWriter(), speed=float(os.getenv("LINE_SPEED", "1.0")))


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    return jsonify(line.snapshot())


@app.post("/api/start")
def start():
    return jsonify(ok=line.start(), **line.snapshot())


@app.post("/api/stop")
def stop():
    return jsonify(ok=line.stop(), **line.snapshot())


@app.post("/api/reset")
def reset():
    return jsonify(ok=line.reset(), **line.snapshot())


@app.post("/api/fault/<kind>")
def fault(kind):
    """Demo helper: kind = 'jam' or 'overtemp'."""
    line.inject_fault(kind)
    return jsonify(ok=True)


if __name__ == "__main__":
    # threaded=True lets the page poll while a command is processed
    app.run(host="0.0.0.0", port=5000, threaded=True)
