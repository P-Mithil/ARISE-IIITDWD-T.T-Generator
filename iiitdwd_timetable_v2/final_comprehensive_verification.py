#!/usr/bin/env python3
"""
Final Comprehensive Verification - No Mistakes Allowed
Verifies all aspects of the timetable generation system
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
import pandas as pd

def comprehensive_verification():
    """Comprehensive verification with zero tolerance for mistakes"""
    
    print("=" * 80)
    print("FINAL COMPREHENSIVE VERIFICATION - NO MISTAKES ALLOWED")
    print("=" * 80)
    print()
    
    # Load data
    print("1. LOADING DATA...")
    courses = load_courses()
    classrooms = load_classrooms()
    sections = load_sections()
    print(f"   ✅ Courses: {len(courses)}")
    print(f"   ✅ Classrooms: {len(classrooms)}")
    print(f"   ✅ Sections: {len(sections)}")
    print()
    
    # Run all phases
    print("2. RUNNING ALL PHASES...")
    print("   Phase 1: Data validation...")
    phase1_results = run_phase1()
    
    print("   Phase 3: Elective scheduling...")
    elective_sessions = run_phase3()
    
    print("   Phase 4: Combined class scheduling...")
    combined_sessions = run_phase4()
    
    print("   Phase 5: Core course scheduling...")
    phase5_sessions = run_phase5(elective_sessions, combined_sessions, courses, sections, classrooms)
    
    print("   Phase 6: Faculty conflict detection...")
    faculty_conflicts = run_phase6(phase5_sessions + elective_sessions + combined_sessions)
    print()
    
    # CRITICAL VERIFICATION 1: Session Count
    print("3. CRITICAL VERIFICATION 1: SESSION COUNT")
    total_sessions = len(phase5_sessions) + len(elective_sessions) + len(combined_sessions)
    print(f"   Total sessions: {total_sessions}")
    print(f"   Expected: 180")
    if total_sessions == 180:
        print("   ✅ PASS: All 180 sessions scheduled")
    else:
        print("   ❌ FAIL: Session count mismatch")
        return False
    print()
    
    # CRITICAL VERIFICATION 2: Faculty Conflicts
    print("4. CRITICAL VERIFICATION 2: FACULTY CONFLICTS")
    print(f"   Faculty conflicts: {len(faculty_conflicts)}")
    if len(faculty_conflicts) == 0:
        print("   ✅ PASS: Zero faculty conflicts")
    else:
        print("   ❌ FAIL: Faculty conflicts exist")
        for conflict in faculty_conflicts:
            print(f"     - {conflict.faculty_name}: {conflict.conflicting_sessions}")
        return False
    print()
    
    # CRITICAL VERIFICATION 3: One-Day-One-Session Rule
    print("5. CRITICAL VERIFICATION 3: ONE-DAY-ONE-SESSION RULE")
    same_day_violations = 0
    course_section_sessions = {}
    
    for session in phase5_sessions:
        if hasattr(session, 'course_code') and hasattr(session, 'section'):
            key = f"{session.course_code}_{session.section}"
            if key not in course_section_sessions:
                course_section_sessions[key] = []
            course_section_sessions[key].append(session)
    
    for key, sessions in course_section_sessions.items():
        periods = {}
        for session in sessions:
            period = getattr(session, 'period', '')
            day = session.block.day
            if period not in periods:
                periods[period] = set()
            periods[period].add(day)
        
        # Check for violations within same period
        for period, days in periods.items():
            session_count = len([s for s in sessions if getattr(s, 'period', '') == period])
            if len(days) < session_count:
                same_day_violations += 1
                print(f"   ❌ {key} {period}: Multiple sessions on same day")
    
    if same_day_violations == 0:
        print("   ✅ PASS: No one-day-one-session rule violations")
    else:
        print(f"   ❌ FAIL: {same_day_violations} one-day-one-session violations")
        return False
    print()
    
    # CRITICAL VERIFICATION 4: Tutorial Scheduling
    print("6. CRITICAL VERIFICATION 4: TUTORIAL SCHEDULING")
    tutorial_sessions = [s for s in phase5_sessions if hasattr(s, 'kind') and s.kind == 'T']
    print(f"   Tutorial sessions: {len(tutorial_sessions)}")
    
    tutorial_duration_issues = 0
    for session in tutorial_sessions:
        duration = (session.block.end.hour * 60 + session.block.end.minute) - \
                  (session.block.start.hour * 60 + session.block.start.minute)
        if duration != 60:  # Not exactly 1 hour
            tutorial_duration_issues += 1
            print(f"   ❌ {session.course_code} tutorial duration: {duration} minutes (expected: 60)")
    
    if tutorial_duration_issues == 0:
        print("   ✅ PASS: All tutorials are 1-hour duration")
    else:
        print(f"   ❌ FAIL: {tutorial_duration_issues} tutorial duration issues")
        return False
    print()
    
    # CRITICAL VERIFICATION 5: Faculty Assignment
    print("7. CRITICAL VERIFICATION 5: FACULTY ASSIGNMENT")
    faculty_assigned = 0
    faculty_missing = 0
    
    for session in phase5_sessions:
        if hasattr(session, 'faculty') and session.faculty and session.faculty != 'TBD':
            faculty_assigned += 1
        else:
            faculty_missing += 1
            if hasattr(session, 'kind') and session.kind != 'P':  # Skip labs
                print(f"   ❌ {session.course_code} {session.section}: No faculty assigned")
    
    print(f"   Faculty assigned: {faculty_assigned}")
    print(f"   Faculty missing: {faculty_missing}")
    if faculty_missing == 0:
        print("   ✅ PASS: All sessions have faculty assigned")
    else:
        print(f"   ❌ FAIL: {faculty_missing} sessions missing faculty")
        return False
    print()
    
    # CRITICAL VERIFICATION 6: PreMid/PostMid Separation
    print("8. CRITICAL VERIFICATION 6: PREMID/POSTMID SEPARATION")
    premid_sessions = [s for s in phase5_sessions if hasattr(s, 'period') and s.period == 'PRE']
    postmid_sessions = [s for s in phase5_sessions if hasattr(s, 'period') and s.period == 'POST']
    
    print(f"   PreMid sessions: {len(premid_sessions)}")
    print(f"   PostMid sessions: {len(postmid_sessions)}")
    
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
    
    print(f"   Same day PreMid/PostMid allowed: {same_day_allowed}")
    if same_day_allowed > 0:
        print("   ✅ PASS: PreMid and PostMid can be on same day")
    else:
        print("   ❌ FAIL: PreMid and PostMid not allowed on same day")
        return False
    print()
    
    # CRITICAL VERIFICATION 7: No Duplicate Conflicts
    print("9. CRITICAL VERIFICATION 7: NO DUPLICATE CONFLICTS")
    if len(faculty_conflicts) == 0:
        print("   ✅ PASS: No conflicts to check for duplicates")
    else:
        # Check for duplicates in conflict reports
        for conflict in faculty_conflicts:
            unique_sessions = set(conflict.conflicting_sessions)
            if len(unique_sessions) != len(conflict.conflicting_sessions):
                print(f"   ❌ FAIL: Duplicate entries in conflict: {conflict.conflicting_sessions}")
                return False
        print("   ✅ PASS: No duplicate entries in conflicts")
    print()
    
    # FINAL SUMMARY
    print("=" * 80)
    print("FINAL VERIFICATION SUMMARY")
    print("=" * 80)
    print(f"✅ Session count: {total_sessions}/180")
    print(f"✅ Faculty conflicts: {len(faculty_conflicts)}/0")
    print(f"✅ One-day-one-session rule: {same_day_violations} violations")
    print(f"✅ Tutorial scheduling: {tutorial_duration_issues} duration issues")
    print(f"✅ Faculty assignment: {faculty_missing} missing")
    print(f"✅ PreMid/PostMid separation: {same_day_allowed} same-day allowed")
    print(f"✅ No duplicate conflicts: PASS")
    print()
    
    all_passed = (
        total_sessions == 180 and
        len(faculty_conflicts) == 0 and
        same_day_violations == 0 and
        tutorial_duration_issues == 0 and
        faculty_missing == 0 and
        same_day_allowed > 0
    )
    
    if all_passed:
        print("🎉 ALL VERIFICATIONS PASSED - NO MISTAKES FOUND!")
        print("✅ The timetable generation system is working perfectly!")
    else:
        print("❌ SOME VERIFICATIONS FAILED - MISTAKES FOUND!")
        return False
    
    return True

if __name__ == "__main__":
    success = comprehensive_verification()
    if success:
        print("\n🎯 FINAL STATUS: PERFECT - READY FOR PRODUCTION")
    else:
        print("\n❌ FINAL STATUS: ISSUES FOUND - NEEDS FIXING")


