"""Only invented records are distributed with SandhiTrack."""
SEED_NOTE = ("Morning stiffness in the right knee, most noticeable on stairs.\n"
             "Continue the previously documented activity diary until the next review.\n"
             "The diary will help compare stair difficulty across visits.")
SEED_FIELDS = dict(zip(("finding", "plan", "rationale"), SEED_NOTE.splitlines()))
CASES = [
    ("ST-001", "Mira Rao", "MR", "Right knee", "55–64"),
    ("ST-002", "Dev Shah", "DS", "Left knee", "45–54"),
    ("ST-003", "Leela Sen", "LS", "Both knees", "65–74"),
]
