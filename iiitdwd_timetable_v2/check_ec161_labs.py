#!/usr/bin/env python3
"""Check EC161 lab scheduling"""

from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from modules_v2.phase1_data_validation_v2 import run_phase1
from utils.data_models import Section
from generate_24_sheets import map_corrected_schedule_to_sessions

courses, _, _ = run_phase1()
sections = [
    Section('CSE', 1, 'A', 1, 30), Section('CSE', 1, 'B', 1, 30),
    Section('DSAI', 2, 'A', 1, 30), Section('ECE', 2, 'A', 1, 30)
]

result = run_phase4_corrected(courses, sections)
combined_sessions = result['schedule']
periods = ['PreMid', 'PostMid']
sessions = map_corrected_schedule_to_sessions(combined_sessions, sections, periods, courses, [])

ec161_sessions = [s for s in sessions if s.get('course_code', '').split('-')[0] == 'EC161']
print(f"EC161 sessions: {len(ec161_sessions)}\n")

for s in ec161_sessions:
    course_code = s.get('course_code', 'N/A')
    session_sections = s.get('sections', [])
    period = s.get('period', 'N/A')
    session_type = s.get('session_type', 'N/A')
    room = s.get('room', 'N/A')
    day = s.get('day', 'N/A')
    time_block = s.get('time_block')
    time_str = f"{time_block.start}-{time_block.end}" if time_block else "N/A"
    
    print(f"  {course_code}: sections={session_sections}, period={period}, type={session_type}, room={room}, day={day}, time={time_str}")

# Check which sections should have EC161-LAB
print("\n" + "="*80)
print("EC161-LAB EXPECTED LOCATIONS")
print("="*80)

# EC161 is in PostMid for CSE, PreMid for DSAI/ECE (cross-group sync)
expected_labs = [
    ('CSE-A-Sem1', 'POST'),
    ('CSE-B-Sem1', 'POST'),
    ('DSAI-A-Sem1', 'PRE'),
    ('ECE-A-Sem1', 'PRE')
]

for section, period in expected_labs:
    lab_sessions = [s for s in ec161_sessions 
                   if section in s.get('sections', []) 
                   and s.get('period') == period 
                   and s.get('session_type') == 'P']
    status = "✅ FOUND" if lab_sessions else "❌ MISSING"
    print(f"  {status} {section} {period}: {len(lab_sessions)} lab(s)")





