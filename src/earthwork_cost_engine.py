import json
import math
from pathlib import Path
import ezdxf


def run_earthwork_cost(
    cad_json_path: str = "output/site_v1_geometry.json",
    in_dxf_path: str = "output/site_v1_layout.dxf",
    out_dxf_path: str = "output/site_v1_graded.dxf",
    out_json_path: str = "output/earthwork_v1_summary.json",
) -> dict:
    cad = json.loads(Path(cad_json_path).read_text(encoding="utf-8"))
    pads = cad["pads"]

    swell_factor = 1.25
    shrink_factor = 1.15
    truck_payload_m3 = 16.0
    haul_speed_kmh = 22.0

    # Unit costs in KES
    cut_rate_kes_m3 = 650.0
    fill_rate_kes_m3 = 820.0
    haul_rate_kes_m3_km = 95.0
    trench_rate_kes_m = 2400.0
    road_rate_kes_m = 4500.0
    drain_rate_kes_m = 3200.0

    haul_anchor_x, haul_anchor_y = 14.0, 54.0
    pad_rows = []
    total_cut_bank_m3 = 0.0
    total_fill_comp_m3 = 0.0
    total_haul_m3_km = 0.0

    for p in pads:
        dh = float(p["delta_grade_m"])
        area = float(p["area_m2"])
        cut_m3 = round(max(0.0, dh) * area, 2)
        fill_m3 = round(max(0.0, -dh) * area, 2)
        moved_vol = cut_m3 + fill_m3

        dist_km = math.hypot(float(p["cx"]) - haul_anchor_x, float(p["cy"]) - haul_anchor_y) / 1000.0
        haul_m3_km = round(moved_vol * max(dist_km, 0.25), 4)

        total_cut_bank_m3 += cut_m3
        total_fill_comp_m3 += fill_m3
        total_haul_m3_km += haul_m3_km

        pad_rows.append({
            "pad_id": p["pad_id"],
            "name": p["name"],
            "area_m2": area,
            "delta_grade_m": dh,
            "cut_bank_m3": cut_m3,
            "fill_comp_m3": fill_m3,
            "haul_km": round(max(dist_km, 0.25), 4),
            "haul_m3_km": haul_m3_km,
        })

    total_cut_bank_m3 = round(total_cut_bank_m3, 2)
    total_fill_comp_m3 = round(total_fill_comp_m3, 2)
    cut_loose_m3 = round(total_cut_bank_m3 * swell_factor, 2)
    fill_bank_needed_m3 = round(total_fill_comp_m3 * shrink_factor, 2)
    net_balance_m3 = round(total_cut_bank_m3 - fill_bank_needed_m3, 2)

    total_moved_m3 = round(total_cut_bank_m3 + total_fill_comp_m3, 2)
    estimated_truck_trips = math.ceil(total_moved_m3 / truck_payload_m3) if total_moved_m3 > 0 else 0
    avg_haul_km = round(total_haul_m3_km / total_moved_m3, 4) if total_moved_m3 > 0 else 0.0
    haul_hours = round((estimated_truck_trips * (avg_haul_km * 2.0)) / haul_speed_kmh, 2)

    cut_cost_kes = round(total_cut_bank_m3 * cut_rate_kes_m3, 2)
    fill_cost_kes = round(total_fill_comp_m3 * fill_rate_kes_m3, 2)
    haul_cost_kes = round(total_haul_m3_km * haul_rate_kes_m3_km, 2)
    trench_cost_kes = round(float(cad["total_utility_trench_m"]) * trench_rate_kes_m, 2)
    road_cost_kes = round(float(cad["haul_road_length_m"]) * road_rate_kes_m, 2)
    drain_cost_kes = round(float(cad["drainage_length_m"]) * drain_rate_kes_m, 2)

    total_civil_cost_kes = round(
        cut_cost_kes + fill_cost_kes + haul_cost_kes + trench_cost_kes + road_cost_kes + drain_cost_kes,
        2,
    )

    # Annotate DXF with cut/fill elevation tags on 08_GRADE_TAGS
    doc = ezdxf.readfile(in_dxf_path)
    msp = doc.modelspace()
    if "08_GRADE_TAGS" not in doc.layers:
        lyr = doc.layers.add("08_GRADE_TAGS")
        lyr.color = 1

    for p in pads:
        tag = msp.add_text(
            f"EG:{p['eg_m']:.1f}m FG:{p['fg_m']:.1f}m",
            height=1.2,
            dxfattribs={"layer": "08_GRADE_TAGS"},
        )
        tag.set_placement((p["x0"], p["y0"] - 1.8))

    out_dxf = Path(out_dxf_path)
    out_dxf.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(out_dxf)

    summary = {
        "project": cad["project"],
        "graded_dxf": str(out_dxf).replace("\\", "/"),
        "total_cut_bank_m3": total_cut_bank_m3,
        "cut_loose_m3": cut_loose_m3,
        "total_fill_comp_m3": total_fill_comp_m3,
        "fill_bank_needed_m3": fill_bank_needed_m3,
        "net_cut_fill_balance_m3": net_balance_m3,
        "estimated_truck_trips": estimated_truck_trips,
        "avg_haul_km": avg_haul_km,
        "estimated_haul_hours": haul_hours,
        "cost_breakdown_kes": {
            "cut_cost_kes": cut_cost_kes,
            "fill_cost_kes": fill_cost_kes,
            "haul_cost_kes": haul_cost_kes,
            "trench_cost_kes": trench_cost_kes,
            "road_cost_kes": road_cost_kes,
            "drain_cost_kes": drain_cost_kes,
            "total_civil_cost_kes": total_civil_cost_kes,
        },
        "pads": pad_rows,
    }

    out_json = Path(out_json_path)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_earthwork_cost()
    c = res["cost_breakdown_kes"]
    print(
        f"Earthwork v1 complete | Cut: {res['total_cut_bank_m3']}m3 | Fill: {res['total_fill_comp_m3']}m3 | "
        f"Net Balance: {res['net_cut_fill_balance_m3']}m3 | Trips: {res['estimated_truck_trips']} | "
        f"Total Civil Cost: {c['total_civil_cost_kes']:,.2f} KES"
    )
