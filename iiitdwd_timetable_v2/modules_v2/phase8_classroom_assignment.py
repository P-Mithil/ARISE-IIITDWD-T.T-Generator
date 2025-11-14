"""
Phase 8: Classroom Assignment for Core Courses

Assigns appropriate classrooms to core courses (Phase 5) and remaining courses (Phase 7).
Combined courses already have C004 assigned and are skipped.
Tracks room assignments to prevent conflicts within the same period.
"""

from typing import List, Dict, Optional, Tuple
from collections import defaultdict
from datetime import time

from utils.data_models import (
    Course, Section, ClassRoom, ScheduledSession, TimeBlock
)


def extract_combined_c004_occupancy(combined_sessions: List) -> Dict[str, Dict[str, Dict[str, List[Tuple[time, time, str]]]]]:
    """
    Extract C004 room occupancy from combined sessions to avoid conflicts.
    
    Returns:
        room_occupancy[period][room_number][day] = [(start_time, end_time, course_code), ...]
    """
    room_occupancy = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    
    for session in combined_sessions:
        if isinstance(session, dict):
            room = session.get('room', '')
            if room == 'C004':
                period = session.get('period', '')
                time_block = session.get('time_block')
                course_code = session.get('course_code', '')
                
                if time_block and period:
                    day = time_block.day
                    start_time = time_block.start
                    end_time = time_block.end
                    room_occupancy[period][room][day].append((start_time, end_time, course_code))
        elif hasattr(session, 'room') and hasattr(session, 'period'):
            if session.room == 'C004':
                period = session.period
                if hasattr(session, 'block') and session.block:
                    day = session.block.day
                    start_time = session.block.start
                    end_time = session.block.end
                    course_code = getattr(session, 'course_code', '')
                    room_occupancy[period][session.room][day].append((start_time, end_time, course_code))
    
    return room_occupancy


def check_room_conflict(room_number: str, period: str, day: str, 
                       start_time: time, end_time: time,
                       room_occupancy: Dict[str, Dict[str, Dict[str, List[Tuple[time, time, str]]]]]) -> bool:
    """
    Check if room is occupied at the given time in the given period.
    
    Returns:
        True if conflict exists, False otherwise
    """
    if period not in room_occupancy:
        return False
    
    if room_number not in room_occupancy[period]:
        return False
    
    if day not in room_occupancy[period][room_number]:
        return False
    
    # Check for overlaps
    for occupied_start, occupied_end, _ in room_occupancy[period][room_number][day]:
        # Check if times overlap
        if not (end_time <= occupied_start or start_time >= occupied_end):
            return True
    
    return False


def calculate_section_enrollment(session: ScheduledSession, sections: List[Section]) -> int:
    """
    Calculate enrollment count for the section in the session.
    
    Returns:
        Enrollment count (typically 30)
    """
    section_label = session.section
    for section in sections:
        if section.label == section_label:
            return section.students
    # Default fallback
    return 30


def find_available_classroom(capacity_needed: int, session_type: str, period: str,
                            day: str, time_block: TimeBlock,
                            room_occupancy: Dict[str, Dict[str, Dict[str, List[Tuple[time, time, str]]]]],
                            classrooms: List[ClassRoom]) -> Optional[str]:
    """
    Find an available classroom or lab for the session.
    
    Args:
        capacity_needed: Required capacity
        session_type: "L", "T", or "P"
        period: "PRE" or "POST"
        day: Day of week
        time_block: TimeBlock for the session
        room_occupancy: Room occupancy tracker
        classrooms: List of available classrooms
    
    Returns:
        Room number if available, None otherwise
    """
    start_time = time_block.start
    end_time = time_block.end
    
    if session_type == "P":
        # Need lab
        labs = [room for room in classrooms 
                if room.room_type.lower() == 'lab' 
                and room.capacity >= 40
                and room.room_number != 'C004']  # Exclude C004
        
        # Sort by capacity (prefer smaller labs first)
        labs.sort(key=lambda r: r.capacity)
        
        for lab in labs:
            if not check_room_conflict(lab.room_number, period, day, start_time, end_time, room_occupancy):
                return lab.room_number
    else:
        # Need classroom (not C004)
        classrooms_filtered = [room for room in classrooms 
                              if room.room_type.lower() == 'classroom'
                              and room.capacity >= capacity_needed
                              and room.room_number != 'C004']  # Exclude C004
        
        # Sort by capacity (prefer smaller suitable rooms first)
        classrooms_filtered.sort(key=lambda r: r.capacity)
        
        for room in classrooms_filtered:
            if not check_room_conflict(room.room_number, period, day, start_time, end_time, room_occupancy):
                return room.room_number
    
    return None


def assign_labs_for_practical(enrollment: int, period: str, day: str, time_block: TimeBlock,
                              room_occupancy: Dict[str, Dict[str, Dict[str, List[Tuple[time, time, str]]]]],
                              classrooms: List[ClassRoom], num_labs_needed: int = 2) -> List[str]:
    """
    Assign labs for practical session.
    Assigns num_labs_needed labs (default 2) for practical courses.
    Labs have capacity 40-45, so we assign 2 labs to split students.
    
    Args:
        enrollment: Total enrollment for the course
        period: PRE or POST
        day: Day of week
        time_block: TimeBlock for the session
        room_occupancy: Room occupancy tracker
        classrooms: List of available classrooms
        num_labs_needed: Number of labs needed (default 2 for all practicals)
    
    Returns:
        List of lab room numbers (num_labs_needed labs, or as many as available)
    """
    start_time = time_block.start
    end_time = time_block.end
    
    labs = [room for room in classrooms 
            if room.room_type.lower() == 'lab' 
            and room.capacity >= 40
            and room.room_number != 'C004']  # Exclude C004
    
    # Sort by capacity (prefer smaller labs first for better utilization)
    labs.sort(key=lambda r: r.capacity)
    
    available_labs = []
    for lab in labs:
        if not check_room_conflict(lab.room_number, period, day, start_time, end_time, room_occupancy):
            available_labs.append(lab.room_number)
            if len(available_labs) >= num_labs_needed:
                # Found required number of labs
                return available_labs[:num_labs_needed]
    
    # Return what we found (might be less than needed, but return all available)
    return available_labs


def mark_room_occupied(room_number: str, period: str, day: str,
                      start_time: time, end_time: time, course_code: str,
                      room_occupancy: Dict[str, Dict[str, Dict[str, List[Tuple[time, time, str]]]]]):
    """Mark a room as occupied for the given time slot."""
    room_occupancy[period][room_number][day].append((start_time, end_time, course_code))


def assign_classrooms_to_core_sessions(phase5_sessions: List[ScheduledSession],
                                       phase7_sessions: List[ScheduledSession],
                                       room_occupancy: Dict[str, Dict[str, Dict[str, List[Tuple[time, time, str]]]]],
                                       classrooms: List[ClassRoom],
                                       courses: List[Course],
                                       sections: List[Section]) -> Dict[Tuple[str, str, str], Dict[str, any]]:
    """
    Assign classrooms to core course sessions (Phase 5 and Phase 7).
    
    Returns:
        Dictionary mapping (course_code, section, period) to room assignments:
        {
            (course_code, section, period): {
                "classroom": "C002",  # For lectures/tutorials (same room for all sessions)
                "labs": ["L105", "L106"]  # For practicals (1 or 2 labs)
            }
        }
    """
    room_assignments = {}
    
    # Group sessions by (course_code, section, period)
    sessions_by_course = defaultdict(list)
    all_sessions = phase5_sessions + phase7_sessions
    
    for session in all_sessions:
        if not hasattr(session, 'course_code') or not hasattr(session, 'section'):
            continue
        
        # Skip if room is C004 (reserved for combined courses)
        if session.room == 'C004':
            continue
        
        # Get time block
        if not hasattr(session, 'block') or not session.block:
            continue
        
        # Strip suffix from course_code (-LAB, -TUT) to use base course code for grouping
        course_code = session.course_code.split('-')[0]  # Remove -LAB/-TUT suffix
        section = session.section
        period = session.period or 'PRE'
        
        key = (course_code, section, period)
        sessions_by_course[key].append(session)
    
    # Process each course group
    debug_samples = []  # Collect sample keys for debugging
    for key, course_sessions in sessions_by_course.items():
        course_code, section, period = key
        
        # Initialize assignment
        room_assignments[key] = {
            "classroom": None,
            "labs": []
        }
        
        # Separate sessions by type
        lecture_tutorial_sessions = [s for s in course_sessions if s.kind in ["L", "T"]]
        practical_sessions = [s for s in course_sessions if s.kind == "P"]
        
        # Debug: Track courses with practicals
        if practical_sessions and len(debug_samples) < 10:
            debug_samples.append({
                'key': key,
                'course_code': course_code,
                'section': section,
                'period': period,
                'practical_count': len(practical_sessions),
                'has_labs': False  # Will be updated if labs are assigned
            })
        
        # Assign classroom for lectures/tutorials
        # Strategy: Try to use same room for all sessions (preferred), but allow different rooms if needed
        if lecture_tutorial_sessions:
            # Get enrollment from first session
            enrollment = calculate_section_enrollment(lecture_tutorial_sessions[0], sections)
            
            # Get all suitable classrooms (sorted by capacity for better distribution)
            suitable_classrooms = [room for room in classrooms
                                   if room.room_type.lower() == 'classroom'
                                   and room.capacity >= enrollment
                                   and room.room_number != 'C004']
            # Sort by capacity (smaller first for better utilization, but shuffle a bit for distribution)
            suitable_classrooms.sort(key=lambda r: (r.capacity, r.room_number))
            
            # Try to find a classroom available for ALL sessions (preferred)
            assigned_classroom = None
            for classroom in suitable_classrooms:
                # Check if this classroom is available for all sessions
                available_for_all = True
                for session in lecture_tutorial_sessions:
                    time_block = session.block
                    day = time_block.day
                    start_time = time_block.start
                    end_time = time_block.end
                    
                    if check_room_conflict(classroom.room_number, period, day, start_time, end_time, room_occupancy):
                        available_for_all = False
                        break
                
                if available_for_all:
                    assigned_classroom = classroom.room_number
                    # Mark room as occupied for all sessions
                    for session in lecture_tutorial_sessions:
                        time_block = session.block
                        day = time_block.day
                        start_time = time_block.start
                        end_time = time_block.end
                        mark_room_occupied(assigned_classroom, period, day, start_time, end_time, course_code, room_occupancy)
                    break
            
            # If no single room available for all sessions, assign rooms per session
            if not assigned_classroom:
                # Assign a room for each session individually (distribute across multiple rooms)
                session_rooms = []
                for session in lecture_tutorial_sessions:
                    time_block = session.block
                    day = time_block.day
                    start_time = time_block.start
                    end_time = time_block.end
                    
                    # Try to find an available room for this session
                    session_room = None
                    for classroom in suitable_classrooms:
                        if not check_room_conflict(classroom.room_number, period, day, start_time, end_time, room_occupancy):
                            session_room = classroom.room_number
                            mark_room_occupied(session_room, period, day, start_time, end_time, course_code, room_occupancy)
                            break
                    
                    if session_room:
                        session_rooms.append(session_room)
                
                # Use the most common room (or first if all different)
                if session_rooms:
                    from collections import Counter
                    room_counts = Counter(session_rooms)
                    assigned_classroom = room_counts.most_common(1)[0][0]
            
            if assigned_classroom:
                room_assignments[key]["classroom"] = assigned_classroom
                # Also update session.room for all sessions
                for session in lecture_tutorial_sessions:
                    session.room = assigned_classroom
        
        # Assign labs for practicals - ALWAYS assign 2 labs for practical courses
        if practical_sessions:
            # Get all labs sorted by capacity
            labs = [room for room in classrooms 
                    if room.room_type.lower() == 'lab' 
                    and room.capacity >= 40
                    and room.room_number != 'C004']
            labs.sort(key=lambda r: r.capacity)
            
            # Strategy: Try to find 2 labs that can be used across all practical sessions
            # If not possible, assign 2 labs per session and collect unique labs
            all_assigned_labs = set()
            
            # First, try to find labs available for all sessions (preferred)
            labs_available_for_all = []
            for lab in labs:
                available_for_all_sessions = True
                for session in practical_sessions:
                    time_block = session.block
                    day = time_block.day
                    start_time = time_block.start
                    end_time = time_block.end
                    if check_room_conflict(lab.room_number, period, day, start_time, end_time, room_occupancy):
                        available_for_all_sessions = False
                        break
                
                if available_for_all_sessions:
                    labs_available_for_all.append(lab.room_number)
                    if len(labs_available_for_all) >= 2:
                        break
            
            if len(labs_available_for_all) >= 2:
                # Use the same 2 labs for all sessions
                assigned_labs = labs_available_for_all[:2]
                # Mark labs as occupied for all practical sessions
                for lab in assigned_labs:
                    for session in practical_sessions:
                        time_block = session.block
                        day = time_block.day
                        start_time = time_block.start
                        end_time = time_block.end
                        mark_room_occupied(lab, period, day, start_time, end_time, course_code, room_occupancy)
                all_assigned_labs.update(assigned_labs)
            else:
                # Fallback: Assign 2 labs per session, then collect unique labs
                for session in practical_sessions:
                    time_block = session.block
                    day = time_block.day
                    start_time = time_block.start
                    end_time = time_block.end
                    
                    # Find 2 available labs for this session
                    session_labs = []
                    for lab in labs:
                        if lab.room_number in all_assigned_labs:
                            continue  # Skip if already assigned
                        if not check_room_conflict(lab.room_number, period, day, start_time, end_time, room_occupancy):
                            session_labs.append(lab.room_number)
                            mark_room_occupied(lab.room_number, period, day, start_time, end_time, course_code, room_occupancy)
                            if len(session_labs) >= 2:
                                break
                    
                    all_assigned_labs.update(session_labs)
                    
                    # If we've found 2 labs total, we can stop (but continue marking for other sessions)
                    if len(all_assigned_labs) >= 2 and len(session_labs) > 0:
                        # For remaining sessions, try to reuse the same labs
                        for remaining_session in practical_sessions[practical_sessions.index(session) + 1:]:
                            remaining_time_block = remaining_session.block
                            remaining_day = remaining_time_block.day
                            remaining_start = remaining_time_block.start
                            remaining_end = remaining_time_block.end
                            
                            # Try to reuse the same labs
                            for lab in list(all_assigned_labs)[:2]:
                                if not check_room_conflict(lab, period, remaining_day, remaining_start, remaining_end, room_occupancy):
                                    mark_room_occupied(lab, period, remaining_day, remaining_start, remaining_end, course_code, room_occupancy)
                        break
            
            # Ensure we have exactly 2 labs (or as many as we found)
            if all_assigned_labs:
                room_assignments[key]["labs"] = sorted(list(all_assigned_labs))[:2]
                # Debug: Update debug_samples with lab info
                for sample in debug_samples:
                    if sample['key'] == key:
                        sample['labs'] = room_assignments[key]["labs"]
                        sample['has_labs'] = True
                        break
            else:
                # Last resort: assign any available labs (even if not ideal)
                final_labs = []
                for session in practical_sessions:
                    time_block = session.block
                    day = time_block.day
                    for lab in labs:
                        if lab.room_number not in final_labs:
                            start_time = time_block.start
                            end_time = time_block.end
                            if not check_room_conflict(lab.room_number, period, day, start_time, end_time, room_occupancy):
                                final_labs.append(lab.room_number)
                                mark_room_occupied(lab.room_number, period, day, start_time, end_time, course_code, room_occupancy)
                                if len(final_labs) >= 2:
                                    break
                    if len(final_labs) >= 2:
                        break
                if final_labs:
                    room_assignments[key]["labs"] = sorted(final_labs[:2])
                    # Debug: Update debug_samples with lab info
                    for sample in debug_samples:
                        if sample['key'] == key:
                            sample['labs'] = room_assignments[key]["labs"]
                            sample['has_labs'] = True
                            break
    
    # Debug: Print sample keys
    if debug_samples:
        print("\n[PHASE 8 DEBUG] Practical courses found:")
        for sample in debug_samples:
            if sample.get('has_labs'):
                print(f"  {sample['course_code']} ({sample['section']}, {sample['period']}): {sample['practical_count']} practical sessions -> Labs: {sample.get('labs', 'NONE')}")
            else:
                print(f"  {sample['course_code']} ({sample['section']}, {sample['period']}): {sample['practical_count']} practical sessions -> Labs: NOT ASSIGNED")
        
        # Count assignments with labs
        assignments_with_labs = sum(1 for v in room_assignments.values() if v.get('labs'))
        print(f"\n[PHASE 8 DEBUG] Total room assignments: {len(room_assignments)}")
        print(f"[PHASE 8 DEBUG] Assignments with labs: {assignments_with_labs}")
        
        # Print first 10 keys
        sample_keys = list(room_assignments.keys())[:10]
        print(f"[PHASE 8 DEBUG] First 10 keys: {sample_keys}")
    
    return room_assignments


def run_phase8(phase5_sessions: List[ScheduledSession],
               phase7_sessions: List[ScheduledSession],
               combined_sessions: List,
               courses: List[Course],
               sections: List[Section],
               classrooms: List[ClassRoom]) -> Dict[Tuple[str, str, str], Dict[str, any]]:
    """
    Run Phase 8: Assign classrooms to core courses.
    
    Args:
        phase5_sessions: Core course sessions from Phase 5
        phase7_sessions: Remaining course sessions from Phase 7
        combined_sessions: Combined course sessions (for C004 conflict checking only)
        courses: List of all courses
        sections: List of all sections
        classrooms: List of all classrooms
    
    Returns:
        Dictionary mapping (course_code, section, period) to room assignments
    """
    print("=== PHASE 8: CLASSROOM ASSIGNMENT FOR CORE COURSES ===")
    print()
    
    # Step 1: Extract C004 occupancy from combined sessions
    print("Step 1: Extracting C004 occupancy from combined courses...")
    room_occupancy = extract_combined_c004_occupancy(combined_sessions)
    
    c004_count = 0
    for period in room_occupancy:
        if 'C004' in room_occupancy[period]:
            for day in room_occupancy[period]['C004']:
                c004_count += len(room_occupancy[period]['C004'][day])
    
    print(f"  Found {c004_count} C004 sessions from combined courses")
    print()
    
    # Step 2: Assign classrooms to core courses
    print("Step 2: Assigning classrooms to core courses (Phase 5 and Phase 7)...")
    room_assignments = assign_classrooms_to_core_sessions(
        phase5_sessions, phase7_sessions, room_occupancy, 
        classrooms, courses, sections
    )
    
    # Count assignments
    total_assignments = len(room_assignments)
    classroom_assignments = sum(1 for v in room_assignments.values() if v["classroom"])
    lab_assignments = sum(1 for v in room_assignments.values() if v["labs"])
    multi_lab_assignments = sum(1 for v in room_assignments.values() if len(v["labs"]) >= 2)
    
    print(f"  Total course assignments: {total_assignments}")
    print(f"  Classroom assignments: {classroom_assignments}")
    print(f"  Lab assignments: {lab_assignments}")
    print(f"  Multi-lab assignments (2+ labs): {multi_lab_assignments}")
    print()
    
    # DEBUG: Print sample keys to understand key format
    print("DEBUG: Sample Phase 8 room assignment keys:")
    sample_keys = list(room_assignments.keys())[:10]
    for key in sample_keys:
        course_code, section, period = key
        assignment = room_assignments[key]
        labs_str = ', '.join(assignment['labs']) if assignment['labs'] else 'None'
        classroom_str = assignment['classroom'] or 'None'
        print(f"  Key: {key} -> Classroom: {classroom_str}, Labs: {labs_str}")
    if len(room_assignments) > 10:
        print(f"  ... and {len(room_assignments) - 10} more keys")
    print()
    
    # Step 3: Summary
    print("=== PHASE 8 COMPLETED ===")
    print(f"Room assignments completed for {total_assignments} courses")
    print()
    
    return room_assignments

