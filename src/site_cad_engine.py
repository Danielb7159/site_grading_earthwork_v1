import json
import math
from pathlib import Path
import ezdxf


def build_site_cad(
    out_dxf: str = "output/site_v1_layout.dxf",
    out_json: str = "output/site_v1_geometry.json",
) -> dict:
    site_w, site_d = 180.0, 120.0
    perimeter_setback_m = 6.0

    # Pads with footprint (w x d), existing mean ground elev (m), target finish grade (m), and required clearance (m)
    pad_specs = [
        {"pad_id": "PAD-CTRL", "name": "Control & Operations", "x0": 20.0, "y0": 22.0, "w": 28.0, "d": 18.0, "eg_m": 114.8, "fg_m": 114.0, "clr_m": 4.0},
        {"pad_id": "PAD-PROC", "name": "Process Bay A", "x0": 62.0, "y0": 22.0, "w": 34.0, "d": 22.0, "eg_m": 115.6, "fg_m": 114.0, "clr_m": 5.0},
        {"pad_id": "PAD-STOR", "name": "Material & Spare Yard", "x0": 112.0, "y0": 22.0, "w": 36.0, "d": 24.0, "eg_m": 112.9, "fg_m": 113.8, "clr_m": 4.0},
        {"pad_id": "PAD-SUB", "name": "Step-Down Substation Pad", "x0": 24.0, "y0": 68.0, "w": 30.0, "d": 22.0, "eg_m": 115.2, "fg_m": 114.2, "clr_m": 5.0},
        {"pad_id": "PAD-TANK", "name": "Retention & Service Pad", "x0": 74.0, "y0": 68.0, "w": 32.0, "d": 22.0, "eg_m": 113.4, "fg_m": 114.2, "clr_m": 4.5},
        {"pad_id": "PAD-WEIGH", "name": "Gate & Weighbridge Pad", "x0": 122.0, "y0": 72.0, "w": 24.0, "d": 16.0, "eg_m": 113.7, "fg_m": 113.5, "clr_m": 3.5},
    ]

    pads = []
    setback_violations = []
    for p in pad_specs:
        x1 = round(p["x0"] + p["w"], 2)
        y1 = round(p["y0"] + p["d"], 2)
        cx = round(p["x0"] + p["w"] * 0.5, 2)
        cy = round(p["y0"] + p["d"] * 0.5, 2)
        area_m2 = round(p["w"] * p["d"], 2)
        delta_grade_m = round(p["eg_m"] - p["fg_m"], 2)  # positive = net cut, negative = net fill

        # Perimeter setback check
        min_bdr_dist = min(p["x0"], site_w - x1, p["y0"], site_d - y1)
        if min_bdr_dist < perimeter_setback_m:
            setback_violations.append({
                "pad_id": p["pad_id"],
                "distance_m": round(min_bdr_dist, 2),
                "required_m": perimeter_setback_m,
            })

        clr = p["clr_m"]
        env = {
            "x0": round(p["x0"] - clr, 2),
            "y0": round(p["y0"] - clr, 2),
            "x1": round(x1 + clr, 2),
            "y1": round(y1 + clr, 2),
        }
        pads.append({
            **p,
            "x1": x1,
            "y1": y1,
            "cx": cx,
            "cy": cy,
            "area_m2": area_m2,
            "delta_grade_m": delta_grade_m,
            "min_boundary_dist_m": round(min_bdr_dist, 2),
            "envelope": env,
        })

    # Pairwise clearance envelope overlap check
    pad_overlaps = []
    min_pad_gap_m = None
    for i in range(len(pads)):
        for j in range(i + 1, len(pads)):
            a, b = pads[i], pads[j]
            ea, eb = a["envelope"], b["envelope"]
            dx = max(0.0, max(a["x0"] - b["x1"], b["x0"] - a["x1"]))
            dy = max(0.0, max(a["y0"] - b["y1"], b["y0"] - a["y1"]))
            gap = round(math.hypot(dx, dy) if (dx > 0 and dy > 0) else max(dx, dy), 2)
            if min_pad_gap_m is None or gap < min_pad_gap_m:
                min_pad_gap_m = gap
            if min(ea["x1"], eb["x1"]) > max(ea["x0"], eb["x0"]) and min(ea["y1"], eb["y1"]) > max(ea["y0"], eb["y0"]):
                pad_overlaps.append({"pair": f"{a['pad_id']}-{b['pad_id']}", "pad_gap_m": gap})

    # Haul road spine (y = 54.0), drainage channel along north/east edge, utility trench spine (y = 48.0)
    road_y = 54.0
    road_len = round(156.0 - 14.0, 2)
    drain_len = round((site_w - 16.0) + (site_d - 16.0), 2)
    trench_y = 48.0
    trench_main_len = round(152.0 - 16.0, 2)
    trench_spurs = [round(abs(p["cy"] - trench_y), 2) for p in pads]
    total_trench_m = round(trench_main_len + sum(trench_spurs), 2)

    doc = ezdxf.new("R2010")
    msp = doc.modelspace()

    layers = {
        "01_SITE_BOUNDARY": 7,
        "02_BUILDING_PADS": 3,
        "03_HAUL_ROAD": 8,
        "04_DRAINAGE_CHANNEL": 5,
        "05_UTILITY_TRENCH": 4,
        "06_CLEARANCE_ZONES": 2,
        "07_PAD_LABELS": 6,
    }
    for name, color in layers.items():
        lyr = doc.layers.add(name)
        lyr.color = color

    def add_rect(x0, y0, x1, y1, layer):
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": layer})

    add_rect(0.0, 0.0, site_w, site_d, "01_SITE_BOUNDARY")
    # Haul road corridor (width 8.0m centered at y=54.0)
    add_rect(14.0, road_y - 4.0, 156.0, road_y + 4.0, "03_HAUL_ROAD")
    # Drainage channel polyline along outer yard
    msp.add_lwpolyline(
        [(12.0, 12.0), (site_w - 12.0, 12.0), (site_w - 12.0, site_d - 12.0)],
        close=False,
        dxfattribs={"layer": "04_DRAINAGE_CHANNEL"},
    )
    # Main utility trench and spurs
    msp.add_line((16.0, trench_y), (152.0, trench_y), dxfattribs={"layer": "05_UTILITY_TRENCH"})
    for p in pads:
        msp.add_line((p["cx"], p["cy"]), (p["cx"], trench_y), dxfattribs={"layer": "05_UTILITY_TRENCH"})

    for p in pads:
        add_rect(p["x0"], p["y0"], p["x1"], p["y1"], "02_BUILDING_PADS")
        env = p["envelope"]
        add_rect(env["x0"], env["y0"], env["x1"], env["y1"], "06_CLEARANCE_ZONES")
        lbl = msp.add_text(
            f"{p['pad_id']} ({p['area_m2']:.0f}m2 | dH={p['delta_grade_m']:+.2f}m)",
            height=1.5,
            dxfattribs={"layer": "07_PAD_LABELS"},
        )
        lbl.set_placement((p["x0"], p["y1"] + 1.0))

    dxf_path = Path(out_dxf)
    dxf_path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(dxf_path)

    payload = {
        "project": "site_grading_earthwork_v1",
        "dxf_file": str(dxf_path).replace("\\", "/"),
        "site_dimensions_m": {"width": site_w, "depth": site_d},
        "perimeter_setback_m": perimeter_setback_m,
        "setback_violations": setback_violations,
        "pad_count": len(pads),
        "total_pad_area_m2": round(sum(p["area_m2"] for p in pads), 2),
        "min_pad_edge_gap_m": min_pad_gap_m,
        "clearance_overlap_count": len(pad_overlaps),
        "clearance_overlaps": pad_overlaps,
        "haul_road_length_m": road_len,
        "drainage_length_m": drain_len,
        "total_utility_trench_m": total_trench_m,
        "pads": pads,
    }

    json_path = Path(out_json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = build_site_cad()
    print(
        f"Site CAD v1 built | Pads: {res['pad_count']} | Pad Area: {res['total_pad_area_m2']}m2 | "
        f"Min Gap: {res['min_pad_edge_gap_m']}m | Overlaps: {res['clearance_overlap_count']} | "
        f"Setback Violations: {len(res['setback_violations'])} | Trench: {res['total_utility_trench_m']}m"
    )
