#!/usr/bin/env python3
"""
Debug script to analyze why ECE-A-Sem1 CS161 cannot be scheduled
"""

import os
import sys
from datetime import time

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules_v2.phase5_core_courses import get_available_time_slots, calculate_slots_needed
from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from utils.data_models import Section, TimeBlock

def analyze_ece_scheduling():
    """Analyze why ECE-A-Sem1 CS161 cannot be scheduled"""
    
    print("=== DEBUG: ECE-A-Sem1 CS161 Scheduling Analysis ===")
    
    # Get data
    courses, classrooms, _ = run_phase1()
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
    print(f"Analyzing section: {ece_section.label}")
    
    # Find CS161 course
    cs161_course = next(c for c in courses if c.code == 'CS161' and c.credits == 4 and c.department == 'ECE')
    print(f"Course: {cs161_course.code} ({cs161_course.name}) - {cs161_course.credits} credits")
    print(f"LTPSC: {cs161_course.ltpsc}")
    
    # Calculate slots needed
    slots_needed = calculate_slots_needed(cs161_course.ltpsc)
    print(f"Slots needed: {slots_needed}")
    
    # Analyze for both periods
    for period in ['PRE', 'POST']:
        print(f"\n=== {period} Period Analysis ===")
        
        # Initialize occupied_slots
        occupied_slots = {}
        key = f"{ece_section.label}_{period}"
        occupied_slots[key] = []
        
        # Add elective sessions
        for session in elective_sessions:
            if (hasattr(session, 'section') and session.section == ece_section.label and 
                hasattr(session, 'period') and session.period == period):
                occupied_slots[key].append((session.block, 'ELECTIVE'))
                print(f"  Elective conflict: {session.block.day} {session.block.start}-{session.block.end}")
        
        # Add combined sessions
        for session in combined_sessions:
            if isinstance(session, dict):
                session_sections = session.get('sections', [])
                session_period = session.get('period', '')
                session_block = session.get('time_block')
                course_code = session.get('course_code', 'COMBINED')
                
                if (ece_section.label in session_sections and 
                    session_period == period and session_block):
                    occupied_slots[key].append((session_block, course_code))
                    print(f"  Combined conflict: {session_block.day} {session_block.start}-{session_block.end} ({course_code})")
        
        print(f"  Total occupied slots: {len(occupied_slots[key])}")
        
        # Get available slots
        available_slots = get_available_time_slots(
            ece_section.semester, occupied_slots, cs161_course.code, ece_section.label, period
        )
        
        print(f"  Available slots: {len(available_slots)}")
        print("  Available slots:")
        for slot in available_slots:
            print(f"    {slot.day} {slot.start}-{slot.end}")
        
        # Check if we have enough slots
        if len(available_slots) >= slots_needed['total']:
            print(f"  [OK] SUFFICIENT SLOTS: {len(available_slots)} >= {slots_needed['total']} needed")
        else:
            print(f"  [FAIL] INSUFFICIENT SLOTS: {len(available_slots)} < {slots_needed['total']} needed")
            
            # Analyze what's blocking
            print("  Analyzing conflicts...")
            
            # Define all possible time slots (9:00 AM - 6:00 PM)
            all_possible_slots = [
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
                
                # 2-hour lab slots
                TimeBlock("Monday", time(9, 0), time(11, 0)),
                TimeBlock("Monday", time(11, 0), time(13, 0)),
                TimeBlock("Monday", time(14, 0), time(16, 0)),
                TimeBlock("Monday", time(16, 0), time(18, 0)),
                TimeBlock("Tuesday", time(9, 0), time(11, 0)),
                TimeBlock("Tuesday", time(11, 0), time(13, 0)),
                TimeBlock("Tuesday", time(14, 0), time(16, 0)),
                TimeBlock("Tuesday", time(16, 0), time(18, 0)),
                TimeBlock("Wednesday", time(9, 0), time(11, 0)),
                TimeBlock("Wednesday", time(11, 0), time(13, 0)),
                TimeBlock("Wednesday", time(14, 0), time(16, 0)),
                TimeBlock("Wednesday", time(16, 0), time(18, 0)),
                TimeBlock("Thursday", time(9, 0), time(11, 0)),
                TimeBlock("Thursday", time(11, 0), time(13, 0)),
                TimeBlock("Thursday", time(14, 0), time(16, 0)),
                TimeBlock("Thursday", time(16, 0), time(18, 0)),
                TimeBlock("Friday", time(9, 0), time(11, 0)),
                TimeBlock("Friday", time(11, 0), time(13, 0)),
                TimeBlock("Friday", time(14, 0), time(16, 0)),
                TimeBlock("Friday", time(16, 0), time(18, 0)),
            ]
            
            # Check each possible slot
            lunch_conflicts = [TimeBlock(day, time(12, 30), time(13, 30)) for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]]
            
            free_slots = []
            lunch_rejected = 0
            overlap_rejected = 0
            
            for slot in all_possible_slots:
                # Check lunch conflicts
                lunch_conflict = False
                for lunch in lunch_conflicts:
                    if slot.overlaps(lunch):
                        lunch_conflict = True
                        lunch_rejected += 1
                        break
                
                if lunch_conflict:
                    continue
                
                # Check overlap conflicts
                overlap_conflict = False
                for existing_data in occupied_slots[key]:
                    if isinstance(existing_data, tuple):
                        existing_slot, existing_course = existing_data
                    else:
                        existing_slot = existing_data
                    
                    if slot.overlaps(existing_slot):
                        overlap_conflict = True
                        overlap_rejected += 1
                        break
                
                if not overlap_conflict:
                    free_slots.append(slot)
            
            print(f"    Total possible slots: {len(all_possible_slots)}")
            print(f"    Free slots found: {len(free_slots)}")
            print(f"    Rejected by lunch: {lunch_rejected}")
            print(f"    Rejected by overlaps: {overlap_rejected}")
            
            print("    Free slots:")
            for slot in free_slots:
                print(f"      {slot.day} {slot.start}-{slot.end}")

if __name__ == "__main__":
    analyze_ece_scheduling()
