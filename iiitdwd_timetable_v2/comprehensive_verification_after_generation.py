"""
Comprehensive verification after timetable generation
Verifies all phase rules, break logic, and no clashes
"""

import sys
import os
from datetime import time
from collections import defaultdict

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.data_models import TimeBlock
from utils.time_slot_logger import get_logger

def verify_all_phases():
    """Verify all phases after generation"""
    print("=" * 80)
    print("COMPREHENSIVE VERIFICATION AFTER GENERATION")
    print("=" * 80)
    
    logger = get_logger()
    
    # Get all logged sessions by phase
    phase3_entries = logger.get_entries_by_phase("Phase 3")
    phase4_entries = logger.get_entries_by_phase("Phase 4")
    phase5_entries = logger.get_entries_by_phase("Phase 5")
    phase7_entries = logger.get_entries_by_phase("Phase 7")
    
    all_errors = []
    all_warnings = []
    
    # Verify Phase 3 Rules
    print("\n" + "=" * 80)
    print("VERIFYING PHASE 3 RULES (Elective Baskets)")
    print("=" * 80)
    
    # Rule 1: Synchronization within semester
    by_semester_period_type = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for entry in phase3_entries:
        semester = int(entry.section.split('-')[1].replace('Sem', ''))
        period = entry.period or 'PRE'
        # Determine session type
        if entry.day == "Monday":
            session_type = "lecture_1"
        elif entry.day == "Wednesday":
            session_type = "lecture_2"
        elif entry.day == "Friday":
            session_type = "tutorial"
        else:
            session_type = "unknown"
        
        key = (entry.start_time, entry.end_time)
        by_semester_period_type[semester][period][session_type].append((entry, key))
    
    for semester, periods in by_semester_period_type.items():
        for period, types in periods.items():
            for session_type, entries in types.items():
                if len(entries) > 1:
                    # Check all have same time
                    first_time = entries[0][1]
                    all_same = all(e[1] == first_time for e in entries)
                    if not all_same:
                        all_errors.append(f"Phase 3: Sem {semester} {period} {session_type} not synchronized")
                    else:
                        print(f"✅ Phase 3: Sem {semester} {period} {session_type} synchronized ({len(entries)} sections)")
    
    # Rule 2: 30-minute gaps between semesters
    all_elective_slots = []
    for entry in phase3_entries:
        all_elective_slots.append((entry.day, entry.start_time, entry.end_time))
    
    for i, (day1, start1, end1) in enumerate(all_elective_slots):
        for j, (day2, start2, end2) in enumerate(all_elective_slots[i+1:], i+1):
            if day1 == day2:
                gap = abs((end1.hour * 60 + end1.minute) - (start2.hour * 60 + start2.minute))
                if gap < 30 and not (end1 <= start2 or end2 <= start1):
                    all_warnings.append(f"Phase 3: Gap < 30 min between slots on {day1}: {start1}-{end1} and {start2}-{end2}")
    
    # Rule 3: No lunch conflicts
    lunch_blocks = {
        1: TimeBlock("Monday", time(12, 30), time(13, 30)),
        3: TimeBlock("Monday", time(12, 45), time(13, 45)),
        5: TimeBlock("Monday", time(13, 0), time(14, 0))
    }
    
    for entry in phase3_entries:
        semester = int(entry.section.split('-')[1].replace('Sem', ''))
        lunch = lunch_blocks.get(semester)
        if lunch:
            entry_block = TimeBlock(entry.day, entry.start_time, entry.end_time)
            if entry_block.overlaps(lunch):
                all_errors.append(f"Phase 3: {entry.course_code} overlaps with lunch: {entry.day} {entry.start_time}-{entry.end_time}")
    
    print(f"Phase 3: {len(phase3_entries)} sessions verified")
    
    # Verify Phase 4 Rules
    print("\n" + "=" * 80)
    print("VERIFYING PHASE 4 RULES (Combined Classes)")
    print("=" * 80)
    
    # Rule 1: One session per day per course
    by_course_day = defaultdict(list)
    for entry in phase4_entries:
        key = (entry.course_code, entry.day)
        by_course_day[key].append(entry)
    
    for (course_code, day), entries in by_course_day.items():
        if len(entries) > 1:
            # Check if they're different sections (allowed)
            sections = set(e.section for e in entries)
            if len(sections) == 1:
                all_errors.append(f"Phase 4: {course_code} has {len(entries)} sessions on {day} for same section")
            else:
                print(f"✅ Phase 4: {course_code} on {day} - {len(entries)} sessions for {len(sections)} sections (OK)")
    
    # Rule 2: No lunch conflicts
    for entry in phase4_entries:
        semester = int(entry.section.split('-')[1].replace('Sem', ''))
        lunch = lunch_blocks.get(semester)
        if lunch:
            entry_block = TimeBlock(entry.day, entry.start_time, entry.end_time)
            if entry_block.overlaps(lunch):
                all_errors.append(f"Phase 4: {entry.course_code} overlaps with lunch: {entry.day} {entry.start_time}-{entry.end_time}")
    
    # Rule 3: C004 room conflicts
    c004_entries = [e for e in phase4_entries if e.room == 'C004']
    by_day = defaultdict(list)
    for entry in c004_entries:
        by_day[entry.day].append((entry.start_time, entry.end_time))
    
    for day, slots in by_day.items():
        for i, (start1, end1) in enumerate(slots):
            for j, (start2, end2) in enumerate(slots[i+1:], i+1):
                block1 = TimeBlock(day, start1, end1)
                block2 = TimeBlock(day, start2, end2)
                if block1.overlaps(block2):
                    all_errors.append(f"Phase 4: C004 room conflict on {day}: {start1}-{end1} overlaps {start2}-{end2}")
    
    print(f"Phase 4: {len(phase4_entries)} sessions verified")
    
    # Verify Phase 5 Rules
    print("\n" + "=" * 80)
    print("VERIFYING PHASE 5 RULES (Core Courses)")
    print("=" * 80)
    
    # Rule 1: One session per day per course per section
    by_course_section_day = defaultdict(list)
    for entry in phase5_entries:
        key = (entry.course_code, entry.section, entry.day, entry.period)
        by_course_section_day[key].append(entry)
    
    for (course_code, section, day, period), entries in by_course_section_day.items():
        if len(entries) > 1:
            all_errors.append(f"Phase 5: {course_code} in {section} {period} has {len(entries)} sessions on {day}")
        else:
            print(f"✅ Phase 5: {course_code} in {section} {period} on {day} - 1 session (OK)")
    
    # Rule 2: No lunch conflicts
    for entry in phase5_entries:
        semester = int(entry.section.split('-')[1].replace('Sem', ''))
        lunch = lunch_blocks.get(semester)
        if lunch:
            entry_block = TimeBlock(entry.day, entry.start_time, entry.end_time)
            if entry_block.overlaps(lunch):
                all_errors.append(f"Phase 5: {entry.course_code} overlaps with lunch: {entry.day} {entry.start_time}-{entry.end_time}")
    
    # Rule 3: Faculty conflicts (should be resolved)
    by_faculty_time = defaultdict(list)
    for entry in phase5_entries:
        if entry.faculty:
            key = (entry.faculty, entry.day, entry.start_time, entry.end_time, entry.period)
            by_faculty_time[key].append(entry)
    
    for (faculty, day, start, end, period), entries in by_faculty_time.items():
        if len(entries) > 1:
            sections = set(e.section for e in entries)
            if len(sections) == 1:
                all_errors.append(f"Phase 5: Faculty {faculty} has conflict at {day} {start}-{end} {period}: {len(entries)} sessions in same section")
            else:
                print(f"⚠️  Phase 5: Faculty {faculty} at {day} {start}-{end} {period} - {len(entries)} sessions in {len(sections)} sections (might be OK if different periods)")
    
    print(f"Phase 5: {len(phase5_entries)} sessions verified")
    
    # Verify Phase 7 Rules (if exists)
    if phase7_entries:
        print("\n" + "=" * 80)
        print("VERIFYING PHASE 7 RULES (Remaining Courses)")
        print("=" * 80)
        
        # Rule 1: One session per day per course
        by_course_section_day = defaultdict(list)
        for entry in phase7_entries:
            key = (entry.course_code, entry.section, entry.day, entry.period)
            by_course_section_day[key].append(entry)
        
        for (course_code, section, day, period), entries in by_course_section_day.items():
            if len(entries) > 1:
                all_errors.append(f"Phase 7: {course_code} in {section} {period} has {len(entries)} sessions on {day}")
        
        # Rule 2: No lunch conflicts
        for entry in phase7_entries:
            semester = int(entry.section.split('-')[1].replace('Sem', ''))
            lunch = lunch_blocks.get(semester)
            if lunch:
                entry_block = TimeBlock(entry.day, entry.start_time, entry.end_time)
                if entry_block.overlaps(lunch):
                    all_errors.append(f"Phase 7: {entry.course_code} overlaps with lunch: {entry.day} {entry.start_time}-{entry.end_time}")
        
        print(f"Phase 7: {len(phase7_entries)} sessions verified")
    
    # Verify no clashes between phases
    print("\n" + "=" * 80)
    print("VERIFYING NO CLASHES BETWEEN PHASES")
    print("=" * 80)
    
    all_entries = phase3_entries + phase4_entries + phase5_entries + phase7_entries
    
    # Check for overlapping sessions in same section
    by_section_day = defaultdict(list)
    for entry in all_entries:
        key = (entry.section, entry.day, entry.period)
        by_section_day[key].append(entry)
    
    clashes = 0
    for (section, day, period), entries in by_section_day.items():
        for i, entry1 in enumerate(entries):
            for entry2 in entries[i+1:]:
                block1 = TimeBlock(entry1.day, entry1.start_time, entry1.end_time)
                block2 = TimeBlock(entry2.day, entry2.start_time, entry2.end_time)
                if block1.overlaps(block2):
                    clashes += 1
                    all_errors.append(f"CLASH: {entry1.course_code} ({entry1.phase}) and {entry2.course_code} ({entry2.phase}) overlap in {section} {day} {period}: {entry1.start_time}-{entry1.end_time} vs {entry2.start_time}-{entry2.end_time}")
    
    if clashes == 0:
        print("✅ No clashes found between phases")
    else:
        print(f"❌ Found {clashes} clashes between phases")
    
    # Print summary
    print("\n" + "=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)
    
    if all_errors:
        print(f"❌ ERRORS: {len(all_errors)}")
        for error in all_errors[:20]:  # Show first 20
            print(f"  - {error}")
        if len(all_errors) > 20:
            print(f"  ... and {len(all_errors) - 20} more errors")
    else:
        print("✅ NO ERRORS: All rules followed correctly!")
    
    if all_warnings:
        print(f"\n⚠️  WARNINGS: {len(all_warnings)}")
        for warning in all_warnings[:10]:  # Show first 10
            print(f"  - {warning}")
        if len(all_warnings) > 10:
            print(f"  ... and {len(all_warnings) - 10} more warnings")
    
    return len(all_errors) == 0

if __name__ == "__main__":
    # This needs to be run after generation
    # The logger should have entries from the generation
    success = verify_all_phases()
    sys.exit(0 if success else 1)



