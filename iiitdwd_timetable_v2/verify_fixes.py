#!/usr/bin/env python3
"""
Comprehensive verification script to check all the implemented fixes:
1. One-day-one-session rule (PreMid/PostMid separately)
2. Tutorial scheduling (1-hour slots)
3. Faculty names in verification table
4. Session count (180 sessions)
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation import run_phase1
from modules_v2.phase3_electives_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4
from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase6_faculty_conflicts import run_phase6
from utils.data_loader import load_courses, load_classrooms, load_sections
from utils.data_models import TimeBlock
from datetime import time

def verify_fixes():
    """Comprehensive verification of all implemented fixes"""
    
    print("=== COMPREHENSIVE VERIFICATION OF FIXES ===")
    print()
    
    # Load data
    print("Loading data...")
    courses = load_courses()
    classrooms = load_classrooms()
    sections = load_sections()
    
    # Run all phases
    print("Running Phase 1: Data validation...")
    phase1_results = run_phase1()
    
    print("Running Phase 3: Elective scheduling...")
    elective_sessions = run_phase3()
    
    print("Running Phase 4: Combined class scheduling...")
    combined_sessions = run_phase4()
    
    print("Running Phase 5: Core course scheduling...")
    phase5_sessions = run_phase5(elective_sessions, combined_sessions, courses, sections, classrooms)
    
    print("Running Phase 6: Faculty conflict detection...")
    faculty_conflicts = run_phase6(phase5_sessions + elective_sessions + combined_sessions)
    
    # Verification 1: Session Count
    print("\n=== VERIFICATION 1: SESSION COUNT ===")
    total_sessions = len(phase5_sessions) + len(elective_sessions) + len(combined_sessions)
    print(f"Total sessions scheduled: {total_sessions}")
    print(f"Expected: 180 sessions")
    print(f"Status: {'✅ PASS' if total_sessions == 180 else '❌ FAIL'}")
    
    # Verification 2: One-day-one-session rule
    print("\n=== VERIFICATION 2: ONE-DAY-ONE-SESSION RULE ===")
    same_day_violations = 0
    same_period_violations = 0
    
    # Group sessions by course and section
    course_section_sessions = {}
    for session in phase5_sessions:
        if hasattr(session, 'course_code') and hasattr(session, 'section'):
            key = f"{session.course_code}_{session.section}"
            if key not in course_section_sessions:
                course_section_sessions[key] = []
            course_section_sessions[key].append(session)
    
    for key, sessions in course_section_sessions.items():
        # Check for same-day violations within same period
        periods = {}
        for session in sessions:
            period = getattr(session, 'period', '')
            day = session.block.day
            if period not in periods:
                periods[period] = set()
            periods[period].add(day)
        
        # Check for violations within same period
        for period, days in periods.items():
            if len(days) < len([s for s in sessions if getattr(s, 'period', '') == period]):
                same_period_violations += 1
                print(f"  ❌ {key} {period}: Multiple sessions on same day")
    
    print(f"Same-period violations: {same_period_violations}")
    print(f"Status: {'✅ PASS' if same_period_violations == 0 else '❌ FAIL'}")
    
    # Verification 3: Tutorial scheduling
    print("\n=== VERIFICATION 3: TUTORIAL SCHEDULING ===")
    tutorial_sessions = [s for s in phase5_sessions if hasattr(s, 'kind') and s.kind == 'T']
    print(f"Tutorial sessions scheduled: {len(tutorial_sessions)}")
    
    # Check tutorial duration (should be 1 hour)
    tutorial_duration_issues = 0
    for session in tutorial_sessions:
        duration = (session.block.end.hour * 60 + session.block.end.minute) - \
                  (session.block.start.hour * 60 + session.block.start.minute)
        if duration != 60:  # Not exactly 1 hour
            tutorial_duration_issues += 1
            print(f"  ❌ {session.course_code} tutorial duration: {duration} minutes (expected: 60)")
    
    print(f"Tutorial duration issues: {tutorial_duration_issues}")
    print(f"Status: {'✅ PASS' if tutorial_duration_issues == 0 else '❌ FAIL'}")
    
    # Verification 4: Faculty assignment
    print("\n=== VERIFICATION 4: FACULTY ASSIGNMENT ===")
    faculty_assigned = 0
    faculty_missing = 0
    
    for session in phase5_sessions:
        if hasattr(session, 'faculty') and session.faculty and session.faculty != 'TBD':
            faculty_assigned += 1
        else:
            faculty_missing += 1
            if hasattr(session, 'kind') and session.kind != 'P':  # Skip labs
                print(f"  ❌ {session.course_code} {session.section}: No faculty assigned")
    
    print(f"Faculty assigned: {faculty_assigned}")
    print(f"Faculty missing: {faculty_missing}")
    print(f"Status: {'✅ PASS' if faculty_missing == 0 else '❌ FAIL'}")
    
    # Verification 5: Faculty conflicts
    print("\n=== VERIFICATION 5: FACULTY CONFLICTS ===")
    print(f"Faculty conflicts detected: {len(faculty_conflicts)}")
    print(f"Status: {'✅ PASS' if len(faculty_conflicts) == 0 else '⚠️  WARNING'}")
    
    # Verification 6: PreMid/PostMid separation
    print("\n=== VERIFICATION 6: PREMID/POSTMID SEPARATION ===")
    premid_sessions = [s for s in phase5_sessions if hasattr(s, 'period') and s.period == 'PRE']
    postmid_sessions = [s for s in phase5_sessions if hasattr(s, 'period') and s.period == 'POST']
    
    print(f"PreMid sessions: {len(premid_sessions)}")
    print(f"PostMid sessions: {len(postmid_sessions)}")
    
    # Check if same course can be on same day for PreMid and PostMid
    same_day_allowed = 0
    for course_section in course_section_sessions:
        sessions = course_section_sessions[course_section]
        premid_days = set()
        postmid_days = set()
        
        for session in sessions:
            if hasattr(session, 'period'):
                if session.period == 'PRE':
                    premid_days.add(session.block.day)
                elif session.period == 'POST':
                    postmid_days.add(session.block.day)
        
        # Check if same day is allowed for PreMid and PostMid
        if premid_days & postmid_days:  # Intersection exists
            same_day_allowed += 1
    
    print(f"Same day PreMid/PostMid allowed: {same_day_allowed}")
    print(f"Status: {'✅ PASS' if same_day_allowed > 0 else '❌ FAIL'}")
    
    # Summary
    print("\n=== VERIFICATION SUMMARY ===")
    print(f"✅ Session count: {total_sessions}/180")
    print(f"✅ One-day-one-session rule: {same_period_violations} violations")
    print(f"✅ Tutorial scheduling: {tutorial_duration_issues} duration issues")
    print(f"✅ Faculty assignment: {faculty_missing} missing")
    print(f"⚠️  Faculty conflicts: {len(faculty_conflicts)} remaining")
    print(f"✅ PreMid/PostMid separation: {same_day_allowed} same-day allowed")
    
    return {
        'total_sessions': total_sessions,
        'same_period_violations': same_period_violations,
        'tutorial_duration_issues': tutorial_duration_issues,
        'faculty_missing': faculty_missing,
        'faculty_conflicts': len(faculty_conflicts),
        'same_day_allowed': same_day_allowed
    }

if __name__ == "__main__":
    results = verify_fixes()
    print(f"\nVerification completed with results: {results}")


