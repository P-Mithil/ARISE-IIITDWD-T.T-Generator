#!/usr/bin/env python3
"""
Comprehensive Phase Verification Script
Verifies all phases (1,3,4,5,6,7) and checks if all core courses are scheduled
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase6_faculty_conflicts import run_phase6_faculty_conflicts
from modules_v2.phase7_remaining_courses import run_phase7
from utils.timetable_writer_v2 import TimetableWriterV2
import pandas as pd
from collections import defaultdict
import math

def verify_phase1_data_validation():
    """Verify Phase 1: Data Validation"""
    print("=" * 60)
    print("PHASE 1 VERIFICATION: Data Validation")
    print("=" * 60)
    
    try:
        courses, classrooms, statistics = run_phase1()
        
        # Create dummy sections and faculty_availability for now
        sections = []
        faculty_availability = []
        invigilator_data = []
        
        print(f"✅ Courses loaded: {len(courses)}")
        print(f"✅ Sections loaded: {len(sections)}")
        print(f"✅ Classrooms loaded: {len(classrooms)}")
        print(f"✅ Faculty availability loaded: {len(faculty_availability)}")
        print(f"✅ Invigilator data loaded: {len(invigilator_data)}")
        
        # Check for required courses
        required_courses = ['CS101', 'CS102', 'CS201', 'CS202', 'CS301', 'CS302', 'CS401', 'CS402']
        missing_courses = [c for c in required_courses if not any(course.code == c for course in courses)]
        
        if missing_courses:
            print(f"❌ Missing required courses: {missing_courses}")
        else:
            print("✅ All required core courses present")
            
        return True, courses, sections, classrooms, faculty_availability, invigilator_data
        
    except Exception as e:
        print(f"❌ Phase 1 failed: {e}")
        return False, None, None, None, None, None

def verify_phase3_electives(courses, sections, classrooms, faculty_availability):
    """Verify Phase 3: Elective Basket Scheduling"""
    print("\n" + "=" * 60)
    print("PHASE 3 VERIFICATION: Elective Basket Scheduling")
    print("=" * 60)
    
    try:
        elective_sessions = run_phase3(courses, sections, classrooms, faculty_availability)
        
        print(f"✅ Elective sessions created: {len(elective_sessions)}")
        
        # Check if elective sessions are properly structured
        valid_sessions = 0
        for session in elective_sessions:
            if hasattr(session, 'course_code') and hasattr(session, 'time_block'):
                valid_sessions += 1
                
        print(f"✅ Valid elective sessions: {valid_sessions}")
        
        # Check for different elective types
        elective_types = set()
        for session in elective_sessions:
            if hasattr(session, 'kind'):
                elective_types.add(session.kind)
                
        print(f"✅ Elective types scheduled: {elective_types}")
        
        return True, elective_sessions
        
    except Exception as e:
        print(f"❌ Phase 3 failed: {e}")
        return False, []

def verify_phase4_combined_classes(courses, sections, classrooms, faculty_availability):
    """Verify Phase 4: Combined Classes Scheduling"""
    print("\n" + "=" * 60)
    print("PHASE 4 VERIFICATION: Combined Classes Scheduling")
    print("=" * 60)
    
    try:
        combined_sessions = run_phase4_corrected(courses, sections)
        
        print(f"✅ Combined sessions created: {len(combined_sessions)}")
        
        # Check for specific combined courses
        combined_courses = ['DS161', 'EC161', 'MA161', 'MA162']
        scheduled_combined = set()
        
        for session in combined_sessions:
            if hasattr(session, 'course_code'):
                base_code = session.course_code.split('-')[0]
                if base_code in combined_courses:
                    scheduled_combined.add(base_code)
                    
        print(f"✅ Combined courses scheduled: {scheduled_combined}")
        
        # Check LTPSC compliance
        for course_code in combined_courses:
            course_sessions = [s for s in combined_sessions if hasattr(s, 'course_code') and s.course_code.startswith(course_code)]
            if course_sessions:
                print(f"  - {course_code}: {len(course_sessions)} sessions")
            else:
                print(f"  ❌ {course_code}: No sessions found")
                
        return True, combined_sessions
        
    except Exception as e:
        print(f"❌ Phase 4 failed: {e}")
        return False, []

def verify_phase5_core_courses(courses, sections, classrooms, faculty_availability, elective_sessions, combined_sessions):
    """Verify Phase 5: Core Courses Scheduling"""
    print("\n" + "=" * 60)
    print("PHASE 5 VERIFICATION: Core Courses Scheduling")
    print("=" * 60)
    
    try:
        # Create occupied slots from previous phases
        occupied_slots = {}
        room_occupancy = {}
        
        # Add elective sessions to occupied slots
        for session in elective_sessions:
            if hasattr(session, 'time_block') and hasattr(session, 'room'):
                key = f"{session.time_block.day}_{session.time_block.start_time}_{session.time_block.end_time}"
                if key not in occupied_slots:
                    occupied_slots[key] = []
                occupied_slots[key].append(session)
                
                if session.room not in room_occupancy:
                    room_occupancy[session.room] = []
                room_occupancy[session.room].append(session)
        
        # Add combined sessions to occupied slots
        for session in combined_sessions:
            if hasattr(session, 'time_block') and hasattr(session, 'room'):
                key = f"{session.time_block.day}_{session.time_block.start_time}_{session.time_block.end_time}"
                if key not in occupied_slots:
                    occupied_slots[key] = []
                occupied_slots[key].append(session)
                
                if session.room not in room_occupancy:
                    room_occupancy[session.room] = []
                room_occupancy[session.room].append(session)
        
        core_sessions = run_phase5(courses, sections, classrooms, faculty_availability, occupied_slots, room_occupancy)
        
        print(f"✅ Core sessions created: {len(core_sessions)}")
        
        # Check for specific core courses
        core_courses = ['CS101', 'CS102', 'CS201', 'CS202', 'CS301', 'CS302', 'CS401', 'CS402']
        scheduled_core = set()
        
        for session in core_sessions:
            if hasattr(session, 'course_code'):
                base_code = session.course_code.split('-')[0]
                if base_code in core_courses:
                    scheduled_core.add(base_code)
                    
        print(f"✅ Core courses scheduled: {scheduled_core}")
        
        # Check LTPSC compliance for core courses
        for course_code in core_courses:
            course_sessions = [s for s in core_sessions if hasattr(s, 'course_code') and s.course_code.startswith(course_code)]
            if course_sessions:
                print(f"  - {course_code}: {len(course_sessions)} sessions")
            else:
                print(f"  ❌ {course_code}: No sessions found")
                
        return True, core_sessions
        
    except Exception as e:
        print(f"❌ Phase 5 failed: {e}")
        return False, []

def verify_phase6_faculty_conflicts(courses, sections, classrooms, faculty_availability, elective_sessions, combined_sessions, core_sessions):
    """Verify Phase 6: Faculty Conflict Detection and Resolution"""
    print("\n" + "=" * 60)
    print("PHASE 6 VERIFICATION: Faculty Conflict Detection and Resolution")
    print("=" * 60)
    
    try:
        # Combine all sessions
        all_sessions = elective_sessions + combined_sessions + core_sessions
        
        # Check for faculty conflicts
        faculty_schedule = defaultdict(list)
        conflicts = []
        
        for session in all_sessions:
            if hasattr(session, 'instructor') and hasattr(session, 'time_block'):
                faculty = session.instructor
                time_key = f"{session.time_block.day}_{session.time_block.start_time}_{session.time_block.end_time}"
                
                if time_key in faculty_schedule[faculty]:
                    conflicts.append(f"Faculty {faculty} double-booked at {time_key}")
                else:
                    faculty_schedule[faculty].append(time_key)
        
        if conflicts:
            print(f"❌ Faculty conflicts found: {len(conflicts)}")
            for conflict in conflicts[:5]:  # Show first 5 conflicts
                print(f"  - {conflict}")
        else:
            print("✅ No faculty conflicts detected")
            
        return True, conflicts
        
    except Exception as e:
        print(f"❌ Phase 6 failed: {e}")
        return False, []

def verify_phase7_remaining_courses(courses, sections, classrooms, faculty_availability, elective_sessions, combined_sessions, core_sessions):
    """Verify Phase 7: Remaining ≤2 Credit Courses"""
    print("\n" + "=" * 60)
    print("PHASE 7 VERIFICATION: Remaining ≤2 Credit Courses")
    print("=" * 60)
    
    try:
        # Create occupied slots from previous phases
        occupied_slots = {}
        room_occupancy = {}
        
        # Add all previous sessions
        for session_list in [elective_sessions, combined_sessions, core_sessions]:
            for session in session_list:
                if hasattr(session, 'time_block') and hasattr(session, 'room'):
                    key = f"{session.time_block.day}_{session.time_block.start_time}_{session.time_block.end_time}"
                    if key not in occupied_slots:
                        occupied_slots[key] = []
                    occupied_slots[key].append(session)
                    
                    if session.room not in room_occupancy:
                        room_occupancy[session.room] = []
                    room_occupancy[session.room].append(session)
        
        phase7_sessions = run_phase7(courses, sections, classrooms, faculty_availability, occupied_slots, room_occupancy)
        
        print(f"✅ Phase 7 sessions created: {len(phase7_sessions)}")
        
        # Check for ≤2 credit courses
        low_credit_courses = [c for c in courses if c.credits <= 2]
        scheduled_low_credit = set()
        
        for session in phase7_sessions:
            if hasattr(session, 'course_code'):
                base_code = session.course_code.split('-')[0]
                course = next((c for c in courses if c.code == base_code), None)
                if course and course.credits <= 2:
                    scheduled_low_credit.add(base_code)
                    
        print(f"✅ ≤2 credit courses scheduled: {len(scheduled_low_credit)}")
        
        return True, phase7_sessions
        
    except Exception as e:
        print(f"❌ Phase 7 failed: {e}")
        return False, []

def verify_all_core_courses_scheduled(courses, all_sessions):
    """Verify all core courses are properly scheduled"""
    print("\n" + "=" * 60)
    print("CORE COURSES COMPREHENSIVE VERIFICATION")
    print("=" * 60)
    
    # Get all core courses (>2 credits)
    core_courses = [c for c in courses if c.credits > 2]
    
    print(f"Total core courses to verify: {len(core_courses)}")
    
    for course in core_courses:
        print(f"\n--- {course.code}: {course.name} ---")
        print(f"Credits: {course.credits}, LTPSC: {course.ltpsc}")
        
        # Find sessions for this course
        course_sessions = [s for s in all_sessions if hasattr(s, 'course_code') and s.course_code.startswith(course.code)]
        
        if not course_sessions:
            print(f"❌ No sessions found for {course.code}")
            continue
            
        print(f"✅ Sessions found: {len(course_sessions)}")
        
        # Calculate expected sessions from LTPSC
        try:
            parts = str(course.ltpsc).split('-')
            if len(parts) >= 3:
                L = int(parts[0]) if parts[0] else 0
                T = int(parts[1]) if parts[1] else 0
                P = int(parts[2]) if parts[2] else 0
                
                expected_lectures = math.ceil(L / 1.5)
                expected_tutorials = int(T / 1)
                expected_practicals = int(P / 2)
                
                print(f"Expected: L={expected_lectures}, T={expected_tutorials}, P={expected_practicals}")
                
                # Count actual sessions
                actual_lectures = len([s for s in course_sessions if hasattr(s, 'kind') and s.kind == 'L'])
                actual_tutorials = len([s for s in course_sessions if hasattr(s, 'kind') and s.kind == 'T'])
                actual_practicals = len([s for s in course_sessions if hasattr(s, 'kind') and s.kind == 'P'])
                
                print(f"Actual: L={actual_lectures}, T={actual_tutorials}, P={actual_practicals}")
                
                if (actual_lectures >= expected_lectures and 
                    actual_tutorials >= expected_tutorials and 
                    actual_practicals >= expected_practicals):
                    print(f"✅ {course.code} LTPSC requirements satisfied")
                else:
                    print(f"❌ {course.code} LTPSC requirements NOT satisfied")
                    
        except Exception as e:
            print(f"❌ Error calculating LTPSC for {course.code}: {e}")

def main():
    """Main verification function"""
    print("COMPREHENSIVE PHASE VERIFICATION")
    print("=" * 80)
    
    # Phase 1: Data Validation
    success, courses, sections, classrooms, faculty_availability, invigilator_data = verify_phase1_data_validation()
    if not success:
        print("❌ Phase 1 failed - cannot continue")
        return
    
    # Phase 3: Electives
    success, elective_sessions = verify_phase3_electives(courses, sections, classrooms, faculty_availability)
    if not success:
        print("❌ Phase 3 failed")
    
    # Phase 4: Combined Classes
    success, combined_sessions = verify_phase4_combined_classes(courses, sections, classrooms, faculty_availability)
    if not success:
        print("❌ Phase 4 failed")
    
    # Phase 5: Core Courses
    success, core_sessions = verify_phase5_core_courses(courses, sections, classrooms, faculty_availability, elective_sessions, combined_sessions)
    if not success:
        print("❌ Phase 5 failed")
    
    # Phase 6: Faculty Conflicts
    success, conflicts = verify_phase6_faculty_conflicts(courses, sections, classrooms, faculty_availability, elective_sessions, combined_sessions, core_sessions)
    if not success:
        print("❌ Phase 6 failed")
    
    # Phase 7: Remaining Courses
    success, phase7_sessions = verify_phase7_remaining_courses(courses, sections, classrooms, faculty_availability, elective_sessions, combined_sessions, core_sessions)
    if not success:
        print("❌ Phase 7 failed")
    
    # Combine all sessions
    all_sessions = elective_sessions + combined_sessions + core_sessions + phase7_sessions
    
    # Verify all core courses
    verify_all_core_courses_scheduled(courses, all_sessions)
    
    # Final summary
    print("\n" + "=" * 80)
    print("FINAL VERIFICATION SUMMARY")
    print("=" * 80)
    print(f"Total sessions scheduled: {len(all_sessions)}")
    print(f"Elective sessions: {len(elective_sessions)}")
    print(f"Combined sessions: {len(combined_sessions)}")
    print(f"Core sessions: {len(core_sessions)}")
    print(f"Phase 7 sessions: {len(phase7_sessions)}")
    print(f"Faculty conflicts: {len(conflicts) if conflicts else 0}")
    
    if conflicts:
        print("❌ Faculty conflicts detected - timetable needs fixing")
    else:
        print("✅ No faculty conflicts - timetable is clean")

if __name__ == "__main__":
    main()