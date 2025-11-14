"""
Phase 3: Elective Basket Scheduling
Implements elective basket scheduling with synchronized time slots within each semester,
ensuring at least 30-minute gaps between different semester baskets.
"""

import os
import sys
from datetime import time, datetime, timedelta
from typing import List, Dict, Tuple, Optional
import random

# Add the parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.data_models import Course, Section, TimeBlock, ScheduledSession, DayScheduleGrid
from utils.time_slot_logger import get_logger
from collections import defaultdict

# Dynamic elective basket slots - will be calculated based on constraints
ELECTIVE_BASKET_SLOTS = {}

def group_electives_by_semester(courses: List[Course]) -> Dict[int, List[Course]]:
    """Group electives by semester into baskets"""
    elective_baskets = {1: [], 3: [], 5: []}
    
    for course in courses:
        if course.is_elective and course.semester in [1, 3, 5]:
            elective_baskets[course.semester].append(course)
    
    return elective_baskets

def get_lunch_blocks() -> Dict[int, TimeBlock]:
    """Get lunch blocks for each semester"""
    return {
        1: TimeBlock("Monday", time(12, 30), time(13, 30)),
        3: TimeBlock("Monday", time(12, 45), time(13, 45)),
        5: TimeBlock("Monday", time(13, 0), time(14, 0)),
    }

def calculate_dynamic_elective_slots(occupied_slots: Optional[Dict[str, List[TimeBlock]]] = None) -> Dict[int, Dict[str, TimeBlock]]:
    """
    Dynamically calculate elective basket slots with:
    - Synchronization within semester
    - 30-minute minimum gaps between semesters
    - No lunch conflicts
    - Dynamic allocation based on available time slots
    """
    if occupied_slots is None:
        occupied_slots = {}
    
    slots = {}
    lunch_blocks = get_lunch_blocks()
    # ALL weekdays available - dynamically choose best 3 days
    all_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    
    # Define time windows (9:00 AM - 6:00 PM)
    start_hour, end_hour = 9, 18
    
    # Durations needed for elective sessions
    lecture_duration = 90  # 1.5 hours in minutes
    tutorial_duration = 60  # 1 hour in minutes
    
    def find_available_slot(day: str, duration_minutes: int, semester: int, 
                           used_slots: List[TimeBlock], min_gap_minutes: int = 30) -> Optional[TimeBlock]:
        """Find an available time slot on a given day"""
        current_time = time(start_hour, 0)
        
        while current_time.hour < end_hour:
            # Calculate end time
            end_dt = datetime.combine(datetime.min, current_time)
            end_dt = end_dt.replace(hour=current_time.hour, minute=current_time.minute)
            from datetime import timedelta
            end_dt += timedelta(minutes=duration_minutes)
            
            if end_dt.hour >= end_hour:
                break
            
            candidate_block = TimeBlock(day, current_time, end_dt.time())
            
            # Check lunch conflict
            if candidate_block.overlaps_with_lunch(semester):
                current_time = time(current_time.hour + 1, 0) if current_time.minute > 0 else time(current_time.hour, 30)
                continue
            
            # Check conflicts with already used slots (with buffer)
            has_conflict = False
            for used_block in used_slots:
                if used_block.day == day and candidate_block.overlaps(used_block, buffer_minutes=min_gap_minutes):
                    has_conflict = True
                    break
            
            # Check conflicts with occupied slots from previous phases
            if day in occupied_slots:
                for occupied_block in occupied_slots[day]:
                    if candidate_block.overlaps(occupied_block, buffer_minutes=15):
                        has_conflict = True
                        break
            
            if not has_conflict:
                return candidate_block
            
            # Move to next 15-minute interval
            if current_time.minute == 0:
                current_time = time(current_time.hour, 15)
            elif current_time.minute == 15:
                current_time = time(current_time.hour, 30)
            elif current_time.minute == 30:
                current_time = time(current_time.hour, 45)
            else:
                current_time = time(current_time.hour + 1, 0)
        
        return None
    
    def find_best_days_for_semester(semester: int, all_allocated_slots: List[TimeBlock], 
                                    lecture_duration: int, tutorial_duration: int) -> Tuple[List[str], TimeBlock]:
        """
        Dynamically find best 3 days for elective basket for a semester.
        Returns: (selected_days, lecture_1_slot)
        """
        # Try different day combinations to find best fit
        day_combinations = [
            ["Monday", "Wednesday", "Friday"],
            ["Tuesday", "Thursday", "Friday"],
            ["Monday", "Tuesday", "Wednesday"],
            ["Wednesday", "Thursday", "Friday"],
            ["Monday", "Thursday", "Friday"],
            ["Tuesday", "Wednesday", "Friday"],
            ["Monday", "Tuesday", "Friday"],
            ["Monday", "Wednesday", "Thursday"],
            ["Tuesday", "Wednesday", "Thursday"],
        ]
        
        # Shuffle to try different combinations
        random.shuffle(day_combinations)
        
        for days in day_combinations:
            # Try to find lecture 1 slot on first day
            lecture_1 = find_available_slot(days[0], lecture_duration, semester, all_allocated_slots)
            if not lecture_1:
                continue  # Try next combination
            
            # Try lecture 2 on second day (same time as lecture 1 for synchronization)
            lecture_2 = TimeBlock(days[1], lecture_1.start, lecture_1.end)
            if lecture_2.overlaps_with_lunch(semester):
                # Try alternative time on second day
                lecture_2 = find_available_slot(days[1], lecture_duration, semester, all_allocated_slots)
                if not lecture_2:
                    continue
            else:
                # Check if this time conflicts with allocated slots
                has_conflict = False
                for used_block in all_allocated_slots:
                    if lecture_2.overlaps(used_block, buffer_minutes=30):
                        has_conflict = True
                        break
                if has_conflict:
                    lecture_2 = find_available_slot(days[1], lecture_duration, semester, all_allocated_slots)
                    if not lecture_2:
                        continue
            
            # Try tutorial on third day (same time as lecture 1 for synchronization)
            tutorial_start = lecture_1.start
            tutorial_end = time((tutorial_start.hour * 60 + tutorial_start.minute + tutorial_duration) // 60,
                               (tutorial_start.minute + tutorial_duration) % 60)
            tutorial = TimeBlock(days[2], tutorial_start, tutorial_end)
            
            if tutorial.overlaps_with_lunch(semester):
                # Try alternative time on third day
                tutorial = find_available_slot(days[2], tutorial_duration, semester, all_allocated_slots)
                if not tutorial:
                    continue
            else:
                # Check if this time conflicts with allocated slots
                has_conflict = False
                for used_block in all_allocated_slots:
                    if tutorial.overlaps(used_block, buffer_minutes=30):
                        has_conflict = True
                        break
                if has_conflict:
                    tutorial = find_available_slot(days[2], tutorial_duration, semester, all_allocated_slots)
                    if not tutorial:
                        continue
            
            # Found valid combination!
            return days, lecture_1
        
        # If no combination works, fall back to Mon/Wed/Fri and try harder
        days = ["Monday", "Wednesday", "Friday"]
        lecture_1 = find_available_slot(days[0], lecture_duration, semester, all_allocated_slots)
        if not lecture_1:
            # Try any day for lecture 1
            for day in all_days:
                lecture_1 = find_available_slot(day, lecture_duration, semester, all_allocated_slots)
                if lecture_1:
                    days = [day]  # Start with this day
                    break
            if not lecture_1:
                raise ValueError(f"Cannot find any available slot for Semester {semester} Lecture 1")
        
        return days, lecture_1
    
    # Track all allocated slots across semesters
    all_allocated_slots = []
    
    # Allocate slots for each semester sequentially
    for semester in [1, 3, 5]:
        semester_slots = {}
        
        # Dynamically find best 3 days for this semester
        selected_days, lecture_1 = find_best_days_for_semester(semester, all_allocated_slots, 
                                                               lecture_duration, tutorial_duration)
        
        semester_slots['lecture_1'] = lecture_1
        all_allocated_slots.append(lecture_1)
        
        # Find lecture 2 slot on second day - synchronized with lecture 1 time
        lecture_2 = TimeBlock(selected_days[1], lecture_1.start, lecture_1.end)
        
        # Validate lecture 2
        if lecture_2.overlaps_with_lunch(semester):
            # Try to find alternative on second day
            lecture_2 = find_available_slot(selected_days[1], lecture_duration, semester, all_allocated_slots)
            if not lecture_2:
                raise ValueError(f"Cannot find available slot for Semester {semester} Lecture 2 on {selected_days[1]}")
        else:
            # Check conflicts with allocated slots
            has_conflict = False
            for used_block in all_allocated_slots:
                if lecture_2.overlaps(used_block, buffer_minutes=30):
                    has_conflict = True
                    break
            if has_conflict:
                lecture_2 = find_available_slot(selected_days[1], lecture_duration, semester, all_allocated_slots)
                if not lecture_2:
                    raise ValueError(f"Cannot find available slot for Semester {semester} Lecture 2 on {selected_days[1]}")
        
        semester_slots['lecture_2'] = lecture_2
        all_allocated_slots.append(lecture_2)
        
        # Find tutorial slot on third day - synchronized with lecture time
        tutorial_start = lecture_1.start
        tutorial_end = time((tutorial_start.hour * 60 + tutorial_start.minute + tutorial_duration) // 60,
                           (tutorial_start.minute + tutorial_duration) % 60)
        tutorial = TimeBlock(selected_days[2], tutorial_start, tutorial_end)
        
        # Validate tutorial
        if tutorial.overlaps_with_lunch(semester):
            # Try to find alternative on third day
            tutorial = find_available_slot(selected_days[2], tutorial_duration, semester, all_allocated_slots)
            if not tutorial:
                raise ValueError(f"Cannot find available slot for Semester {semester} Tutorial on {selected_days[2]}")
        else:
            # Check conflicts with allocated slots
            has_conflict = False
            for used_block in all_allocated_slots:
                if tutorial.overlaps(used_block, buffer_minutes=30):
                    has_conflict = True
                    break
            if has_conflict:
                tutorial = find_available_slot(selected_days[2], tutorial_duration, semester, all_allocated_slots)
                if not tutorial:
                    raise ValueError(f"Cannot find available slot for Semester {semester} Tutorial on {selected_days[2]}")
        
        semester_slots['tutorial'] = tutorial
        all_allocated_slots.append(tutorial)
        
        slots[semester] = semester_slots
        
        print(f"Semester {semester} elective slots allocated dynamically:")
        print(f"  Days: {selected_days[0]}, {selected_days[1]}, {selected_days[2]}")
        print(f"  Lecture 1: {semester_slots['lecture_1']}")
        print(f"  Lecture 2: {semester_slots['lecture_2']}")
        print(f"  Tutorial: {semester_slots['tutorial']}")
    
    return slots

def validate_elective_basket_slots() -> bool:
    """Validate that elective baskets don't overlap and have proper gaps"""
    if not ELECTIVE_BASKET_SLOTS:
        return False
    
    all_slots = []
    lunch_blocks = get_lunch_blocks()
    
    for sem, slots in ELECTIVE_BASKET_SLOTS.items():
        for slot_type, time_block in slots.items():
            # Check lunch conflicts
            if time_block.overlaps_with_lunch(sem):
                print(f"ERROR: Sem {sem} {slot_type} overlaps with lunch")
                return False
            
            # Check overlaps with other baskets (30-minute buffer)
            for existing_slot in all_slots:
                if time_block.overlaps(existing_slot, buffer_minutes=30):
                    print(f"ERROR: Sem {sem} {slot_type} overlaps with another basket (30-min gap required)")
                    return False
            
            all_slots.append(time_block)
    
    return True

def create_elective_basket_sessions(semester: int, sections: List[Section]) -> List[ScheduledSession]:
    """Create elective basket sessions for all sections in a semester"""
    sessions = []
    basket_slots = ELECTIVE_BASKET_SLOTS[semester]
    
    # Filter sections for this semester
    semester_sections = [s for s in sections if s.semester == semester]
    
    # Distribute rooms across multiple classrooms to avoid conflicts
    # Available rooms: C002, C003, C101, C102, C201, C202, C203, C204, C205, C301, C302, C303, C304, C401, C402, C403, C404, C405
    available_rooms = ["C002", "C003", "C101", "C102", "C201", "C202", "C203", "C204", "C205", 
                       "C301", "C302", "C303", "C304", "C401", "C402", "C403", "C404", "C405"]
    
    # Assign different rooms to different sections to avoid conflicts
    room_index = 0
    
    for section in semester_sections:
        # CRITICAL: Create independent TimeBlock copies for each session to prevent shared reference issues
        # Lecture 1
        lecture_1_block = TimeBlock(
            basket_slots['lecture_1'].day,
            basket_slots['lecture_1'].start,
            basket_slots['lecture_1'].end
        )
        # Assign room to this section (distribute across available rooms)
        assigned_room = available_rooms[room_index % len(available_rooms)]
        room_index += 1
        
        sessions.append(ScheduledSession(
            course_code=f"ELECTIVE_BASKET_{semester}",
            section=section.label,
            kind="L",  # Mark as Lecture for proper counting
            block=lecture_1_block,
            room=assigned_room,  # Distribute rooms to avoid conflicts
            period="PRE"  # Will be updated for both periods
        ))
        
        # Lecture 2
        lecture_2_block = TimeBlock(
            basket_slots['lecture_2'].day,
            basket_slots['lecture_2'].start,
            basket_slots['lecture_2'].end
        )
        sessions.append(ScheduledSession(
            course_code=f"ELECTIVE_BASKET_{semester}",
            section=section.label,
            kind="L",  # Mark as Lecture for proper counting
            block=lecture_2_block,
            room=assigned_room,  # Same room for same section
            period="PRE"
        ))
        
        # Tutorial
        tutorial_block = TimeBlock(
            basket_slots['tutorial'].day,
            basket_slots['tutorial'].start,
            basket_slots['tutorial'].end
        )
        sessions.append(ScheduledSession(
            course_code=f"ELECTIVE_BASKET_{semester}",
            section=section.label,
            kind="T",  # Mark as Tutorial for proper counting
            block=tutorial_block,
            room=assigned_room,  # Same room for same section
            period="PRE"
        ))
    
    return sessions

def apply_elective_baskets_to_all_periods(sections: List[Section]) -> List[ScheduledSession]:
    """Apply elective basket slots to both PreMid and PostMid periods"""
    all_sessions = []
    
    for period in ["PRE", "POST"]:
        for semester in [1, 3, 5]:
            sessions = create_elective_basket_sessions(semester, sections)
            # Update period for all sessions
            for session in sessions:
                session.period = period
            all_sessions.extend(sessions)
    
    return all_sessions

def get_elective_basket_sessions_for_section(section: Section, period: str) -> List[ScheduledSession]:
    """Get elective basket sessions for a specific section and period"""
    sessions = []
    semester = section.semester
    
    if semester not in ELECTIVE_BASKET_SLOTS:
        return sessions
    
    basket_slots = ELECTIVE_BASKET_SLOTS[semester]
    
    # Distribute rooms across multiple classrooms to avoid conflicts
    available_rooms = ["C002", "C003", "C101", "C102", "C201", "C202", "C203", "C204", "C205", 
                       "C301", "C302", "C303", "C304", "C401", "C402", "C403", "C404", "C405"]
    # Use section name hash to consistently assign same room to same section
    section_hash = hash(section.label) % len(available_rooms)
    assigned_room = available_rooms[section_hash]
    
    # CRITICAL: Create independent TimeBlock copies for each session
    # Lecture 1
    lecture_1_block = TimeBlock(
        basket_slots['lecture_1'].day,
        basket_slots['lecture_1'].start,
        basket_slots['lecture_1'].end
    )
    sessions.append(ScheduledSession(
        course_code=f"ELECTIVE_BASKET_{semester}",
        section=section.label,
        kind="L",  # Mark as Lecture for proper counting
        block=lecture_1_block,
        room=assigned_room,  # Distribute rooms to avoid conflicts
        period=period
    ))
    
    # Lecture 2
    lecture_2_block = TimeBlock(
        basket_slots['lecture_2'].day,
        basket_slots['lecture_2'].start,
        basket_slots['lecture_2'].end
    )
    sessions.append(ScheduledSession(
        course_code=f"ELECTIVE_BASKET_{semester}",
        section=section.label,
        kind="L",  # Mark as Lecture for proper counting
        block=lecture_2_block,
        room=assigned_room,  # Same room for same section
        period=period
    ))
    
    # Tutorial
    tutorial_block = TimeBlock(
        basket_slots['tutorial'].day,
        basket_slots['tutorial'].start,
        basket_slots['tutorial'].end
    )
    sessions.append(ScheduledSession(
        course_code=f"ELECTIVE_BASKET_{semester}",
        section=section.label,
        kind="T",  # Mark as Tutorial for proper counting
        block=tutorial_block,
        room=assigned_room,  # Same room for same section
        period=period
    ))
    
    return sessions

def add_elective_baskets_to_schedule_grid(grid: DayScheduleGrid, section: Section, period: str):
    """Add elective basket sessions to a schedule grid"""
    sessions = get_elective_basket_sessions_for_section(section, period)
    
    for session in sessions:
        if session.block.day == grid.day:
            grid.add_session(session.block, f"ELECTIVE BASKET {grid.semester}")

def print_elective_basket_summary(elective_baskets: Dict[int, List[Course]]):
    """Print summary of elective baskets"""
    print("\n=== ELECTIVE BASKET SUMMARY ===")
    
    for semester, electives in elective_baskets.items():
        print(f"\nSemester {semester} Elective Basket {semester}:")
        print(f"  Total electives: {len(electives)}")
        for elective in electives:
            print(f"    - {elective.code}: {elective.name} ({elective.credits} credits)")
        
        # Show assigned time slots
        slots = ELECTIVE_BASKET_SLOTS[semester]
        print(f"  Assigned time slots:")
        print(f"    - Lecture 1: {slots['lecture_1']}")
        print(f"    - Lecture 2: {slots['lecture_2']}")
        print(f"    - Tutorial: {slots['tutorial']}")

def run_phase3(courses: List[Course], sections: List[Section], 
               occupied_slots: Optional[Dict[str, List[TimeBlock]]] = None) -> Tuple[Dict[int, List[Course]], List[ScheduledSession]]:
    """Run Phase 3: Elective Basket Scheduling (Dynamic)"""
    print("=== PHASE 3: ELECTIVE BASKET SCHEDULING (DYNAMIC) ===")
    
    if occupied_slots is None:
        occupied_slots = {}
    
    # Step 1: Calculate dynamic time slots
    print("Step 1: Calculating dynamic elective basket time slots...")
    global ELECTIVE_BASKET_SLOTS
    try:
        ELECTIVE_BASKET_SLOTS = calculate_dynamic_elective_slots(occupied_slots)
        print("Dynamic slots calculated successfully")
        for sem, slots in ELECTIVE_BASKET_SLOTS.items():
            print(f"  Semester {sem}:")
            print(f"    Lecture 1: {slots['lecture_1']}")
            print(f"    Lecture 2: {slots['lecture_2']}")
            print(f"    Tutorial: {slots['tutorial']}")
    except Exception as e:
        print(f"ERROR: Failed to calculate dynamic slots: {e}")
        return {}, []
    
    # Step 2: Group electives by semester
    print("\nStep 2: Grouping electives by semester...")
    elective_baskets = group_electives_by_semester(courses)
    
    # Print summary
    print_elective_basket_summary(elective_baskets)
    
    # Step 3: Validate time slots
    print("\nStep 3: Validating elective basket time slots...")
    if validate_elective_basket_slots():
        print("PASS: All elective basket slots are valid (no overlaps, proper gaps)")
    else:
        print("FAIL: Elective basket slots have conflicts")
        return elective_baskets, []
    
    # Step 4: Create sessions for all sections and periods
    print("\nStep 4: Creating elective basket sessions...")
    all_sessions = apply_elective_baskets_to_all_periods(sections)
    
    # Log time slots
    logger = get_logger()
    for session in all_sessions:
        logger.log_session("Phase 3", session)
    
    print(f"Created {len(all_sessions)} elective basket sessions")
    print(f"  - {len([s for s in all_sessions if s.period == 'PRE'])} PreMid sessions")
    print(f"  - {len([s for s in all_sessions if s.period == 'POST'])} PostMid sessions")
    
    # Step 5: Verify synchronization within semesters (group by period and session type)
    print("\nStep 5: Verifying synchronization within semesters...")
    sync_issues = []
    for semester in [1, 3, 5]:
        # Group by period and session type (lecture_1, lecture_2, tutorial)
        by_period_type = defaultdict(list)
        for session in all_sessions:
            if session.course_code == f"ELECTIVE_BASKET_{semester}":
                # Determine session type based on day and time - DYNAMIC
                period = getattr(session, 'period', 'PRE')
                # Map to session type based on dynamically allocated semester slots
                slots = ELECTIVE_BASKET_SLOTS.get(semester, {})
                
                # Match session to slot type dynamically
                session_type = "unknown"
                if 'lecture_1' in slots and session.block.day == slots['lecture_1'].day:
                    if (session.block.start == slots['lecture_1'].start and 
                        session.block.end == slots['lecture_1'].end):
                        session_type = "lecture_1"
                elif 'lecture_2' in slots and session.block.day == slots['lecture_2'].day:
                    if (session.block.start == slots['lecture_2'].start and 
                        session.block.end == slots['lecture_2'].end):
                        session_type = "lecture_2"
                elif 'tutorial' in slots and session.block.day == slots['tutorial'].day:
                    if (session.block.start == slots['tutorial'].start and 
                        session.block.end == slots['tutorial'].end):
                        session_type = "tutorial"
                
                key = (period, session_type)
                by_period_type[key].append(session)
        
        # Check synchronization within each period and session type
        for (period, session_type), sessions in by_period_type.items():
            if len(sessions) == 0:
                continue
            
            # Get all unique time blocks for this group
            unique_blocks = set()
            section_blocks = {}
            for session in sessions:
                block_key = (session.block.day, session.block.start, session.block.end)
                unique_blocks.add(block_key)
                section_blocks[session.section] = block_key
            
            # DEBUG: Log TimeBlock assignments for Semester 1
            if semester == 1:
                print(f"  DEBUG Sem1 {period} {session_type}: {len(sessions)} sessions")
                for section, block_key in sorted(section_blocks.items()):
                    day, start, end = block_key
                    print(f"    {section}: {day} {start}-{end}")
            
            # Check if all sections have identical time slots
            if len(unique_blocks) > 1:
                sync_issues.append(f"Sem {semester} {period} {session_type}: {len(unique_blocks)} different time slots")
                print(f"  ERROR: Sem {semester} {period} {session_type} - NOT synchronized!")
                print(f"    Found {len(unique_blocks)} different time slots:")
                for block_key in unique_blocks:
                    day, start, end = block_key
                    sections_with_this_time = [s for s, b in section_blocks.items() if b == block_key]
                    print(f"      {day} {start}-{end}: {sections_with_this_time}")
            else:
                if semester == 1:
                    print(f"  [OK] Sem {semester} {period} {session_type} - All {len(sessions)} sections synchronized")
        
        if sync_issues:
            print(f"  WARNING: Sem {semester} has {len(sync_issues)} synchronization issues")
        else:
            print(f"  [OK] Sem {semester} elective basket fully synchronized")
    
    # Step 6: Verify elective sessions have rooms assigned
    print("\nStep 6: Verifying room assignments...")
    sessions_without_rooms = [s for s in all_sessions if not s.room]
    if sessions_without_rooms:
        print(f"  WARNING: {len(sessions_without_rooms)} elective sessions without rooms")
        # Distribute rooms to sessions without rooms
        available_rooms = ["C002", "C003", "C101", "C102", "C201", "C202", "C203", "C204", "C205", 
                           "C301", "C302", "C303", "C304", "C401", "C402", "C403", "C404", "C405"]
        for idx, session in enumerate(sessions_without_rooms):
            session.room = available_rooms[idx % len(available_rooms)]
        print(f"  Fixed: Assigned rooms to all sessions without rooms (distributed across {len(available_rooms)} rooms)")
    else:
        print(f"  [OK] All {len(all_sessions)} elective sessions have rooms assigned")
    
    # Step 7: Print time slot logging summary
    print("\nStep 7: Time slot logging summary...")
    logger = get_logger()
    phase3_entries = logger.get_entries_by_phase("Phase 3")
    if phase3_entries:
        phase3_summary = logger.get_phase_summary("Phase 3")
        print(f"Phase 3 logged {phase3_summary['total_slots']} time slots")
        print(f"  - Unique courses: {phase3_summary['unique_courses']}")
        print(f"  - Unique sections: {phase3_summary['unique_sections']}")
        print(f"  - By day: {phase3_summary['by_day']}")
        print(f"  - By session type: {phase3_summary['by_session_type']}")
    
    print("\nPhase 3 completed successfully!")
    return elective_baskets, all_sessions

if __name__ == "__main__":
    # Test with sample data
    from modules_v2.phase1_data_validation_v2 import run_phase1
    
    print("Testing Phase 3 with sample data...")
    courses, classrooms, statistics = run_phase1()
    
    # Create sample sections
    sections = [
        Section("CSE", 1, "A", 1, 30),
        Section("CSE", 1, "B", 1, 30),
        Section("DSAI", 2, "A", 1, 30),
        Section("ECE", 2, "A", 1, 30),
        Section("CSE", 1, "A", 3, 30),
        Section("CSE", 1, "B", 3, 30),
        Section("DSAI", 2, "A", 3, 30),
        Section("ECE", 2, "A", 3, 30),
        Section("CSE", 1, "A", 5, 30),
        Section("CSE", 1, "B", 5, 30),
        Section("DSAI", 2, "A", 5, 30),
        Section("ECE", 2, "A", 5, 30),
    ]
    
    elective_baskets, sessions = run_phase3(courses, sections)
    print(f"\nGenerated {len(sessions)} elective basket sessions")
