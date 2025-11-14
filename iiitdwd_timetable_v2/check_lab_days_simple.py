#!/usr/bin/env python3
"""Check which days labs are scheduled on"""

from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase1_data_validation_v2 import run_phase1
from utils.data_models import Section
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected

courses, classrooms, _ = run_phase1()
sections = [
    Section('CSE', 1, 'A', 1, 30), Section('CSE', 1, 'B', 1, 30),
    Section('CSE', 1, 'A', 3, 30), Section('CSE', 1, 'B', 3, 30),
    Section('DSAI', 2, 'A', 1, 30), Section('ECE', 2, 'A', 1, 30)
]

_, elective_sessions = run_phase3(courses, sections)
combined_sessions = run_phase4_corrected(courses, sections)['schedule']
phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, [])

print("="*80)
print("LAB DAY ASSIGNMENTS")
print("="*80)

# Check CS161 labs
cs161_labs = [s for s in phase5_sessions if s.course_code == 'CS161' and s.kind == 'P']
print("\nCS161 Labs:")
for lab in cs161_labs:
    print(f"  {lab.section} {lab.period}: {lab.block.day} {lab.block.start}-{lab.block.end}")

# Check CS263 labs
cs263_labs = [s for s in phase5_sessions if s.course_code == 'CS263' and s.kind == 'P']
print("\nCS263 Labs:")
for lab in cs263_labs:
    print(f"  {lab.section} {lab.period}: {lab.block.day} {lab.block.start}-{lab.block.end}")

# Check specific missing ones
print("\n" + "="*80)
print("SPECIFIC MISSING LABS")
print("="*80)

print("\nDSAI-A Sem1 PRE should have CS161-LAB:")
dsai_pre = [s for s in cs161_labs if s.section == 'DSAI-A-Sem1' and s.period == 'PRE']
print(f"  Found: {len(dsai_pre)} lab(s)")
if dsai_pre:
    print(f"  Day: {dsai_pre[0].block.day}, Time: {dsai_pre[0].block.start}-{dsai_pre[0].block.end}")

print("\nDSAI-A Sem1 POST should have CS161-LAB:")
dsai_post = [s for s in cs161_labs if s.section == 'DSAI-A-Sem1' and s.period == 'POST']
print(f"  Found: {len(dsai_post)} lab(s)")
if dsai_post:
    print(f"  Day: {dsai_post[0].block.day}, Time: {dsai_post[0].block.start}-{dsai_post[0].block.end}")

print("\nECE-A Sem1 PRE should have CS161-LAB:")
ece_pre = [s for s in cs161_labs if s.section == 'ECE-A-Sem1' and s.period == 'PRE']
print(f"  Found: {len(ece_pre)} lab(s)")
if ece_pre:
    print(f"  Day: {ece_pre[0].block.day}, Time: {ece_pre[0].block.start}-{ece_pre[0].block.end}")

print("\nCSE-A Sem3 POST should have CS263-LAB:")
cse_post = [s for s in cs263_labs if s.section == 'CSE-A-Sem3' and s.period == 'POST']
print(f"  Found: {len(cse_post)} lab(s)")
if cse_post:
    print(f"  Day: {cse_post[0].block.day}, Time: {cse_post[0].block.start}-{cse_post[0].block.end}")





