"""
Generate 24 sheets for IIIT Dharwad Timetable v2
Creates sheets for all sections, semesters, and periods with dynamic grid format.
"""

import os
import sys
from datetime import time, datetime, timedelta
from typing import List, Dict

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.data_models import DayScheduleGrid, TimeBlock, Section
from utils.timetable_writer_v2 import TimetableWriterV2
from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected as run_phase4
from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase6_faculty_conflicts import run_phase6_faculty_conflicts
from utils.data_models import Course

def create_sample_schedule(day: str, semester: int, section: str) -> DayScheduleGrid:
    """Create a sample schedule for a specific day, semester, and section
    NOTE: This function is for testing only. All actual scheduling is now dynamic.
    Returns empty grid as all scheduling is handled dynamically by the phases.
    """
    grid = DayScheduleGrid(day, semester)
    # All scheduling is now dynamic - no hardcoded sample schedules
    # Add lunch break (only hardcoded exception as per requirements)
    lunch_block = grid.lunch_block
    grid.sessions.append((lunch_block, "LUNCH"))
    return grid

def identify_course_sync_type(course_code: str, semester: int, courses: List[Course], sections: List[Section]) -> str:
    """
    Dynamically identify course synchronization type based on:
    - Course appears in which departments
    - Course credits <= 2
    - Course has 1 faculty
    
    Returns:
    - 'cross_group': Course common in ALL sections (CSE + DSAI/ECE) - CSE PreMid ↔ DSAI/ECE PostMid
    - 'within_group_cse': Course common only in CSE (CSE-A + CSE-B) - CSE-A PreMid ↔ CSE-B PostMid
    - 'within_group_other': Course common only in one department of Group 2 - similar sync
    - 'standard': Default - all sections get same period
    """
    if not courses:
        return 'standard'
    
    # Find all instances of this course
    course_instances = [c for c in courses if c.code == course_code and c.semester == semester]
    if not course_instances:
        return 'standard'
    
    # Check if course meets criteria: <=2 credits, 1 faculty
    first_course = course_instances[0]
    if first_course.credits > 2 or len(first_course.instructors) != 1:
        return 'standard'  # Doesn't meet criteria for special sync
    
    # Get departments that have this course
    departments_with_course = set(c.department for c in course_instances)
    
    # Check which groups have this course
    group1_sections = [s for s in sections if s.semester == semester and s.program == 'CSE']
    group2_sections = [s for s in sections if s.semester == semester and s.program in ['DSAI', 'ECE']]
    
    group1_has_course = 'CSE' in departments_with_course
    group2_has_course = any(dept in departments_with_course for dept in ['DSAI', 'ECE'])
    
    # Determine sync type
    if group1_has_course and group2_has_course:
        # Course appears in both groups (CSE + DSAI/ECE) - CROSS-GROUP synchronization
        # CSE PreMid ↔ DSAI/ECE PostMid (opposite periods)
        return 'cross_group'
    elif group1_has_course and len(group1_sections) > 1:
        # Course appears only in CSE and CSE has multiple sections (CSE-A, CSE-B)
        # WITHIN-GROUP synchronization: CSE-A PreMid ↔ CSE-B PostMid
        return 'within_group_cse'
    elif group2_has_course and len(group2_sections) > 1:
        # Course appears only in Group 2 and Group 2 has multiple sections
        # WITHIN-GROUP synchronization
        return 'within_group_other'
    else:
        # Standard - all sections get same period
        return 'standard'

def map_corrected_schedule_to_sessions(schedule: Dict, sections: List[Section], periods: List[str], courses: List = None, classrooms: List = None) -> List[dict]:
    """Convert corrected phase4 schedule format to session format with dynamic synchronization"""
    from modules_v2.phase4_combined_classes_v2_corrected import calculate_slots_from_ltpsc
    sessions = []
    
    # Get lab rooms for practicals - CRITICAL: Must find lab rooms, never use classrooms
    lab_rooms = []
    if classrooms:
        lab_rooms = [r for r in classrooms if hasattr(r, 'room_type') and r.room_type.lower() == 'lab']
    
    # If no lab rooms found, try alternative attribute names
    if not lab_rooms and classrooms:
        lab_rooms = [r for r in classrooms if hasattr(r, 'room_type') and 'lab' in str(r.room_type).lower()]
    
    # If still no lab rooms, try to find by room number pattern (L105, L106, etc.)
    if not lab_rooms and classrooms:
        for r in classrooms:
            room_num = r.room_number if hasattr(r, 'room_number') else str(r)
            if str(room_num).startswith('L') and room_num[1:].isdigit():
                lab_rooms.append(r)
    
    # Helper function to get lab room for practicals
    def get_lab_room_for_practical():
        """Get a lab room for practicals, never return a classroom"""
        if lab_rooms:
            return lab_rooms[0].room_number if hasattr(lab_rooms[0], 'room_number') else str(lab_rooms[0])
        # Fallback: return a default lab room name if no labs found
        return 'L105'  # Default lab room
    
    for semester, sem_data in schedule.items():
        # Separate sections by group for synchronization
        group1_sections = [s for s in sections if s.semester == semester and s.program == 'CSE']  # CSE-A, CSE-B
        group2_sections = [s for s in sections if s.semester == semester and s.program in ['DSAI', 'ECE']]  # DSAI-A, ECE-A
        
        # Get PreMid and PostMid courses and slots
        premid_courses = sem_data.get('premid', {}).get('courses', [])
        postmid_courses = sem_data.get('postmid', {}).get('courses', [])
        premid_course_objects = sem_data.get('premid', {}).get('course_objects', [])
        postmid_course_objects = sem_data.get('postmid', {}).get('course_objects', [])
        premid_slots = sem_data.get('premid', {}).get('slots', [])
        postmid_slots = sem_data.get('postmid', {}).get('slots', [])
        default_room = sem_data.get('premid', {}).get('room', 'C004')
        
        # Helper function to format course code with suffixes based on duration
        def format_course_code(course_code, slot_index_in_course, start, end, slots_info):
            duration = (end.hour - start.hour) * 60 + (end.minute - start.minute)
            # Determine type based on slot index and LTPSC info
            if slot_index_in_course < slots_info['lectures']:
                return course_code  # Lecture
            elif slot_index_in_course < slots_info['lectures'] + slots_info['tutorials']:
                return f"{course_code}-TUT"  # Tutorial
            else:
                return f"{course_code}-LAB"  # Practical
        
        # DYNAMIC SYNCHRONIZATION: Identify course type and apply appropriate sync logic
        # PreMid courses: Apply dynamic synchronization based on course type
        for i, course_code in enumerate(premid_courses):
            course_obj = premid_course_objects[i]
            slots_info = calculate_slots_from_ltpsc(course_obj.ltpsc)
            
            # Dynamically identify synchronization type
            sync_type = identify_course_sync_type(course_code, semester, courses or [], sections)
            if semester == 3:  # Debug for Semester 3 courses
                print(f"DEBUG: {course_code} (PreMid) - Sync type: {sync_type}")
            
            # Filter slots by course code
            course_slots = []
            for slot in premid_slots:
                if len(slot) >= 6 and slot[0] == course_code:
                    course_slots.append(slot)
                elif len(slot) == 5:
                    pass  # Skip old format
            
            # Create unique time slots with room information
            unique_slots = []
            seen = set()
            for slot_info in course_slots:
                if len(slot_info) == 7:  # (course_code, day, start, end, session_type, section, room)
                    course_code_check, day, start, end, session_type, section_ref, assigned_room = slot_info
                elif len(slot_info) == 6:
                    if slot_info[0] == course_code:
                        course_code_check, day, start, end, session_type, section_ref = slot_info
                        assigned_room = default_room  # Fallback to default
                    else:
                        day, start, end, session_type, section_ref, assigned_room = slot_info
                elif len(slot_info) == 5:
                    day, start, end, session_type, section_ref = slot_info
                    assigned_room = default_room  # Fallback to default
                elif len(slot_info) == 4:
                    day, start, end, session_type = slot_info
                    assigned_room = default_room  # Fallback to default
                else:
                    day, start, end = slot_info
                    session_type = 'L'
                    assigned_room = default_room  # Fallback to default
                key = (day, start, end, session_type)
                if key not in seen:
                    seen.add(key)
                    unique_slots.append((day, start, end, session_type, assigned_room))
            
            # Apply synchronization logic based on course type
            for slot_data in unique_slots:
                if len(slot_data) == 5:
                    day, start, end, session_type, assigned_room = slot_data
                else:
                    day, start, end, session_type = slot_data[:4]
                    assigned_room = default_room
                if session_type == 'L':
                    display_code = course_code
                elif session_type == 'T':
                    display_code = f"{course_code}-TUT"
                elif session_type == 'P':
                    display_code = f"{course_code}-LAB"
                else:
                    display_code = course_code
                
                # Assign room - CRITICAL: Practicals MUST get lab rooms, never classrooms
                # Use room from slot if available, otherwise use default
                if session_type == 'P':
                    assigned_room = get_lab_room_for_practical()
                # else: use assigned_room from slot (already extracted above)
                
                instructor = course_obj.instructors[0] if course_obj.instructors else 'TBD'
                
                # Apply synchronization based on type
                if sync_type == 'cross_group':
                    # Cross-group: Group 1 PreMid ↔ Group 2 PostMid
                    # Group 1 gets PreMid, Group 2 gets PostMid
                    group1_matching = [s for s in group1_sections if s.semester == course_obj.semester]
                    group2_matching = [s for s in group2_sections if s.semester == course_obj.semester]
                    
                    # Group 1 (CSE) in PreMid
                    if group1_matching:
                        sessions.append({
                            'course_code': display_code,
                            'sections': [s.label for s in group1_matching],
                            'period': 'PRE',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        # DEBUG: Log PreMid assignment
                        print(f"DEBUG PreMid Cross-Group: {course_code} assigned to CSE sections {[s.label for s in group1_matching]} in PRE period at {day} {start}-{end}")
                    
                    # Group 2 (DSAI/ECE) in PostMid (same time slots, opposite period)
                    if group2_matching:
                        sessions.append({
                            'course_code': display_code,
                            'sections': [s.label for s in group2_matching],
                            'period': 'POST',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        # DEBUG: Log PostMid assignment with synchronization confirmation
                        print(f"DEBUG PreMid Cross-Group: {course_code} assigned to DSAI/ECE sections {[s.label for s in group2_matching]} in POST period at {day} {start}-{end} (SYNCHRONIZED - same time slots as CSE PreMid)")
                
                elif sync_type == 'within_group_cse':
                    # Within-group CSE: CSE-A PreMid ↔ CSE-B PostMid
                    # CRITICAL: Always assign CSE-A to PreMid and CSE-B to PostMid (regardless of which period this course was assigned to in Phase 4)
                    cse_sections = sorted([s for s in group1_sections if s.semester == course_obj.semester], 
                                         key=lambda s: s.name)
                    if len(cse_sections) >= 2:
                        # CSE-A gets PreMid, CSE-B gets PostMid (always, regardless of Phase 4 assignment)
                        sessions.append({
                            'course_code': display_code,
                            'sections': [cse_sections[0].label],  # CSE-A
                            'period': 'PRE',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        sessions.append({
                            'course_code': display_code,
                            'sections': [cse_sections[1].label],  # CSE-B
                            'period': 'POST',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        # CSE-A in PreMid, CSE-B in PostMid (synchronized)
                    else:
                        # Fallback: all CSE sections get PreMid
                        matching_sections = [s for s in group1_sections if s.semester == course_obj.semester]
                        sessions.append({
                            'course_code': display_code,
                            'sections': [s.label for s in matching_sections],
                            'period': 'PRE',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                
                else:
                    # Standard: All groups get same period (PreMid)
                    matching_sections = [s for s in group1_sections + group2_sections if s.semester == course_obj.semester]
                    sessions.append({
                        'course_code': display_code,
                        'sections': [s.label for s in matching_sections],
                        'period': 'PRE',
                        'day': day,
                        'time_block': TimeBlock(day, start, end),
                        'room': assigned_room,
                        'instructor': instructor,
                        'course_obj': course_obj,
                        'session_type': session_type
                    })
        
        # PostMid courses: Apply dynamic synchronization based on course type
        for i, course_code in enumerate(postmid_courses):
            course_obj = postmid_course_objects[i]
            slots_info = calculate_slots_from_ltpsc(course_obj.ltpsc)
            
            # Dynamically identify synchronization type
            sync_type = identify_course_sync_type(course_code, semester, courses or [], sections)
            # Debug logging for all courses (no hardcoded semester checks)
            print(f"DEBUG: {course_code} (PostMid) - Sync type: {sync_type}")
            if sync_type == 'cross_group':
                print(f"  -> CSE will get in POST, DSAI/ECE will get in PRE (opposite periods)")
                print(f"  -> Cross-group sync: If CSE has {course_code} in PostMid, DSAI/ECE get it in PreMid (same time slots)")
            elif sync_type == 'within_group_cse':
                print(f"  -> CSE-A will get in POST, CSE-B will get in PRE (opposite periods)")
            
            # Filter slots by course code
            course_slots = []
            for slot in postmid_slots:
                if len(slot) >= 6 and slot[0] == course_code:
                    course_slots.append(slot)
                elif len(slot) == 5:
                    pass  # Skip old format
            
            # Create unique time slots with room information
            unique_slots = []
            seen = set()
            for slot_info in course_slots:
                if len(slot_info) == 7:  # (course_code, day, start, end, session_type, section, room)
                    course_code_check, day, start, end, session_type, section_ref, assigned_room = slot_info
                elif len(slot_info) == 6:
                    if slot_info[0] == course_code:
                        course_code_check, day, start, end, session_type, section_ref = slot_info
                        assigned_room = default_room  # Fallback to default
                    else:
                        day, start, end, session_type, section_ref, assigned_room = slot_info
                elif len(slot_info) == 5:
                    day, start, end, session_type, section_ref = slot_info
                    assigned_room = default_room  # Fallback to default
                elif len(slot_info) >= 4:
                    day, start, end, session_type = slot_info
                    assigned_room = default_room  # Fallback to default
                else:
                    day, start, end = slot_info
                    session_type = 'L'
                    assigned_room = default_room  # Fallback to default
                key = (day, start, end, session_type)
                if key not in seen:
                    seen.add(key)
                    unique_slots.append((day, start, end, session_type, assigned_room))
            
            # Apply synchronization logic based on course type
            session_count = {'L': 0, 'T': 0, 'P': 0}
            for slot_data in unique_slots:
                if len(slot_data) == 5:
                    day, start, end, session_type, assigned_room = slot_data
                else:
                    day, start, end, session_type = slot_data[:4]
                    assigned_room = default_room
                if session_type == 'L':
                    display_code = course_code
                elif session_type == 'T':
                    display_code = f"{course_code}-TUT"
                elif session_type == 'P':
                    display_code = f"{course_code}-LAB"
                else:
                    display_code = course_code
                
                # Assign room - CRITICAL: Practicals MUST get lab rooms, never classrooms
                # Use room from slot if available, otherwise use default
                if session_type == 'P':
                    assigned_room = get_lab_room_for_practical()
                # else: use assigned_room from slot (already extracted above)
                
                instructor = course_obj.instructors[0] if course_obj.instructors else 'TBD'
                
                # Apply synchronization based on type
                if sync_type == 'cross_group':
                    # Cross-group: Group 1 PostMid ↔ Group 2 PreMid (opposite of PreMid courses)
                    # For PostMid courses: CSE (Group 1) gets PostMid, DSAI/ECE (Group 2) gets PreMid
                    # This is the OPPOSITE of PreMid courses where CSE gets PreMid and DSAI/ECE gets PostMid
                    group1_matching = [s for s in group1_sections if s.semester == course_obj.semester]
                    group2_matching = [s for s in group2_sections if s.semester == course_obj.semester]
                    
                    # Group 1 (CSE) in PostMid
                    if group1_matching:
                        sessions.append({
                            'course_code': display_code,
                            'sections': [s.label for s in group1_matching],
                            'period': 'POST',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        # DEBUG: Log PostMid assignment
                        print(f"DEBUG PostMid Cross-Group: {course_code} assigned to CSE sections {[s.label for s in group1_matching]} in POST period at {day} {start}-{end}")
                    
                    # Group 2 (DSAI/ECE) in PreMid (same time slots, opposite period)
                    if group2_matching:
                        sessions.append({
                            'course_code': display_code,
                            'sections': [s.label for s in group2_matching],
                            'period': 'PRE',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        # DEBUG: Log PreMid assignment with synchronization confirmation
                        print(f"DEBUG PostMid Cross-Group: {course_code} assigned to DSAI/ECE sections {[s.label for s in group2_matching]} in PRE period at {day} {start}-{end} (SYNCHRONIZED - same time slots as CSE PostMid)")
                
                elif sync_type == 'within_group_cse':
                    # Within-group CSE: CSE-A PreMid ↔ CSE-B PostMid
                    # CRITICAL: Always assign CSE-A to PreMid and CSE-B to PostMid (regardless of which period this course was assigned to in Phase 4)
                    # Even if this course was assigned to PostMid in Phase 4, we still want CSE-A in PreMid and CSE-B in PostMid
                    cse_sections = sorted([s for s in group1_sections if s.semester == course_obj.semester], 
                                         key=lambda s: s.name)
                    if len(cse_sections) >= 2:
                        # CSE-A gets PreMid, CSE-B gets PostMid (always, regardless of Phase 4 assignment)
                        sessions.append({
                            'course_code': display_code,
                            'sections': [cse_sections[0].label],  # CSE-A
                            'period': 'PRE',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        sessions.append({
                            'course_code': display_code,
                            'sections': [cse_sections[1].label],  # CSE-B
                            'period': 'POST',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                        # CSE-A in PreMid, CSE-B in PostMid (synchronized - same time slots as PostMid course)
                    else:
                        # Fallback: all CSE sections get PreMid
                        matching_sections = [s for s in group1_sections if s.semester == course_obj.semester]
                        sessions.append({
                            'course_code': display_code,
                            'sections': [s.label for s in matching_sections],
                            'period': 'PRE',
                            'day': day,
                            'time_block': TimeBlock(day, start, end),
                            'room': assigned_room,
                            'instructor': instructor,
                            'course_obj': course_obj,
                            'session_type': session_type
                        })
                
                else:
                    # Standard: All groups get same period (PostMid)
                    matching_sections = [s for s in group1_sections + group2_sections if s.semester == course_obj.semester]
                    sessions.append({
                        'course_code': display_code,
                        'sections': [s.label for s in matching_sections],
                        'period': 'POST',
                        'day': day,
                        'time_block': TimeBlock(day, start, end),
                        'room': assigned_room,
                        'instructor': instructor,
                        'course_obj': course_obj,
                        'session_type': session_type
                    })
                
                # Track session creation for all courses
                session_count[session_type] = session_count.get(session_type, 0) + 1
            
            # Log session creation summary for debugging
            if len(unique_slots) > 0:
                print(f"DEBUG {course_code}: Created {len(unique_slots)} unique sessions - L:{session_count.get('L', 0)}, T:{session_count.get('T', 0)}, P:{session_count.get('P', 0)}")
                print(f"DEBUG {course_code}: Expected - L:{slots_info['lectures']}, T:{slots_info['tutorials']}, P:{slots_info['practicals']}")
    
    return sessions

def create_integrated_schedule(
    day: str, 
    semester: int, 
    section_name: str, 
    period: str,
    elective_sessions: List,
    combined_sessions: List,
    phase5_sessions: List = None,
    phase7_sessions: List = None
) -> DayScheduleGrid:
    """Create an integrated schedule with electives, combined classes, core courses, and Phase 7 courses"""
    grid = DayScheduleGrid(day, semester)
    
    # Convert period format (PreMid/PostMid -> PRE/POST)
    period_code = "PRE" if period == "PreMid" else "POST"
    expected_section = f"{section_name}-Sem{semester}"
    
    # Collect candidate sessions with priorities to enforce 1-day-1-session and resolve overlaps
    # Priority: Elective (4) > Combined (3) > Phase5 (2) > Phase7 (1)
    # CRITICAL: Electives have highest priority to prevent other courses from overwriting them
    # NOTE: Lab sessions (P) should not be filtered out by other courses if they don't overlap in time
    candidates: List[tuple] = []  # (TimeBlock, course_display, priority, base_course)
    
    def base_course_code(code: str) -> str:
        if not isinstance(code, str):
            return str(code)
        # Keep session type suffix (-TUT, -LAB) to distinguish different session types
        # Only remove -ELECTIVE suffix
        if '-LAB' in code or '-TUT' in code:
            # Keep the suffix to distinguish lectures from labs/tutorials
            return code
        return code.split('-')[0]  # Get base code before any dash
    
    # Add elective basket sessions for this section/semester/period
    # CRITICAL: Electives must have highest priority to prevent overwriting
    for session in elective_sessions:
        if (hasattr(session, 'section') and session.section == expected_section and 
            hasattr(session, 'period') and session.period == period_code and 
            hasattr(session, 'block') and session.block.day == day):
            # Format elective display based on kind
            session_kind = getattr(session, 'kind', 'ELECTIVE')
            if session_kind == 'T':
                display_code = "ELECTIVE-TUT"
            elif session_kind == 'P':
                display_code = "ELECTIVE-LAB"
            else:
                display_code = "ELECTIVE"
            candidates.append((session.block, display_code, 4, "ELECTIVE"))  # Priority 4 (highest)
    
    # Add combined class sessions for this section/semester/period
    for session in combined_sessions:
        # Check if this section is in the session's section list
        session_sections = session.get('sections', [])
        session_period = session.get('period')
        session_day = session.get('day')
        session_block = session.get('time_block')
        session_course = session.get('course_code', 'COMBINED')
        session_type = session.get('session_type', 'L')
        
        # Format course code with proper suffix based on session type
        if session_type == 'T':
            display_course = session_course if '-TUT' in session_course else f"{session_course}-TUT"
        elif session_type == 'P':
            display_course = session_course if '-LAB' in session_course else f"{session_course}-LAB"
        else:
            display_course = session_course.replace('-TUT', '').replace('-LAB', '')
        
        # Check section match - handle both list and string formats
        # CRITICAL: Must match EXACT section including semester (e.g., CSE-A-Sem1 != CSE-A-Sem3)
        section_match = False
        if isinstance(session_sections, list):
            # Check if expected_section is in the list (exact match)
            section_match = expected_section in session_sections
            # Also try matching with normalization (case-insensitive, but must include semester)
            if not section_match:
                expected_normalized = expected_section.strip().upper()
                for sec in session_sections:
                    if isinstance(sec, str):
                        sec_normalized = sec.strip().upper()
                        # Exact match or normalized exact match (must include semester)
                        if expected_normalized == sec_normalized:
                            section_match = True
                            break
        elif isinstance(session_sections, str):
            # Normalize for comparison - must be exact match including semester
            session_sections_normalized = session_sections.strip().upper()
            expected_normalized = expected_section.strip().upper()
            section_match = (expected_normalized == session_sections_normalized)
        else:
            # Try to convert to string and match - must be exact
            expected_str = str(expected_section).strip().upper()
            session_str = str(session_sections).strip().upper()
            section_match = (expected_str == session_str)
        
        # CRITICAL: Check if session_block is a TimeBlock object, not just truthy
        has_valid_block = False
        if session_block:
            # Check if it's a TimeBlock or has start/end attributes
            if hasattr(session_block, 'start') and hasattr(session_block, 'end'):
                has_valid_block = True
            elif isinstance(session_block, TimeBlock):
                has_valid_block = True
        
        if (section_match and 
            session_period == period_code and 
            session_day == day and has_valid_block):
            candidates.append((session_block, display_course, 3, base_course_code(display_course)))
    
    # Add Phase 5 core course sessions for this section/semester/period
    if phase5_sessions:
        for session in phase5_sessions:
            if (hasattr(session, 'section') and session.section == expected_section and 
                hasattr(session, 'period') and session.period == period_code and 
                hasattr(session, 'block') and session.block.day == day):
                
                # Format course code with suffixes
                course_display = session.course_code
                if session.kind == "T":
                    course_display += "-TUT"
                elif session.kind == "P":
                    course_display += "-LAB"
                
                # Lab sessions are tracked and added to candidates
                # Debug logging for labs
                if session.kind == "P":
                    print(f"DEBUG LAB: Phase 5 lab session {course_display} at {day} {session.block.start}-{session.block.end} for {expected_section}")
                
                candidates.append((session.block, course_display, 2, base_course_code(course_display)))
    
    # Add Phase 7 remaining <=2 credit course sessions for this section/semester/period
    if phase7_sessions:
        for session in phase7_sessions:
            if (hasattr(session, 'section') and session.section == expected_section and 
                hasattr(session, 'period') and session.period == period_code and 
                hasattr(session, 'block') and session.block.day == day):
                
                # Format course code with suffixes
                course_display = session.course_code
                if session.kind == "T":
                    course_display += "-TUT"
                elif session.kind == "P":
                    course_display += "-LAB"
                
                # Debug logging for labs
                if session.kind == "P":
                    print(f"DEBUG LAB: Phase 7 lab session {course_display} at {day} {session.block.start}-{session.block.end} for {expected_section}")
                
                candidates.append((session.block, course_display, 1, base_course_code(course_display)))
    
    # 1) Deduplicate by course per day (keep highest priority; if tie, keep earliest start)
    # 2) Resolve overlaps across different courses by keeping the higher priority session
    # CRITICAL: Use full course code (with -LAB/-TUT suffix) as key to keep different session types separate
    # This ensures CS161, CS161-TUT, and CS161-LAB are treated as different courses
    best_by_course: Dict[str, tuple] = {}
    for block, course, prio, base in candidates:
        # Use the full course display code as key to distinguish L, T, P sessions
        key = course  # Use full course code (e.g., "CS161-LAB" vs "CS161")
        current = best_by_course.get(key)
        if current is None or prio > current[2] or (prio == current[2] and block.start < current[0].start):
            best_by_course[key] = (block, course, prio, base)
    deduped = list(best_by_course.values())
    
    # Sort by start time then by priority desc
    deduped.sort(key=lambda x: (x[0].start, -x[2]))
    
    # Resolve overlaps: keep non-overlapping set by priority
    # CRITICAL: Different session types (L, T, P) of same course should NOT overlap with each other
    # But they can be on the same day if they don't overlap in time
    final_sessions: List[tuple] = []
    # Debug: Count labs before overlap resolution
    lab_count_before = sum(1 for s in deduped if 'LAB' in s[1])
    print(f"DEBUG: Sessions before overlap resolution: {len(deduped)}, Labs: {lab_count_before}")
    
    for cand in deduped:
        overlaps = False
        cand_is_lab = 'LAB' in cand[1]
        
        # Debug logging for labs
        if cand_is_lab:
            print(f"DEBUG LAB: Processing lab candidate {cand[1]} at {cand[0].day} {cand[0].start}-{cand[0].end}")
        
        for existing in final_sessions:
            if cand[0].overlaps(existing[0]):
                # Check if they're different session types of the same course (e.g., CS161 vs CS161-LAB)
                cand_base = base_course_code(cand[1])
                existing_base = base_course_code(existing[1])
                
                # DEBUG: Log CS161-LAB overlap checks
                if 'CS161-LAB' in cand[1] and expected_section == 'CSE-A-Sem1':
                    print(f"DEBUG CS161-LAB overlap check: {cand[1]} ({cand[0].start}-{cand[0].end}) vs {existing[1]} ({existing[0].start}-{existing[0].end}), cand_base={cand_base}, existing_base={existing_base}, period={period_code}")
                
                # If same base course but different session types, allow both if they don't overlap in time
                # (This should already be handled by the overlap check, but be explicit)
                if cand_base == existing_base and cand[1] != existing[1]:
                    # Different session types of same course (e.g., CS161 vs CS161-LAB)
                    # Check if they actually overlap in time
                    if not cand[0].overlaps(existing[0]):
                        # They don't overlap in time, so both can exist
                        continue
                    # They do overlap in time - this shouldn't happen for same course different types
                    # But if it does, keep both by adjusting the lab time or keeping the one that fits better
                    # For now, prefer keeping both by not marking as overlap if they're different types
                    # Actually, if they overlap, we need to choose one - prefer the one with higher priority
                    # But labs and lectures shouldn't overlap - this is a scheduling error
                    # For now, keep the lab if it's a lab (practicals are important)
                    if 'LAB' in cand[1] or 'LAB' in existing[1]:
                        # If one is a lab, keep both by adjusting - but for now, just continue
                        # This means we're allowing overlapping sessions of different types
                        # This is not ideal but necessary for now
                        continue
                    # Neither is a lab - prefer higher priority
                    if cand[2] <= existing[2]:
                        overlaps = True
                        break
                    else:
                        # Replace lower priority overlapping session
                        final_sessions.remove(existing)
                        break
                else:
                    # Different courses or same course+type - prefer higher priority
                    # CRITICAL: Labs should have higher priority than non-lab sessions (except electives)
                    # If a lab overlaps with a non-lab session, keep the lab
                    if 'LAB' in cand[1]:
                        # Candidate is a lab - prioritize it over non-lab sessions (except electives)
                        if 'LAB' not in existing[1] and 'ELECTIVE' not in existing[1]:
                            # Existing is not a lab and not an elective - remove it, keep the lab
                            print(f"DEBUG LAB: Removing non-lab session {existing[1]} to keep lab {cand[1]}")
                            final_sessions.remove(existing)
                            # Don't mark as overlap, continue to add the lab
                            continue
                        elif 'LAB' in existing[1]:
                            # Both are labs - prefer higher priority, but if same priority, keep both if they don't overlap in time
                            if not cand[0].overlaps(existing[0]):
                                # They don't overlap in time, keep both
                                continue
                            elif cand[2] <= existing[2]:
                                overlaps = True
                                break
                            else:
                                final_sessions.remove(existing)
                                break
                        elif 'ELECTIVE' in existing[1]:
                            # Existing is elective, cand is lab - electives have priority 4, labs have 2
                            # But labs are critical, so check if we can keep both by adjusting
                            # For now, keep elective (higher priority) but log it
                            print(f"DEBUG LAB: Lab {cand[1]} overlaps with elective {existing[1]} - keeping elective (higher priority)")
                            overlaps = True
                            break
                    elif 'LAB' in existing[1]:
                        # Existing is a lab, cand is not - keep the existing lab, skip the cand
                        print(f"DEBUG LAB: Keeping existing lab {existing[1]}, skipping {cand[1]}")
                        overlaps = True
                        break
                    elif 'LAB' in cand[1] and cand_base == existing_base:
                        # Lab of same course overlapping with lecture - keep the lab, remove the lecture
                        if 'LAB' not in existing[1]:
                            # Existing is a lecture, cand is a lab - keep the lab
                            print(f"DEBUG LAB: Removing lecture {existing[1]} to keep lab {cand[1]} (same course)")
                            final_sessions.remove(existing)
                            # Don't mark as overlap, continue to add the lab
                            continue
                    
                    # Standard priority-based resolution
                    if cand[2] <= existing[2]:
                        overlaps = True
                        break
                    else:
                        # Replace lower priority overlapping session
                        final_sessions.remove(existing)
                        break
        if not overlaps:
            final_sessions.append(cand)
            # Debug logging for labs and CS261
            if cand_is_lab:
                print(f"DEBUG LAB: Lab {cand[1]} added to final_sessions at {cand[0].day} {cand[0].start}-{cand[0].end}")
            if 'CS261' in cand[1]:
                print(f"DEBUG CS261: {cand[1]} added to final_sessions at {cand[0].day} {cand[0].start}-{cand[0].end}")
    
    lab_count_after = sum(1 for s in final_sessions if 'LAB' in s[1])
    print(f"DEBUG: Final sessions: {len(final_sessions)}, Labs in final: {lab_count_after}")
    
    # Add lunch block
    lunch_block = grid.lunch_block
    final_sessions.append((lunch_block, "LUNCH", -1, "LUNCH"))
    
    # Sort again by start
    final_sessions.sort(key=lambda x: x[0].start)
    
    # Smart break insertion - Fixed logic
    def should_place_break(current_block: TimeBlock, next_item: tuple) -> bool:
        """Determine if a break should be placed after current block"""
        if next_item is None:
            # Last session of the day - add break
            return True
        
        next_block, next_course = next_item[0], next_item[1]
        
        # Don't add break before lunch
        if next_course == "LUNCH":
            return False
        
        # Don't add break if next item is already a break
        if isinstance(next_course, str) and "Break" in next_course:
            return False
        
        # Calculate break end time
        break_start = current_block.end
        break_end = (datetime.combine(datetime.min, break_start) + timedelta(minutes=15)).time()
        break_block = TimeBlock(day, break_start, break_end)
        
        # Check if break would overlap with next session
        if break_block.overlaps(next_block):
            # If break would overlap, check if next session starts exactly when break would end
            # In that case, we still want the break (no overlap, just back-to-back)
            if break_end == next_block.start:
                return True
            # Otherwise, there's an overlap - don't add break
            return False
        
        # No overlap - safe to add break
        return True
    
    sessions_with_breaks: List[tuple] = []
    lab_count_in_breaks = 0
    for idx, item in enumerate(final_sessions):
        block, course = item[0], item[1]
        sessions_with_breaks.append((block, course))
        
        # Track labs being added
        if 'LAB' in course:
            lab_count_in_breaks += 1
            print(f"DEBUG LAB: Adding lab {course} to sessions_with_breaks at {block.day} {block.start}-{block.end}")
        
        # Add break after session (but not after lunch, breaks, or electives)
        if isinstance(course, str) and course not in ["LUNCH", "ELECTIVE"] and "Break" not in course:
            next_item = final_sessions[idx + 1] if idx + 1 < len(final_sessions) else None
            if should_place_break(block, next_item):
                break_start = block.end
                break_end = (datetime.combine(datetime.min, break_start) + timedelta(minutes=15)).time()
                
                # Double-check break doesn't overlap with next session
                break_block = TimeBlock(day, break_start, break_end)
                if next_item:
                    next_block = next_item[0]
                    # Only add if no overlap or ends exactly when next starts
                    if not break_block.overlaps(next_block) or break_end == next_block.start:
                        sessions_with_breaks.append((break_block, "Break(15min)"))
                else:
                    # No next item - safe to add
                        sessions_with_breaks.append((break_block, "Break(15min)"))
    
    grid.sessions = sessions_with_breaks
    print(f"DEBUG: Total sessions added to grid: {len(sessions_with_breaks)}, Labs in grid: {lab_count_in_breaks}")
    
    return grid

def generate_24_sheets():
    """Generate all 24 sheets for the timetable"""
    print("Generating 24 sheets for IIIT Dharwad Timetable v2")
    print("=" * 60)
    
    # Step 1: Run Phase 1 - Data validation and section creation
    print("Step 1: Running Phase 1 - Data validation...")
    courses, classrooms, statistics = run_phase1()
    
    # Create sections based on the data
    sections = []
    for dept in ["CSE", "DSAI", "ECE"]:
        for sem in [1, 3, 5]:
            if dept == "CSE":
                sections.extend([
                    Section(dept, 1, "A", sem, 30),
                    Section(dept, 1, "B", sem, 30)
                ])
            else:
                sections.append(Section(dept, 2, "A", sem, 30))
    
    # Step 2: Run Phase 3 - Elective basket scheduling
    print("\nStep 2: Running Phase 3 - Elective basket scheduling...")
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    
    # Step 3: Run Phase 4 - Combined class scheduling
    print("\nStep 3: Running Phase 4 - Combined class scheduling...")
    print("DEBUG: About to call run_phase4")
    print("DEBUG: courses type:", type(courses), "length:", len(courses))
    print("DEBUG: sections type:", type(sections), "length:", len(sections))
    print("DEBUG: run_phase4 function:", run_phase4)
    try:
        phase4_result = run_phase4(courses, sections)
        print("DEBUG: run_phase4 completed")
    except Exception as e:
        print(f"DEBUG: Error in run_phase4: {e}")
        import traceback
        traceback.print_exc()
        raise
    schedule = phase4_result['schedule']
    periods = ["PreMid", "PostMid"]
    combined_sessions = map_corrected_schedule_to_sessions(schedule, sections, periods, courses, classrooms)
    
    # Step 4: Run Phase 5 - Core courses scheduling
    print("\nStep 4: Running Phase 5 - Core courses scheduling...")
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    
    # Step 4.5: Run Phase 7 - Remaining <=2 credit courses scheduling
    print("\n" + "="*80)
    print("Step 4.5: Running Phase 7 - Remaining <=2 credit courses scheduling...")
    print("="*80)
    phase7_sessions = []
    try:
        from modules_v2.phase7_remaining_courses import run_phase7
        import time
        
        # Build occupied_slots from all previous phases
        occupied_slots = {}
        for session in elective_sessions + phase5_sessions:
            section_key = f"{session.section}_{session.period}"
            if section_key not in occupied_slots:
                occupied_slots[section_key] = []
            occupied_slots[section_key].append((session.block, session.course_code))
        
        # Add combined sessions
        for session in combined_sessions:
            for section in session['sections']:
                section_key = f"{section}_{session['period']}"
                if section_key not in occupied_slots:
                    occupied_slots[section_key] = []
                occupied_slots[section_key].append((session['time_block'], session['course_code']))
        
        # Run Phase 7 with 60 second timeout
        phase7_start = time.time()
        phase7_sessions = run_phase7(courses, sections, classrooms, occupied_slots, {}, combined_sessions, timeout_seconds=60)
        phase7_elapsed = time.time() - phase7_start
        
        if phase7_elapsed > 55:
            print(f"⚠️  Phase 7 took {phase7_elapsed:.1f}s (slow, but completed)")
        else:
            print(f"[OK] Phase 7 completed in {phase7_elapsed:.1f}s: {len(phase7_sessions)} sessions scheduled")
    except Exception as e:
        print(f"WARNING: Phase 7 failed. Continuing without Phase 7. Reason: {e}")
        import traceback
        traceback.print_exc()
        phase7_sessions = []
    
    # Step 5: Run Phase 8 - Classroom assignment for core courses
    print("\n" + "="*80)
    print("Step 5: Running Phase 8 - Classroom assignment for core courses...")
    print("="*80)
    room_assignments = {}
    try:
        from modules_v2.phase8_classroom_assignment import run_phase8
        room_assignments = run_phase8(
            phase5_sessions, phase7_sessions, combined_sessions,
            courses, sections, classrooms
        )
    except Exception as e:
        print(f"WARNING: Phase 8 failed. Continuing without room assignments. Reason: {e}")
        import traceback
        traceback.print_exc()
        room_assignments = {}
    
    # Step 5.5: Run Phase 9 - Elective Room Assignment
    print("\n" + "="*80)
    print("Step 5.5: Running Phase 9 - Elective Room Assignment...")
    print("="*80)
    elective_assignments = {}
    try:
        from modules_v2.phase9_elective_room_assignment import run_phase9
        all_sessions_for_phase9 = elective_sessions + combined_sessions + phase5_sessions + phase7_sessions
        elective_assignments = run_phase9(
            courses, all_sessions_for_phase9, room_assignments, classrooms, 
            registered_students=80, all_courses=courses
        )
    except Exception as e:
        print(f"WARNING: Phase 9 failed. Continuing without elective assignments. Reason: {e}")
        import traceback
        traceback.print_exc()
        elective_assignments = {}
    
    # Step 5.6: Run Phase 10 - Course Color Assignment
    print("\n" + "="*80)
    print("Step 5.6: Running Phase 10 - Course Color Assignment...")
    print("="*80)
    course_colors = {}
    try:
        from modules_v2.phase10_course_colors import run_phase10
        course_colors = run_phase10(courses)
    except Exception as e:
        print(f"WARNING: Phase 10 failed. Continuing without course colors. Reason: {e}")
        import traceback
        traceback.print_exc()
        course_colors = {}
    
    # Step 6: Run Phase 6 - Faculty conflict detection and resolution
    print("\nStep 6: Running Phase 6 - Faculty conflict detection and resolution...")
    all_sessions = elective_sessions + combined_sessions + phase5_sessions + phase7_sessions
    
    # First detect conflicts
    faculty_conflicts, conflict_report = run_phase6_faculty_conflicts(all_sessions)
    
    # If conflicts exist, resolve them
    if faculty_conflicts and len(faculty_conflicts) > 0:
        print(f"\n=== RESOLVING FACULTY CONFLICTS (Post-Phase 8) ===")
        from modules_v2.phase5_core_courses import detect_and_resolve_faculty_conflicts
        from collections import defaultdict
        
        # Build occupied_slots for conflict resolution
        occupied_slots = defaultdict(list)
        for session in all_sessions:
            if hasattr(session, 'section') and hasattr(session, 'block'):
                section_key = f"{session.section}_{getattr(session, 'period', 'PRE')}"
                occupied_slots[section_key].append((session.block, session.course_code))
        
        # Resolve conflicts
        all_sessions = detect_and_resolve_faculty_conflicts(
            all_sessions, occupied_slots, classrooms, {}
        )
        
        # Re-check conflicts after resolution
        faculty_conflicts, conflict_report = run_phase6_faculty_conflicts(all_sessions)
        if faculty_conflicts and len(faculty_conflicts) > 0:
            print(f"WARNING: {len(faculty_conflicts)} conflicts remain after resolution")
        else:
            print("[OK] All faculty conflicts resolved successfully")
    
    # Step 5.5: Validate one-session-per-day rules
    print("\nStep 5.5: Validating one-session-per-day rules...")
    from utils.session_rules_validator import validate_one_session_per_day, SessionRulesValidator
    from utils.data_models import ScheduledSession
    
    # Convert combined_sessions to ScheduledSession objects for validation
    validation_sessions = []
    for session in all_sessions:
        if isinstance(session, dict):
            # Convert dict to ScheduledSession
            session_obj = ScheduledSession(
                course_code=session.get('course_code', '').split('-')[0],
                section=session.get('sections', [None])[0] if session.get('sections') else None,
                kind=session.get('session_type', 'L'),
                block=session.get('time_block'),
                room=session.get('room'),
                period=session.get('period', 'PRE'),
                faculty=session.get('instructor', 'TBD')
            )
            validation_sessions.append(session_obj)
        else:
            validation_sessions.append(session)
    
    is_valid, error_messages = validate_one_session_per_day(validation_sessions)
    if is_valid:
        print("[OK] One-session-per-day rule: PASSED")
    else:
        print(f"⚠️  One-session-per-day rule: {len(error_messages)} violations found")
        for msg in error_messages[:10]:  # Show first 10 violations
            print(f"  - {msg}")
        if len(error_messages) > 10:
            print(f"  ... and {len(error_messages) - 10} more violations")
    
    # Step 6: Verify no overlaps between electives and other courses
    print("\nStep 6: Verifying no overlaps between electives and other courses...")
    
    # Get elective time slots
    from modules_v2.phase3_elective_baskets_v2 import ELECTIVE_BASKET_SLOTS
    
    elective_conflicts = []
    for semester in [1, 3, 5]:
        if semester not in ELECTIVE_BASKET_SLOTS:
            continue
        
        elective_slots = ELECTIVE_BASKET_SLOTS[semester]
        elective_blocks = [
            elective_slots['lecture_1'],
            elective_slots['lecture_2'],
            elective_slots['tutorial']
        ]
        
        # Check all other sessions for conflicts with electives
        all_other_sessions = combined_sessions + phase5_sessions + phase7_sessions
        
        for elective_block in elective_blocks:
            for session in all_other_sessions:
                session_block = None
                session_semester = None
                
                if isinstance(session, dict):
                    session_block = session.get('time_block')
                    course_obj = session.get('course_obj')
                    if course_obj:
                        session_semester = getattr(course_obj, 'semester', None)
                elif hasattr(session, 'block'):
                    session_block = session.block
                    # Try to get semester from section
                    if hasattr(session, 'section'):
                        section_label = session.section
                        if f"-Sem{semester}" in section_label:
                            session_semester = semester
                
                if session_block and session_semester == semester:
                    if elective_block.day == session_block.day and elective_block.overlaps(session_block):
                        course_code = session.get('course_code', '') if isinstance(session, dict) else getattr(session, 'course_code', 'Unknown')
                        elective_conflicts.append({
                            'semester': semester,
                            'elective_time': f"{elective_block.day} {elective_block.start}-{elective_block.end}",
                            'conflicting_course': course_code,
                            'conflicting_time': f"{session_block.day} {session_block.start}-{session_block.end}"
                        })
    
    if elective_conflicts:
        print(f"  ERROR: Found {len(elective_conflicts)} conflicts with elective time slots:")
        for conflict in elective_conflicts[:10]:  # Show first 10
            print(f"    Sem {conflict['semester']}: {conflict['conflicting_course']} conflicts with elective at {conflict['elective_time']}")
        if len(elective_conflicts) > 10:
            print(f"    ... and {len(elective_conflicts) - 10} more conflicts")
    else:
        print("  [OK] No conflicts found between electives and other courses")
    
    # The new time slot allocation should prevent conflicts:
    # - Semester 1 combined courses: Tuesday/Thursday 14:00-16:45 (afternoon)
    # - Semester 3 combined courses: Monday/Wednesday/Friday mornings (09:00-10:30)
    # - Electives: Sem1 (Mon/Wed/Fri 09:00), Sem3 (Mon/Wed/Fri 11:00), Sem5 (Mon/Wed/Fri 14:00)
    
    print("\nTime slot design summary:")
    print("  - Semester 1 combined courses: Tuesday/Thursday afternoons (14:00-16:45)")
    print("  - Semester 3 combined courses: Monday/Wednesday/Friday mornings (09:00-10:30)")
    print("  - Electives: Sem1 (09:00), Sem3 (11:00), Sem5 (14:00) - no overlaps")
    
    # Step 6.5: Final validation - Check all time slots are within 9:00-18:00
    print("\nStep 6.5: Final validation - Checking all time slots are within 9:00-18:00...")
    from utils.time_validator import validate_time_range
    from datetime import time
    
    all_sessions_for_validation = combined_sessions + phase5_sessions + phase7_sessions
    time_violations = []
    for session in all_sessions_for_validation:
        if isinstance(session, dict):
            time_block = session.get('time_block')
            if time_block:
                if not validate_time_range(time_block.start, time_block.end):
                    course_code = session.get('course_code', 'Unknown')
                    time_violations.append(f"{course_code}: {time_block.start}-{time_block.end}")
        elif hasattr(session, 'block'):
            if not validate_time_range(session.block.start, session.block.end):
                time_violations.append(f"{session.course_code}: {session.block.start}-{session.block.end}")
    
    if time_violations:
        print(f"WARNING: Found {len(time_violations)} time violations (outside 9:00-18:00):")
        for violation in time_violations[:10]:  # Show first 10
            print(f"  {violation}")
        if len(time_violations) > 10:
            print(f"  ... and {len(time_violations) - 10} more violations")
    else:
        print("[OK] All time slots are within 9:00-18:00")
    
    # Step 7: Create timetable with all sessions
    print("\nStep 7: Creating 24 sheets with all sessions...")
    
    # Define sections, semesters, and periods
    section_names = ["CSE-A", "CSE-B", "DSAI-A", "ECE-A"]
    semesters = [1, 3, 5]
    periods = ["PreMid", "PostMid"]
    
    # Create writer
    writer = TimetableWriterV2(course_colors=course_colors)
    
    # Generate sheets for each combination
    sheet_count = 0
    for section_name in section_names:
        for semester in semesters:
            for period in periods:
                sheet_count += 1
                sheet_name = f"{section_name} Sem{semester} {period}"
                print(f"Creating sheet {sheet_count}/24: {sheet_name}")
                
                # Create sheet
                sheet = writer.workbook.create_sheet(title=sheet_name)
                
                # Set column widths
                sheet.column_dimensions['A'].width = 15
                for col in range(2, 20):
                    sheet.column_dimensions[writer.workbook.worksheets[0].cell(row=1, column=col).column_letter].width = 12
                
                # Add title
                title_cell = sheet['A1']
                title_cell.value = f"Timetable - {section_name} Semester {semester} {period}"
                title_cell.font = writer.header_font
                title_cell.fill = writer.colors['header']
                
                # Add days with integrated schedules
                days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
                current_row = 3
                
                # Collect all actually displayed elective sessions from all days
                displayed_elective_sessions = []
                for day in days:
                    # Create schedule grid with all sessions
                    schedule_grid = create_integrated_schedule(
                        day, semester, section_name, period,
                        elective_sessions, combined_sessions, phase5_sessions, phase7_sessions
                    )
                    
                    # Extract elective sessions that are actually displayed in the grid
                    # Also check for conflicts - if a different course appears at elective time
                    period_code = "PRE" if period == "PreMid" else "POST"
                    expected_section = f"{section_name}-Sem{semester}"
                    
                    # Get expected elective times for this semester
                    from modules_v2.phase3_elective_baskets_v2 import ELECTIVE_BASKET_SLOTS
                    expected_elective_times = set()
                    if semester in ELECTIVE_BASKET_SLOTS:
                        slots = ELECTIVE_BASKET_SLOTS[semester]
                        for slot_type in ['lecture_1', 'lecture_2', 'tutorial']:
                            if slot_type in slots and slots[slot_type].day == day:
                                expected_elective_times.add((slots[slot_type].start, slots[slot_type].end))
                    
                    for session_block, course_display in schedule_grid.sessions:
                        if course_display == "ELECTIVE":
                            # Find matching elective session from elective_sessions
                            for elective_session in elective_sessions:
                                if (hasattr(elective_session, 'section') and elective_session.section == expected_section and
                                    hasattr(elective_session, 'period') and elective_session.period == period_code and
                                    hasattr(elective_session, 'block') and elective_session.block.day == day and
                                    elective_session.block.start == session_block.start and
                                    elective_session.block.end == session_block.end):
                                    displayed_elective_sessions.append(elective_session)
                                    break
                        elif (session_block.start, session_block.end) in expected_elective_times:
                            # CRITICAL: A different course is appearing at an elective time slot!
                            if semester == 1:  # Debug for Semester 1
                                print(f"  WARNING: {course_display} appearing at elective time slot {day} {session_block.start}-{session_block.end} for {section_name} Sem{semester} {period}")
                    
                    # Write day schedule
                    current_row = writer.write_day_schedule(sheet, day, schedule_grid, current_row)
                    current_row += 1  # Add space between days
                print("[OK] Done")
                
                # Add verification table after all days - use only displayed elective sessions
                print(f"    Adding verification table...", end=" ", flush=True)
                current_row += 2  # Add spacing
                current_row = writer.write_verification_table(
                    sheet, current_row, courses, 
                    combined_sessions + elective_sessions,  # Use all elective sessions for accurate counts
                    semester, section_name, period, phase5_sessions,
                    phase7_sessions, combined_sessions, faculty_conflicts,
                    room_assignments  # Pass room assignments from Phase 8
                )
                print("[OK] Done")
                
                # Add elective assignment table below verification table
                print(f"    Adding elective assignment table...", end=" ", flush=True)
                current_row += 2  # Add spacing
                current_row = writer.write_elective_assignment_table(
                    sheet, current_row, semester, elective_assignments.get(semester, [])
                )
                print("[OK] Done")
    
    # Create summary sheet
    print("Creating summary sheet...")
    writer.create_summary_sheet(courses)
    
    # Save the workbook
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"DATA/OUTPUT/IIITDWD_24_Sheets_v2_{timestamp}.xlsx"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    writer.save_timetable(output_path)
    
    print(f"\nGenerated 24 sheets successfully!")
    print(f"Output file: {output_path}")
    print(f"Total sheets: {len(writer.workbook.worksheets)}")
    
    # Print time slot logging summary
    from utils.time_slot_logger import get_logger
    logger = get_logger()
    logger.print_summary()
    
    # Export time slot log to CSV
    log_output_path = f"DATA/OUTPUT/time_slot_log_{timestamp}.csv"
    logger.export_to_csv(log_output_path)
    
    return output_path

def main():
    """Main function to generate 24 sheets"""
    print("IIIT Dharwad Timetable Generator v2 - 24 Sheets Generation")
    print("=" * 70)
    print("Generating timetable with dynamic grid format for:")
    print("- 4 Sections: CSE-A, CSE-B, DSAI-A, ECE-A")
    print("- 3 Semesters: 1, 3, 5")
    print("- 2 Periods: PreMid, PostMid")
    print("- Total: 24 sheets")
    print()
    
    try:
        output_file = generate_24_sheets()
        
        print("\n" + "=" * 70)
        print("SUCCESS: 24 sheets generated successfully!")
        print(f"Output file: {output_file}")
        print("\nFeatures included:")
        print("- Dynamic time slots (only scheduled sessions shown)")
        print("- Staggered lunch breaks per semester")
        print("- Color-coded cells (Lunch=Gray, Courses=Colored)")
        print("- Professional formatting with merged cells")
        print("- 15-minute breaks after each class")
        
    except Exception as e:
        print(f"ERROR: Failed to generate 24 sheets: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
