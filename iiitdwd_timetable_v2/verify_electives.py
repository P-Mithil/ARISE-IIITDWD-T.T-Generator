#!/usr/bin/env python3
"""
Quick verification script to check if electives are being generated correctly
"""

import sys
import os
sys.path.append('.')

from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase1_data_validation_v2 import run_phase1
from utils.data_models import Section

def main():
    print("=== VERIFYING ELECTIVE SESSIONS ===")
    
    # Get sample data
    courses, classrooms, statistics = run_phase1()
    sections = []
    for dept in ['CSE', 'DSAI', 'ECE']:
        for sem in [1, 3, 5]:
            if dept == 'CSE':
                sections.extend([
                    Section(dept, 1, 'A', sem, 30),
                    Section(dept, 1, 'B', sem, 30)
                ])
            else:
                sections.append(Section(dept, 2, 'A', sem, 30))

    # Test Phase 3
    elective_baskets, elective_sessions = run_phase3(courses, sections)

    print(f'Total elective sessions: {len(elective_sessions)}')
    print(f'PreMid sessions: {len([s for s in elective_sessions if s.period == "PRE"])}')
    print(f'PostMid sessions: {len([s for s in elective_sessions if s.period == "POST"])}')

    # Check sample sessions
    if elective_sessions:
        sample = elective_sessions[0]
        print(f'Sample session section: {sample.section}')
        print(f'Sample session period: {sample.period}')
        print(f'Sample session day: {sample.block.day}')
        print(f'Sample session time: {sample.block.start} - {sample.block.end}')
        
        # Check for CSE-A-Sem1 sessions
        cse_sessions = [s for s in elective_sessions if s.section == 'CSE-A-Sem1']
        print(f'CSE-A-Sem1 sessions: {len(cse_sessions)}')
        for s in cse_sessions[:3]:  # Show first 3
            print(f'  - {s.block.day} {s.block.start}-{s.block.end} ({s.period})')
    
    print("\n=== VERIFICATION COMPLETE ===")

if __name__ == "__main__":
    main()
