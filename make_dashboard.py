"""Create the 'CATS Smart-Campus Monitor' dashboard in the local InfluxDB UI.

Cells read the 1-minute rollup bucket (iot_1m_v2) and the raw bucket (iot) for
the simulated day 2026-01-01, so the dashboard shows data regardless of the
UI's time picker.
"""
import json

from common import _req, org_id

DAY = 'start: 2026-01-01T00:00:00Z, stop: 2026-01-02T00:00:00Z'
DAY_MS = ["1767225600000", "1767312000000"]   # the same day in epoch ms
AXIS = {"bounds": ["", ""], "label": "", "prefix": "", "suffix": "", "base": "10",
        "scale": "linear"}
COLORS = [{"id": "c1", "type": "scale", "hex": "#31C0F6", "name": "Nineteen Eighty Four", "value": 0},
          {"id": "c2", "type": "scale", "hex": "#A500A5", "name": "Nineteen Eighty Four", "value": 0},
          {"id": "c3", "type": "scale", "hex": "#FF7E27", "name": "Nineteen Eighty Four", "value": 0}]


def q(text):
    return {"text": text, "editMode": "advanced", "name": "",
            "builderConfig": {"buckets": [], "tags": [], "functions": [],
                              "aggregateWindow": {"period": "auto", "fillValues": False}}}


def xy(text, ylabel):
    ax = dict(AXIS, label=ylabel)
    x = dict(AXIS, bounds=DAY_MS)      # show the simulated day, not "until now"
    return {"type": "xy", "queries": [q(text)], "colors": COLORS, "shape": "chronograf-v2",
            "note": "", "showNoteWhenEmpty": False, "axes": {"x": x, "y": ax},
            "geom": "line", "position": "overlaid", "xColumn": "_time", "yColumn": "_value",
            "hoverDimension": "auto", "legendColorizeRows": True, "legendOpacity": 1,
            "legendOrientationThreshold": 100000000}


def stat(text, suffix, digits=0):
    return {"type": "single-stat", "queries": [q(text)],
            "colors": [{"id": "base", "type": "text", "hex": "#00C9FF", "name": "laser", "value": 0}],
            "prefix": "", "suffix": suffix, "tickPrefix": "", "tickSuffix": "",
            "shape": "chronograf-v2", "note": "", "showNoteWhenEmpty": False,
            "decimalPlaces": {"isEnforced": True, "digits": digits}}


CELLS = [
    ("Readings stored (raw)", 0, 0, 3, 2, stat(
        f'from(bucket:"iot") |> range({DAY}) |> filter(fn:(r)=> r._field=="temp") '
        '|> count() |> group() |> sum()', " pts")),
    ("Series cardinality", 3, 0, 3, 2, stat(
        'import "influxdata/influxdb"\ninfluxdb.cardinality(bucket: "iot", start: 2026-01-01T00:00:00Z)',
        " series")),
    ("Campus mean temperature", 6, 0, 3, 2, stat(
        f'from(bucket:"iot_1m_v2") |> range({DAY}) |> filter(fn:(r)=> r._field=="temp") '
        '|> group() |> mean()', " °C", 2)),
    ("Peak CO2 (1-min mean)", 9, 0, 3, 2, stat(
        f'from(bucket:"iot_1m_v2") |> range({DAY}) |> filter(fn:(r)=> r._field=="co2") '
        '|> group() |> max()', " ppm")),
    ("Mean temperature by building (rollup)", 0, 2, 6, 4, xy(
        f'from(bucket:"iot_1m_v2") |> range({DAY}) |> filter(fn:(r)=> r._field=="temp") '
        '|> group(columns:["building"]) |> aggregateWindow(every: 15m, fn: mean, createEmpty: false)',
        "°C")),
    ("CO2 by building (rollup)", 6, 2, 6, 4, xy(
        f'from(bucket:"iot_1m_v2") |> range({DAY}) |> filter(fn:(r)=> r._field=="co2") '
        '|> group(columns:["building"]) |> aggregateWindow(every: 15m, fn: mean, createEmpty: false)',
        "ppm")),
    ("Total power draw (rollup)", 0, 6, 6, 4, xy(
        f'from(bucket:"iot_1m_v2") |> range({DAY}) |> filter(fn:(r)=> r._field=="power") '
        '|> aggregateWindow(every: 15m, fn: mean, createEmpty: false) |> group(columns:["_time"]) '
        '|> sum() |> group()', "W")),
    ("Device dev0042 temperature (raw, 10 s)", 6, 6, 6, 4, xy(
        f'from(bucket:"iot") |> range({DAY}) '
        '|> filter(fn:(r)=> r.device=="dev0042" and r._field=="temp")', "°C")),
]

if __name__ == "__main__":
    c, b = _req("POST", "/api/v2/dashboards", json.dumps(
        {"orgID": org_id(), "name": "CATS Smart-Campus Monitor",
         "description": "SEG2102 CATS evaluation dashboard"}))
    assert c == 201, b
    did = json.loads(b)["id"]
    for name, x, y, w, h, props in CELLS:
        c, b = _req("POST", f"/api/v2/dashboards/{did}/cells",
                    json.dumps({"name": name, "x": x, "y": y, "w": w, "h": h}))
        assert c == 201, b
        cid = json.loads(b)["id"]
        c, b = _req("PATCH", f"/api/v2/dashboards/{did}/cells/{cid}/view",
                    json.dumps({"name": name, "properties": props}))
        assert c == 200, (c, b[:300])
    print("dashboard", did)
