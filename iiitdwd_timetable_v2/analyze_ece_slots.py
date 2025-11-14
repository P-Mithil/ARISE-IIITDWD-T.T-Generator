#!/usr/bin/env python3
"""
Analyze available slots for ECE-A-Sem1 to understand why CS161 cannot be scheduled
"""

import os
import sys
from datetime import time

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from utils.data_models import Section, TimeBlock

def analyze_ece_slots():
    """Analyze available slots for ECE-A-Sem1"""
    
    # Get data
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

    # Get elective and combined sessions
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    combined_sessions = run_phase4_corrected(courses, sections)

    # Find ECE-A-Sem1 section
    ece_section = next(s for s in sections if s.program == 'ECE' and s.semester == 1)
    print(f"=== ECE-A-Sem1 Available Slots Analysis ===")
    print(f"Section: {ece_section.label}")
    
    # Define all possible time slots (9:00 AM - 6:00 PM)
    all_slots = [
        # Morning slots
        TimeBlock("Monday", time(9, 0), time(10, 30)),
        TimeBlock("Monday", time(10, 45), time(12, 15)),
        TimeBlock("Tuesday", time(9, 0), time(10, 30)),
        TimeBlock("Tuesday", time(10, 45), time(12, 15)),
        TimeBlock("Wednesday", time(9, 0), time(10, 30)),
        TimeBlock("Wednesday", time(10, 45), time(12, 15)),
        TimeBlock("Thursday", time(9, 0), time(10, 30)),
        TimeBlock("Thursday", time(10, 45), time(12, 15)),
        TimeBlock("Friday", time(9, 0), time(10, 30)),
        TimeBlock("Friday", time(10, 45), time(12, 15)),
        
        # Afternoon slots
        TimeBlock("Monday", time(14, 0), time(15, 30)),
        TimeBlock("Monday", time(15, 45), time(17, 15)),
        TimeBlock("Tuesday", time(14, 0), time(15, 30)),
        TimeBlock("Tuesday", time(15, 45), time(17, 15)),
        TimeBlock("Wednesday", time(14, 0), time(15, 30)),
        TimeBlock("Wednesday", time(15, 45), time(17, 15)),
        TimeBlock("Thursday", time(14, 0), time(15, 30)),
        TimeBlock("Thursday", time(15, 45), time(17, 15)),
        TimeBlock("Friday", time(14, 0), time(15, 30)),
        TimeBlock("Friday", time(15, 45), time(17, 15)),
        
        # Evening slots
        TimeBlock("Monday", time(17, 30), time(19, 0)),
        TimeBlock("Tuesday", time(17, 30), time(19, 0)),
        TimeBlock("Wednesday", time(17, 30), time(19, 0)),
        TimeBlock("Thursday", time(17, 30), time(19, 0)),
        TimeBlock("Friday", time(17, 30), time(19, 0)),
    ]
    
    # Check conflicts for each period
    for period in ['PRE', 'POST']:
        print(f"\n=== {period} Period ===")
        
        # Find conflicts
        conflicts = []
        
        # Check elective conflicts
        for session in elective_sessions:
            if (hasattr(session, 'section') and session.section == ece_section.label and 
                hasattr(session, 'period') and session.period == period):
                conflicts.append(('ELECTIVE', session.block))
        
        # Check combined conflicts
        for session in combined_sessions:
            if isinstance(session, dict):
                session_sections = session.get('sections', [])
                session_period = session.get('period', '')
                session_block = session.get('time_block')
                if (ece_section.label in session_sections and 
                    session_period == period and session_block):
                    conflicts.append(('COMBINED', session_block))
        
        print(f"Conflicts found: {len(conflicts)}")
        for conflict_type, block in conflicts:
            print(f"  {conflict_type}: {block.day} {block.start}-{block.end}")
        
        # Find available slots
        available_slots = []
        for slot in all_slots:
            has_conflict = False
            for conflict_type, conflict_block in conflicts:
                if slot.overlaps(conflict_block):
                    has_conflict = True
                    break
            
            if not has_conflict:
                available_slots.append(slot)
        
        print(f"Available slots: {len(available_slots)}")
        for slot in available_slots:
            print(f"  {slot.day} {slot.start}-{slot.end}")
        
        # Check if we have enough slots for CS161 (3 sessions: 2 lectures + 1 tutorial)
        if len(available_slots) >= 3:
            print(f"✅ SUFFICIENT SLOTS: {len(available_slots)} >= 3 needed")
        else:
            print(f"❌ INSUFFICIENT SLOTS: {len(available_slots)} < 3 needed")

if __name__ == "__main__":
    analyze_ece_slots()

