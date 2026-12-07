"""Subject registry (whether a subject is active is computed from the DB at runtime)."""



SUBJECTS = [
    {"id": "data_science", "name": "Data Science",
     "subject_id": "subject1_data_science", "icon": "📊",
     "description": "Introduction to Data Science using Python"},
    {"id": "subject2", "name": "Subject 2", "subject_id": "subject2",
     "icon": "📘", "description": "Coming soon"},
    {"id": "subject3", "name": "Subject 3", "subject_id": "subject3",
     "icon": "📗", "description": "Coming soon"},
    {"id": "subject4", "name": "Subject 4", "subject_id": "subject4",
     "icon": "📙", "description": "Coming soon"},
    {"id": "subject5", "name": "Subject 5", "subject_id": "subject5",
     "icon": "📕", "description": "Coming soon"},
    {"id": "subject6", "name": "Subject 6", "subject_id": "subject6",
     "icon": "📒", "description": "Coming soon"},
]


BY_ID = {s["id"]: s for s in SUBJECTS}
