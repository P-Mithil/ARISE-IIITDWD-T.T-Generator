"""Debug script to check CS161 session durations"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected as run_phase4
from utils.data_models import Section
from datetime import time

# Run phases
courses, rooms, _ = run_phase1()
sections = []
for dept in ["CSE", "DSAI", "ECE"]:
    for sem in [1, 3, 5]:
        if dept == "CSE":
            sections.extend([
                Section(dept, 1, "A", sem, 30),
                Section(dept, 1, "B", sem, 30)
            ])
        else:
            sections.append(Section(dept, 2, "A", sem, 30))

_, elective = run_phase3(courses, sections)
phase4 = run_phase4(courses, sections)
phase5 = run_phase5(courses, sections, rooms, elective, [])

# Find CS161 sessions with 10:45 start
cs161_sessions = [s for s in phase5 if s.course_code == 'CS161' and s.block.start == time(10, 45)]

print(f'Found {len(cs161_sessions)} CS161 sessions with 10:45 start:')
for s in cs161_sessions[:10]:
    duration = (s.block.end.hour * 60 + s.block.end.minute) - (s.block.start.hour * 60 + s.block.start.minute)
    print(f'  {s.course_code} {s.section} {s.period}: {s.block.day} {s.block.start}-{s.block.end} (duration: {duration} min, kind: {s.kind})')

