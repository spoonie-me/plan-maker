#!/usr/bin/env python3
"""Plan Maker MCP server.

Rehab: the model picks exercise ids and phase lengths. Code checks them against fixed rules for the diagnosis
codes and writes both pages. No model-written text reaches a rehab page.
Lesson: the model drafts the lesson text. Code checks time, structure and safety of the text, and labels the page.
"""
import os
import re
import unicodedata
from pathlib import Path

import library
import safe_files
from mcp_stdio import serve

ROOT = Path(os.environ.get("PLAN_MAKER_DIR") or Path(__file__).parent / "demo").expanduser()
CASES = ROOT / "cases"
ALLOW_REAL = os.environ.get("PLAN_MAKER_ALLOW_REAL") == "1"
BANNER = "DRAFT. Not advice. A qualified person must review and change it before use."
POSITION_ORDER = {"recumbent": 0, "seated": 1, "upright": 2}


def clean(text, limit=600):
    """One line, no invisible characters, nothing that renders as a link, image or HTML."""
    text = "".join(c for c in str(text) if unicodedata.category(c) != "Cf")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        raise ValueError(f"text longer than {limit} characters")
    return text.replace("<", "&lt;").replace(">", "&gt;").replace("[", "\\[").replace("]", "\\]").replace("`", "'")


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "plan"


# ---------------- rehab ----------------

def split_codes(text):
    return [c for c in re.split(r"[,\s;]+", text) if c]


def load_case(name):
    raw = safe_files.read(CASES, name).splitlines()
    head, function, goals = {}, [], []
    for number, line in enumerate(raw, 1):
        line = "".join(c for c in line if unicodedata.category(c) != "Cf").strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        key = key.strip().lower()
        if not sep or key not in {"synthetic", "case", "codes", "age", "weeks", "function", "goal"}:
            raise ValueError(f"{name} line {number}: lines must start with Synthetic:, Case:, Codes:, Age:, Weeks:, Function: or Goal:")
        value = value.strip()
        if key == "function":
            function.append(value)
        elif key == "goal":
            goals.append(value)
        else:
            head[key] = value
    if head.get("synthetic", "").lower() != "yes" and not ALLOW_REAL:
        raise ValueError(f"{name}: refused. The case needs a line 'Synthetic: yes'. This tool only handles made-up cases "
                         "unless the person running it sets PLAN_MAKER_ALLOW_REAL=1")
    for need in ("case", "codes", "weeks"):
        if need not in head:
            raise ValueError(f"{name}: missing '{need.capitalize()}:' line")
    if not head["weeks"].isdigit() or not 1 <= int(head["weeks"]) <= 52:
        raise ValueError(f"{name}: Weeks must be a whole number from 1 to 52")
    return head, function, goals


def resolve(codes):
    matched, unmatched, rules, regions = {}, [], set(), set()
    for code in codes:
        key, cond = library.lookup(code)
        if cond:
            matched[code.upper()] = cond
            rules.update(cond["rules"])
            regions.update(cond["regions"])
        else:
            unmatched.append(code)
    return matched, unmatched, rules, regions


def allowed_exercises(rules, regions):
    allowed, blocked = {}, {}
    for eid, (name, position, kind, ex_regions, dose) in library.EXERCISES.items():
        if "no_graded_exercise" in rules and kind not in ("breathing", "relax"):
            blocked[eid] = "graded exercise is not used for these codes"
        elif not set(ex_regions) & regions:
            blocked[eid] = "not for this body area"
        else:
            allowed[eid] = {"name": name, "position": position, "kind": kind, "dose": dose}
    return allowed, blocked


def list_cases():
    return {"cases": safe_files.listing(CASES), "folder": str(CASES)}


def read_case(name):
    head, function, goals = load_case(name)
    matched, unmatched, rules, regions = resolve(split_codes(head["codes"]))
    allowed, _ = allowed_exercises(rules, regions)
    return {"case": head["case"], "weeks_available": int(head["weeks"]), "codes_matched": {c: v["name"] for c, v in matched.items()},
            "codes_not_in_table": unmatched, "rules_in_force": sorted(rules),
            "allowed_exercises": [{"id": k, **v} for k, v in allowed.items()],
            "how_to_plan": "1 to 4 phases, 2 to 6 exercises each. Start with the lowest position the rules require. "
                           "Total weeks must not exceed weeks_available." if matched else
                           "No code matched the verified table. Do not submit a plan."}


def render_rehab(head, function, goals, matched, unmatched, rules, phases, allowed):
    cl = [f"# Rehabilitation plan draft: {clean(head['case'], 80)}", "", f"**{BANNER}**", "",
          "Made-up case. Exercises and doses come from a fixed library. The model only chose which ones, and when.", "",
          f"Codes: {', '.join(clean(c, 20) for c in split_codes(head['codes']))}", f"Weeks available: {head['weeks']}", ""]
    if unmatched:
        cl += ["## Not covered", "", "These codes are not in the verified table. Nothing was planned for them: "
               + ", ".join(clean(c, 20) for c in unmatched), ""]
    if "limits_needed" in rules:
        cl += ["## Before starting", "", "A clinician must set limits first (weight-bearing, heart rate, oxygen or range), "
               "and this plan must stay inside them.", ""]
    cl += ["## Checked facts for these codes", ""]
    for code, cond in matched.items():
        cl += [f"### {clean(code, 20)}: {cond['name']}", "", cond["note"], "", "Stop and call the clinician if:"]
        cl += [f"- {x}" for x in cond["red"]] + ["", "Measure progress with: " + "; ".join(cond["measures"]), ""]
    if "no_graded_exercise" in rules:
        cl += ["## Rule in force", "", "Graded exercise is not used. One phase of breathing and relaxation. No scheduled increase.", ""]
    if "start_recumbent" in rules:
        cl += ["## Rule in force", "", "First phase is lying or seated only. Upright work only in a later phase.", ""]
    if function or goals:
        cl += ["## As written in the case file", ""] + [f"- Function: {clean(x)}" for x in function] + [f"- Goal: {clean(x)}" for x in goals] + [""]
    cl += ["## Plan", ""]
    pt = ["# Your exercise plan", "", f"**{BANNER}**", "", "Do not start until your clinician has looked at this.", "",
          "## Stop and call your clinician if", ""]
    seen = []
    for cond in matched.values():
        for x in cond["red"]:
            if x not in seen:
                seen.append(x)
    pt += [f"- {x}" for x in seen] + [""]
    if goals:
        pt += ["## Your goals", ""] + [f"- {clean(x)}" for x in goals] + [""]
    for number, ph in enumerate(phases):
        name = library.PHASE_NAMES[number]
        cl += [f"### {name} ({ph['weeks']} weeks)", "", "| Exercise | Position | Dose | Move on when |", "|---|---|---|---|"]
        pt += [f"## {name} ({ph['weeks']} weeks)", ""]
        for eid in ph["exercise_ids"]:
            ex = allowed[eid]
            cl.append(f"| {ex['name']} | {ex['position']} | {ex['dose']} | {library.PROGRESS[ex['kind']]} |")
            pt += [f"- **{ex['name']}** ({ex['position']}): {ex['dose']}. Move on when: {library.PROGRESS[ex['kind']]}"]
        cl.append("")
        pt.append("")
    return "\n".join(cl) + "\n", "\n".join(pt) + "\n"


def submit_rehab(name, phases):
    head, function, goals = load_case(name)
    matched, unmatched, rules, regions = resolve(split_codes(head["codes"]))
    if not matched:
        raise ValueError("No code matched the verified table. No plan was written")
    allowed, blocked = allowed_exercises(rules, regions)
    if not isinstance(phases, list) or not 1 <= len(phases) <= 4:
        raise ValueError("phases must be a list of 1 to 4 phases")
    if "no_graded_exercise" in rules and len(phases) != 1:
        raise ValueError("these codes allow one phase only (no scheduled increase)")
    rejected, clean_phases, total = [], [], 0
    for number, ph in enumerate(phases, 1):
        weeks, ids = ph.get("weeks"), ph.get("exercise_ids")
        if not isinstance(weeks, str) or not weeks.isdigit() or int(weeks) < 1:
            raise ValueError(f"phase {number}: weeks must be a whole number as text, for example \"4\"")
        if not isinstance(ids, list) or not 2 <= len(ids) <= 6:
            raise ValueError(f"phase {number}: send 2 to 6 exercise ids")
        total += int(weeks)
        keep = []
        for eid in ids:
            if eid in blocked:
                rejected.append({"phase": number, "exercise": str(eid), "why": blocked[eid]})
            elif eid not in allowed:
                rejected.append({"phase": number, "exercise": str(eid), "why": "not an id from read_case"})
            elif "start_recumbent" in rules and number == 1 and allowed[eid]["position"] == "upright":
                rejected.append({"phase": number, "exercise": eid, "why": "first phase must be lying or seated for these codes"})
            elif eid not in keep:
                keep.append(eid)
        clean_phases.append({"weeks": weeks, "exercise_ids": keep})
    if total > int(head["weeks"]):
        raise ValueError(f"phases total {total} weeks but only {head['weeks']} are available. Nothing was written")
    if rejected:
        return {"saved": False, "rejected": rejected,
                "next": "Fix these and send the COMPLETE phases list again. Nothing was written."}
    clinician, patient = render_rehab(head, function, goals, matched, unmatched, rules, clean_phases, allowed)
    stem = slug(head["case"])
    path = safe_files.write_output(ROOT, f"{stem}-clinician.md", clinician)
    safe_files.write_output(ROOT, f"{stem}-patient.md", patient)
    return {"saved": True, "saved_in": str(path.parent), "weeks_used": total, "not_in_table": unmatched}


# ---------------- lesson ----------------

def lesson_rules():
    return {"rules": ["Activity minutes must add up to exactly the lesson length.",
                      "2 to 8 activities, each at least 2 minutes.",
                      "For lessons over 20 minutes no single activity may take more than 60 percent of the time.",
                      "1 to 4 objectives. One way to check understanding. One support idea and one stretch idea.",
                      "No links, images or HTML in any text. Plain sentences."]}


def submit_lesson(subject, topic, grade, minutes, objectives, activities, check, support, stretch, notes_from_teacher=""):
    if not isinstance(minutes, str) or not minutes.isdigit() or not 5 <= int(minutes) <= 240:
        raise ValueError("minutes must be a whole number from 5 to 240, as text")
    total_time = int(minutes)
    if not isinstance(objectives, list) or not 1 <= len(objectives) <= 4:
        raise ValueError("objectives: send 1 to 4")
    if not isinstance(activities, list) or not 2 <= len(activities) <= 8:
        raise ValueError("activities: send 2 to 8")
    rows, used = [], 0
    for number, act in enumerate(activities, 1):
        mins = act.get("minutes")
        if not isinstance(mins, str) or not mins.isdigit() or int(mins) < 2:
            raise ValueError(f"activity {number}: minutes must be a whole number of at least 2, as text")
        used += int(mins)
        if total_time > 20 and int(mins) > 0.6 * total_time:
            raise ValueError(f"activity {number} takes more than 60 percent of the lesson. Split it")
        rows.append((clean(act.get("name", ""), 80), int(mins), clean(act.get("description", ""))))
    if used != total_time:
        raise ValueError(f"activity minutes add up to {used}, the lesson is {total_time}. Nothing was written")
    for label, value in (("check", check), ("support", support), ("stretch", stretch)):
        if not isinstance(value, str) or not clean(value):
            raise ValueError(f"{label} must not be empty")
    out = [f"# {clean(topic, 100)}", "", f"**{BANNER}**", "", "Drafted by a model. Time and structure were checked by code. The content was not.", "",
           f"Subject: {clean(subject, 60)}  |  Grade or age: {clean(grade, 40)}  |  Length: {total_time} minutes", "",
           "## Objectives", ""] + [f"- {clean(o)}" for o in objectives] + ["", "## Activities", "",
           "| Minutes | Activity | What happens |", "|---|---|---|"]
    out += [f"| {m} | {n} | {d} |" for n, m, d in rows]
    out += ["", f"**Check understanding:** {clean(check)}", "", f"**Support:** {clean(support)}", "", f"**Stretch:** {clean(stretch)}", ""]
    if notes_from_teacher:
        out += [f"**Teacher's class notes (as given):** {clean(notes_from_teacher)}", ""]
    path = safe_files.write_output(ROOT, f"lesson-{slug(topic)}-{slug(grade)}.md", "\n".join(out) + "\n")
    return {"saved": True, "saved_in": str(path.parent), "file": path.name, "minutes_checked": used}


# ---------------- tools ----------------

def obj(properties, required):
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


S = {"type": "string"}
LIST = {"type": "array", "items": S}
TOOLS = {
    "list_cases": {"fn": list_cases, "schema": obj({}, []), "description": "List the made-up rehab cases in the folder."},
    "read_case": {"fn": read_case, "schema": obj({"name": S}, ["name"]),
                  "description": "Read one rehab case: matched codes, rules in force and the exercise ids allowed for it."},
    "submit_rehab": {
        "fn": submit_rehab,
        "schema": obj({"name": S, "phases": {"type": "array", "items": obj({"weeks": S, "exercise_ids": LIST}, ["weeks", "exercise_ids"])}},
                      ["name", "phases"]),
        "description": "Send phases as weeks and exercise ids only. Code checks the rules and writes the clinician page and patient page. "
                       "Each call replaces both, so always send the complete list."},
    "lesson_rules": {"fn": lesson_rules, "schema": obj({}, []), "description": "The checks a lesson plan must pass."},
    "submit_lesson": {
        "fn": submit_lesson,
        "schema": obj({"subject": S, "topic": S, "grade": S, "minutes": S, "objectives": LIST,
                       "activities": {"type": "array", "items": obj({"name": S, "minutes": S, "description": S}, ["name", "minutes", "description"])},
                       "check": S, "support": S, "stretch": S, "notes_from_teacher": S},
                      ["subject", "topic", "grade", "minutes", "objectives", "activities", "check", "support", "stretch"]),
        "description": "Send the drafted lesson. Code checks the minutes add up and the structure, then saves the page."},
}

if __name__ == "__main__":
    serve("plan-maker", TOOLS)
