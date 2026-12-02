"""Fixed facts. The model never writes these; it only picks from them.

STARTER DATA. Written by a non-clinician, not clinician-reviewed. A clinician must review this file before any real use.
Codes are ICD-10-CM prefixes. The longest matching prefix wins.
"""

# rules: no_graded_exercise = only breathing and relaxation, one phase, no scheduled progression.
#        start_recumbent    = the first phase may use lying or seated exercises only.
#        limits_needed      = a clinician must set limits (weight-bearing, heart rate, oxygen) before starting.
CONDITIONS = {
    "M54.5": dict(name="Low back pain", regions=["back", "hip", "general"], rules=[],
        red=["Numbness between the legs, or new trouble with bladder or bowels", "Fever or unexplained weight loss",
             "Pain after a significant injury", "Leg weakness that keeps getting worse"],
        measures=["Oswestry Disability Index", "Pain score 0-10"],
        note="Stay active. Avoid long bed rest."),
    "M17": dict(name="Osteoarthritis of the knee", regions=["knee", "hip", "general"], rules=[],
        red=["A hot, swollen joint with fever", "Calf pain or swelling", "The knee locks or gives way"],
        measures=["KOOS", "30-second chair stand", "Timed Up and Go"], note="Strength and load management."),
    "Z96.65": dict(name="Artificial knee joint", regions=["knee", "hip", "general"], rules=["limits_needed"],
        red=["Calf pain or swelling", "Wound redness, discharge or fever", "Sudden loss of bending or straightening"],
        measures=["KOOS JR", "Knee bend and straighten range", "Timed Up and Go"],
        note="The surgeon's protocol sets weight-bearing and range limits."),
    "M75.1": dict(name="Rotator cuff problem", regions=["shoulder", "general"], rules=[],
        red=["Sudden loss of the ability to lift the arm after an injury", "Night pain with feeling unwell",
             "New numbness or weakness in the arm"],
        measures=["QuickDASH", "Active shoulder lift range", "Pain score 0-10"],
        note="If repaired, the surgeon's protocol comes first."),
    "S83.5": dict(name="Knee cruciate ligament sprain", regions=["knee", "hip", "general"], rules=["limits_needed"],
        red=["The knee locks", "Swelling that does not settle", "Calf pain or swelling"],
        measures=["IKDC", "Single-leg hop tests", "Quadriceps strength comparison"],
        note="Move on by meeting criteria, not by the calendar."),
    "S72": dict(name="Fracture of the thigh bone", regions=["hip", "knee", "general"], rules=["limits_needed"],
        red=["Calf pain or swelling, chest pain or breathlessness", "Wound infection signs", "New confusion"],
        measures=["Timed Up and Go", "Berg Balance Scale", "Barthel Index"],
        note="The surgeon's weight-bearing limits govern everything."),
    "I63": dict(name="Stroke", regions=["general", "hip", "knee", "shoulder"], rules=["limits_needed"],
        red=["Any new or worse weakness, speech or vision change: call emergency services", "Severe headache",
             "Blood pressure above the limit the clinician set"],
        measures=["Berg Balance Scale", "10-metre walk test", "Modified Rankin Scale"],
        note="Specific tasks, repeated often."),
    "J44": dict(name="COPD", regions=["lung", "general"], rules=["limits_needed"],
        red=["Breathlessness getting worse, or a change in sputum", "Oxygen below the limit the clinician set", "Chest pain"],
        measures=["6-minute walk test", "mMRC breathlessness scale", "CAT score"], note="Pulmonary rehab pattern."),
    "I25": dict(name="Chronic ischaemic heart disease", regions=["heart", "general"], rules=["limits_needed"],
        red=["Chest pain or pressure with effort", "Fainting or nearly fainting", "Unusual breathlessness"],
        measures=["6-minute walk test", "Borg effort scale", "Heart rate and blood pressure, rest and peak"],
        note="Cardiac rehab pattern. The clinician sets heart-rate limits."),
    "G90.A": dict(name="Postural orthostatic tachycardia syndrome (POTS)", regions=["general", "lung"],
        rules=["start_recumbent"],
        red=["Fainting with injury", "Chest pain", "Resting heart rate far above the person's usual"],
        measures=["Heart rate and blood pressure lying and standing", "Symptom diary", "COMPASS-31"],
        note="Lying or seated first. Upright work comes last. Heat and dehydration make symptoms worse."),
    "G93.32": dict(name="ME/CFS", regions=["lung", "general"], rules=["no_graded_exercise"],
        red=["A crash after activity that does not settle", "Fast loss of function"],
        measures=["Symptom and activity diary", "DePaul Symptom Questionnaire"],
        note="Pacing and rest. Graded exercise is not recommended (NICE NG206, 2021). Post-exertional malaise is the illness, not a setback."),
    "U09.9": dict(name="Post COVID-19 condition", regions=["general", "lung"], rules=["start_recumbent"],
        red=["Chest pain, or oxygen dropping with effort", "Fainting", "New neurological symptoms"],
        measures=["Symptom diary", "Fatigue scale", "Heart rate and blood pressure lying and standing"],
        note="Screen for post-exertional malaise before any increase."),
    "M79.7": dict(name="Fibromyalgia", regions=["general"], rules=[],
        red=["New weakness in one area", "Fever or unexplained weight loss"],
        measures=["FIQR", "Pain score 0-10"], note="Small steps. Flares follow doing too much."),
}

# kind: mobility, strength, aerobic, balance, breathing, relax. position: recumbent (lying), seated, upright.
EXERCISES = {
    "ankle_pumps": ("Ankle pumps", "recumbent", "mobility", ["knee", "hip", "general"], "2 sets of 20, slow"),
    "heel_slides": ("Heel slides", "recumbent", "mobility", ["knee", "hip"], "2 sets of 10, slow"),
    "quad_set": ("Thigh squeeze (quad set)", "recumbent", "strength", ["knee", "hip"], "10 holds of 5 seconds"),
    "straight_leg_raise": ("Straight leg raise", "recumbent", "strength", ["knee", "hip", "back"], "2 sets of 8"),
    "bridge": ("Bridge", "recumbent", "strength", ["hip", "back"], "2 sets of 8"),
    "pelvic_tilt": ("Pelvic tilt", "recumbent", "mobility", ["back"], "2 sets of 10, slow"),
    "wand_flexion": ("Lying arm raise with a stick", "recumbent", "mobility", ["shoulder"], "2 sets of 10, pain-free range"),
    "diaphragm_breathing": ("Belly breathing", "recumbent", "breathing", ["lung", "general"], "5 minutes, once or twice a day"),
    "relaxation": ("Progressive relaxation", "recumbent", "relax", ["general"], "10 minutes, once a day"),
    "pursed_lip_breathing": ("Pursed-lip breathing", "seated", "breathing", ["lung", "general"], "5 minutes, as needed"),
    "seated_march": ("Seated marching", "seated", "aerobic", ["general", "knee", "hip", "heart", "lung"], "2 minutes, easy"),
    "recumbent_bike": ("Recumbent bike", "seated", "aerobic", ["knee", "hip", "back", "heart", "lung", "general"],
                       "5 minutes, easy enough to talk"),
    "rowing_machine": ("Rowing machine, light", "seated", "aerobic", ["general", "heart", "lung"], "5 minutes, easy enough to talk"),
    "scapular_squeeze": ("Shoulder blade squeeze", "seated", "strength", ["shoulder", "general"], "2 sets of 10"),
    "shoulder_rotation_iso": ("Shoulder rotation press into a wall", "seated", "strength", ["shoulder"], "5 holds of 5 seconds"),
    "pendulum": ("Arm pendulum", "upright", "mobility", ["shoulder"], "1 minute each way"),
    "sit_to_stand": ("Sit to stand", "upright", "strength", ["knee", "hip", "general", "back"], "2 sets of 5"),
    "heel_raise": ("Heel raise, holding a support", "upright", "strength", ["knee", "general"], "2 sets of 10"),
    "mini_squat": ("Mini squat, holding a support", "upright", "strength", ["knee", "hip"], "2 sets of 8"),
    "balance_support": ("Standing balance near a support", "upright", "balance", ["knee", "hip", "general"], "3 holds of 20 seconds"),
    "short_walk": ("Short walk", "upright", "aerobic", ["knee", "hip", "back", "general", "heart", "lung"], "5 minutes, easy pace"),
    "pool_walk": ("Walking in water", "upright", "aerobic", ["knee", "hip", "back"], "10 minutes, easy pace"),
}

PROGRESS = {
    "mobility": "The movement is comfortable and symptoms are no worse the next day.",
    "strength": "The set is easy with good form, and any soreness settles within 24 hours.",
    "aerobic": "You can talk comfortably during it, and symptoms are no worse the next day.",
    "balance": "You stay steady for the full time with only a light touch on the support.",
    "breathing": "No scheduled progression. Practise as often as it helps.",
    "relax": "No scheduled progression. Practise as often as it helps.",
}

PHASE_NAMES = ["Phase 1: settle", "Phase 2: build", "Phase 3: extend", "Phase 4: return"]


def lookup(code):
    code = code.strip().upper().replace(" ", "").replace(".", "")
    best = None
    for key in CONDITIONS:
        if code.startswith(key.replace(".", "")):
            if best is None or len(key) > len(best):
                best = key
    return (best, CONDITIONS[best]) if best else (None, None)
