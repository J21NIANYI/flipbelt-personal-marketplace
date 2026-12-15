"""Offline, research-only waist fit calculations. One branch per JSON request."""
import json
import sys
from collections import Counter
from decimal import Decimal as D, ROUND_HALF_UP


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, field):
    require(type(value) in (int, float, D), f"Expected number: {field}")
    result = D(str(value))
    require(result.is_finite() and result.copy_abs() <= 10000 and result.as_tuple().exponent >= -20, f"Out of range: {field}")
    return result


def positive(value, field):
    result = number(value, field)
    require(result > 0, f"Expected positive value: {field}")
    return result


def fields(row, required, optional=()):
    require(isinstance(row, dict) and set(required) <= set(row) <= set(required) | set(optional),
            "Check required and allowed fields: " + ", ".join(required))


def predict(row, branch, model):
    height = positive(row["height_cm"], "height_cm")
    weight = positive(row["weight_kg"], "weight_kg")
    require(height >= 1, "Height must be in cm")
    bmi = weight * 10000 / height ** 2
    if not (140 <= height <= 190 and 18 <= bmi < 30):
        return {"bmi": bmi, "status": "outside_model"}
    male = branch == "male"
    b, x = bmi - 22, height - (170 if male else 160)
    if male:
        slope = D("2.2995147")
        waist = D("79.4922176") + slope*b + D("0.2378441")*x
        hip = D("92.8773") + D("1.54409")*b + D("0.38504")*x
    else:
        slope = D("2.2797588")
        waist = D("75.9975402") + slope*b + D("0.2126142")*x
        hip = D("92.4340041") + D("1.60526535")*b + D("0.40334064")*x
        if model == "hip_ratio":
            waist = hip * (D("0.80323254") + D("0.01181589")*b - D("0.00056173")*x)
    require(hip > 0 and waist > 0, "Invalid estimated circumference")
    correction = D(0)
    if "hours_week" in row:
        hours = number(row["hours_week"], "hours_week")
        require(0 <= hours <= 168, "Invalid weekly hours")
        baseline = D("2.4") * (1576 + 1478) / (2 * 33731)
        correction = (D("-0.398") + D("0.093")*slope) * (hours - baseline)
    return dict(bmi=bmi, base_cm=waist, correction_cm=correction,
                waist_cm=waist + correction, hip_cm=hip)


def bands(sizes):
    require(isinstance(sizes, list) and sizes, "Supply sizes in increasing order")
    result = {}
    previous = D(0)
    for size in sizes:
        fields(size, ["size", "relaxed_cm", "limit_cm", "low", "high", "source"])
        label = size["size"]
        require(isinstance(label, str) and label.strip() == label and label and label not in result,
                "Expected unique size labels")
        g = positive(size["relaxed_cm"], "relaxed_cm")
        e = positive(size["limit_cm"], "limit_cm")
        low = number(size["low"], "low")
        high = number(size["high"], "high")
        require(previous < g < e and 0 <= low < high <= 1, "Check size order, limit and fractions")
        require(size["source"] in ("measured", "assumed"), "Specify measured or assumed")
        result[label] = dict(g=g, e=e, stretch=(e-g)/g, source=size["source"],
                             lower=g + low*(e-g), upper=g + high*(e-g))
        previous = g
    return result


def compare(old, labels, candidates):
    if old not in labels:
        return "not_comparable"
    if not candidates:
        return "no_candidate"
    if old in candidates:
        return "only_old" if len(candidates) == 1 else "includes_old"
    if labels.index(old) < labels.index(candidates[0]):
        return "all_larger"
    if labels.index(old) > labels.index(candidates[-1]):
        return "all_smaller"
    return "straddles_old"


def assess(t, hip, chart, margin, old, rank):
    labels = list(chart)
    candidates = [k for k, v in chart.items() if v["lower"] <= t <= v["upper"]]
    usage = {k: (t-v["g"])/(v["e"]-v["g"]) for k, v in chart.items()}
    result = dict(candidates=candidates, usage=usage, target_cm=t,
                  old_relation=compare(old, labels, candidates),
                  hip_checks={k: None if hip is None else hip >= chart[k]["e"] for k in candidates},
                  strain={k: (t-chart[k]["g"])/chart[k]["g"] for k in candidates})
    if not candidates:
        result["status"] = "measure"
        return result
    first = candidates[0]
    if len(candidates) > 1:
        last = candidates[-1]
        a, b = chart[first], chart[last]
        if (len(candidates) != 2 or labels.index(last) != labels.index(first) + 1
                or a["lower"] >= b["lower"] or a["upper"] >= b["upper"]):
            result["status"] = "ambiguous"
            return result
        boundary = (b["lower"] + a["upper"]) / 2
        result["near_boundary"] = abs(t-boundary) <= margin
        # A one-decimal display cut can reverse an unrounded trial order.
        display_cut = boundary.quantize(D("0.1"), rounding=ROUND_HALF_UP)
        if (t >= boundary) != (t >= display_cut):
            result["status"] = "precision_review"
            return result
        if t >= boundary:
            first = last
    result["status"] = "candidates_only"
    if rank:
        result.update(status="trial_only", first=first)
        if len(candidates) == 2:
            result["boundary_cm"] = boundary
    return result


def calculate(data):
    fields(data, ["branch", "model", "sizes", "rows"], ["margin_cm", "sensitivity_cm", "mode"])
    mode = data.get("mode", "screen")
    require(mode in ("screen", "trial_order"), "Only internal screening or trial ordering supported")
    rank = mode == "trial_order"
    branch, model = data["branch"], data["model"]
    require(branch in ("male", "female"), "Separate branches")
    require(model in ("direct", "measured") or (model == "hip_ratio" and branch == "female"),
            "Model unavailable for this branch")
    margin = number(data.get("margin_cm", 0), "margin_cm")
    sensitivity = number(data.get("sensitivity_cm", 0), "sensitivity_cm")
    require(min(margin, sensitivity) >= 0, "Negative margin or sensitivity")
    chart = bands(data["sizes"])
    require(isinstance(data["rows"], list) and data["rows"], "Supply at least one row")
    results = []
    for n, row in enumerate(data["rows"], 1):
        optional = ["old", "hip_cm"]
        require(isinstance(row, dict), "Expected a measurement row")
        if "old" in row:
            require(isinstance(row["old"], str), "Use one comparable old size label")
        item = {"row": n}
        if model == "measured":
            fields(row, ["target_cm"], optional)
            target = positive(row["target_cm"], "target_cm")
        else:
            fields(row, ["height_cm", "weight_kg", "delta_cm"], optional + ["hours_week", "neighbors"])
            item.update(predict(row, branch, model))
            if item.get("status") == "outside_model":
                results.append(item)
                continue
            target = item["waist_cm"] + number(row["delta_cm"], "delta_cm")
            require(target > 0, "Invalid projected waistband circumference")
            count = row.get("neighbors")
            require(count is None or (type(count) is int and count >= 0), "Invalid neighbor count")
            item["support"] = ("unknown" if count is None else "none" if count == 0
                               else "sparse" if count < 10 else "at_least_ten")
        item["hip_source"] = "estimated" if model != "measured" else "unknown"
        if "hip_cm" in row:
            item["hip_cm"] = positive(row["hip_cm"], "hip_cm")
            item["hip_source"] = "measured"
        item.update(assess(target, item.get("hip_cm"), chart, margin, row.get("old"), rank))
        if sensitivity:
            require(target > sensitivity, "Sensitivity exceeds measurement")
            item["sensitivity"] = []
            for delta in (-sensitivity, sensitivity):
                alt = assess(target + delta, item.get("hip_cm"), chart, margin, row.get("old"), False)
                item["sensitivity"].append({k: alt[k] for k in ("target_cm", "status", "candidates")})
        results.append(item)
    return dict(scope="internal_trial_only", mode=mode, branch=branch, model=model, bands=chart,
                rows=results, counts=dict(Counter(r["status"] for r in results)))


if __name__ == "__main__":
    try:
        request = json.load(sys.stdin, parse_float=D)
        print(json.dumps(calculate(request), default=float, allow_nan=False))
    except (ValueError, ArithmeticError) as exc:
        print("Invalid input: " + str(exc), file=sys.stderr)
        sys.exit(2)
