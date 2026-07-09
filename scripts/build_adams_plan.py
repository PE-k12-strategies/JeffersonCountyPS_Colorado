#!/usr/bin/env python3
"""Build Adams ES (Facility 101) SVG + dashboard data for GitHub Pages."""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
JEFFCO = REPO.parent / "JeffCo Room Standards"
SUPPORT = JEFFCO / "JeffCo supporting documents"
OUT = REPO / "dashboards" / "facility-plan-viewer"
FACILITY_ID = "101"
FACILITY_NAME = "Adams ES"
SVG_NAME = "101_AdamsES.svg"


def esc(s: str) -> str:
    return (
        str(s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def norm_room(r: str) -> str:
    s = str(r or "").upper().replace(" ", "")
    return re.sub(r"^0+(\d)", r"\1", s)


def load_cad() -> dict:
    path = SUPPORT / "cad_data" / f"{FACILITY_ID}.js"
    text = path.read_text(encoding="utf-8")
    m = re.search(r'=\s*(\{.*\})\s*;?\s*$', text, re.S)
    if not m:
        raise SystemExit(f"Could not parse CAD JSON from {path}")
    return json.loads(m.group(1))


def load_schedule_rows() -> list[dict]:
    csv_path = JEFFCO / "Jeffco Room Schedule - QAQC - supabase.csv"
    rows: list[dict] = []
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if str(row.get("Facility_ID", "")).strip() != FACILITY_ID:
                continue
            rows.append(row)
    return rows


def schedule_by_room(rows: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for row in rows:
        for col in ("Designed_Room_Number", "Field_Room_Number"):
            key = norm_room(row.get(col, ""))
            if key and key not in out:
                out[key] = row
    return out


def build_svg_inner(plan: dict, rooms: list[dict]) -> str:
    lines = ['<g id="detail">']
    for w in plan.get("detail") or []:
        lines.append(f'<line x1="{w[0]}" y1="{w[1]}" x2="{w[2]}" y2="{w[3]}"/>')
    lines.append("</g>")
    lines.append('<g id="walls">')
    for w in plan["walls"]:
        lines.append(f'<line x1="{w[0]}" y1="{w[1]}" x2="{w[2]}" y2="{w[3]}"/>')
    lines.append("</g>")
    lines.append('<g id="rooms">')
    for r in rooms:
        pts = " ".join(f"{p[0]},{p[1]}" for p in r["pts"])
        lines.append(
            f'<polygon class="room" id="rm{r["i"]}" data-i="{r["i"]}" '
            f'data-num="{esc(r["num"])}" '
            f'data-room-design="{esc(r.get("roomDesign") or "")}" '
            f'data-room-type="{esc(r.get("roomType") or "")}" '
            f'data-room-use="{esc(r.get("roomUse") or "")}" '
            f'points="{pts}" fill="{r["color"]}"/>'
        )
    lines.append("</g>")
    lines.append('<g id="labels">')
    for r in rooms:
        if r["num"]:
            lines.append(f'<text data-i="{r["i"]}" x="{r["cx"]}" y="{r["cy"]}">{esc(r["num"])}</text>')
    lines.append("</g>")
    return "\n".join(lines)


def build_svg_file(name: str, plan: dict, rooms: list[dict]) -> str:
    v = plan["view"]
    vb = f'{v["x"]} {v["y"]} {v["w"]} {v["h"]}'
    inner = build_svg_inner(plan, rooms)
    styles = """
<style>
  #detail line { stroke:#b9c0c9; stroke-width:.6; vector-effect:non-scaling-stroke; }
  #walls line { stroke:#5b636e; stroke-width:1.1; vector-effect:non-scaling-stroke; }
  .room { stroke:#3a3f46; stroke-width:1; vector-effect:non-scaling-stroke; fill-opacity:.55; }
  #labels text { text-anchor:middle; fill:#111; paint-order:stroke; stroke:#fff; stroke-width:.6px;
                  font-weight:600; font-family:Segoe UI,Arial,sans-serif; }
</style>"""
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" '
        f'width="{v["w"]}" height="{v["h"]}">\n'
        f"<title>{esc(name)}</title>\n{styles}\n{inner}\n</svg>"
    )


def js_string(s) -> str:
    return json.dumps("" if s is None else str(s), ensure_ascii=False)


def write_plan_index(plan: dict, rooms: list[dict]) -> None:
    payload = {
        "facilities": [
            {
                "id": FACILITY_ID,
                "name": FACILITY_NAME,
                "floors": [{"planKey": FACILITY_ID, "svgFile": f"svg/{SVG_NAME}", "roomCount": len(rooms)}],
            }
        ],
        "plans": {
            FACILITY_ID: {
                "facilityId": FACILITY_ID,
                "name": FACILITY_NAME,
                "view": plan["view"],
                "svgFile": f"svg/{SVG_NAME}",
                "rooms": [
                    {
                        "i": r["i"],
                        "num": r["num"],
                        "cx": r["cx"],
                        "cy": r["cy"],
                        "sf": r.get("sf", 0),
                        "cat": r.get("cat", ""),
                        "color": r.get("color", "#808080"),
                        "roomDesign": r.get("roomDesign", ""),
                        "roomCategory": r.get("roomCategory", ""),
                        "roomType": r.get("roomType", ""),
                        "roomUse": r.get("roomUse", ""),
                        "catDesign": r.get("catDesign", ""),
                        "catUse": r.get("catUse", ""),
                        "colorDesign": r.get("colorDesign", "#808080"),
                        "colorUse": r.get("colorUse", "#808080"),
                    }
                    for r in rooms
                ],
            }
        },
    }
    out = OUT / "data" / "plan_index.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "window.JEFFCO_PLAN_INDEX = " + json.dumps(payload, indent=2, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )


def write_room_schedule(by_room: dict[str, dict]) -> None:
    schedule = {
        FACILITY_ID: {
            "name": FACILITY_NAME,
            "byRoom": {
                k: {
                    "designedRoom": v.get("Designed_Room_Number", ""),
                    "fieldRoom": v.get("Field_Room_Number", ""),
                    "roomDesign": v.get("Room_As_Designed", ""),
                    "roomCategory": v.get("Room_Category", ""),
                    "roomType": v.get("Room_Type", ""),
                    "roomUse": v.get("Room_As_Used", ""),
                    "area": v.get("Area", ""),
                }
                for k, v in sorted(by_room.items())
            },
        }
    }
    out = OUT / "data" / "room_schedule.js"
    out.write_text(
        "window.JEFFCO_ROOM_SCHEDULE = " + json.dumps(schedule, indent=2, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )


def enrich_rooms(cad: dict, by_room: dict[str, dict]) -> list[dict]:
    rooms = []
    for i, r in enumerate(cad.get("rooms") or []):
        key = norm_room(r.get("num", ""))
        sched = by_room.get(key, {})
        room_type = sched.get("Room_Type") or r.get("cat") or ""
        room_design = sched.get("Room_As_Designed") or r.get("space") or ""
        room_use = sched.get("Room_As_Used") or ""
        area = sched.get("Area") or r.get("sf") or 0
        try:
            sf = float(area) if area not in ("", None) else float(r.get("sf") or 0)
        except ValueError:
            sf = float(r.get("sf") or 0)
        rooms.append(
            {
                "i": i,
                "num": r.get("num") or "",
                "cx": r["cx"],
                "cy": r["cy"],
                "pts": r["pts"],
                "sf": round(sf, 2),
                "cat": room_type or r.get("cat") or "",
                "color": r.get("color") or "#808080",
                "roomDesign": room_design,
                "roomCategory": sched.get("Room_Category") or "",
                "roomType": room_type,
                "roomUse": room_use,
                "catDesign": room_design,
                "catUse": room_use or room_type,
                "colorDesign": r.get("color") or "#808080",
                "colorUse": r.get("color") or "#808080",
            }
        )
    return rooms


def main() -> int:
    if not SUPPORT.exists():
        print(f"JeffCo supporting documents not found: {SUPPORT}", file=sys.stderr)
        return 1

    cad = load_cad()
    schedule_rows = load_schedule_rows()
    by_room = schedule_by_room(schedule_rows)
    rooms = enrich_rooms(cad, by_room)

    svg_dir = OUT / "svg"
    svg_dir.mkdir(parents=True, exist_ok=True)
    svg_path = svg_dir / SVG_NAME
    svg_path.write_text(build_svg_file(FACILITY_NAME, cad, rooms), encoding="utf-8")

    write_plan_index(cad, rooms)
    write_room_schedule(by_room)

    tagged = sum(1 for r in rooms if r["num"])
    matched = sum(1 for r in rooms if r["num"] and norm_room(r["num"]) in by_room)
    print(f"Wrote {svg_path}")
    print(f"  rooms={len(rooms)} tagged={tagged} schedule-matched={matched} csv-rows={len(schedule_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
