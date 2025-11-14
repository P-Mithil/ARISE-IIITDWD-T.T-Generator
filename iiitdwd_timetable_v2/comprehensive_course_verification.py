"""
Comprehensive Course Verification Script
Verifies that all courses have all required sessions scheduled across both periods
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected as run_phase4
from modules_v2.phase5_core_courses import run_phase5, calculate_slots_needed
from modules_v2.phase7_remaining_courses import run_phase7
from utils.data_models import Section

def verify_all_courses():
    """Verify all courses have required sessions scheduled"""
    print("=" * 80)
    print("COMPREHENSIVE COURSE VERIFICATION")
    print("=" * 80)
    print()
    
    # Run all phases
    print("Step 1: Running all phases...")
    courses, classrooms, _ = run_phase1()
    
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
    
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    phase4_result = run_phase4(courses, sections)
    combined_sessions = phase4_result.get('sessions', [])
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    phase7_sessions = run_phase7(courses, sections, classrooms, elective_sessions, combined_sessions, phase5_sessions)
    
    print("\nStep 2: Verifying all courses...")
    print()
    
    # Collect all sessions
    all_sessions = []
    all_sessions.extend(elective_sessions)
    all_sessions.extend(combined_sessions)
    all_sessions.extend(phase5_sessions)
    all_sessions.extend(phase7_sessions)
    
    # Group courses by (code, department, semester) to avoid duplicates
    unique_courses = {}
    for course in courses:
        if not course.is_elective:
            key = (course.code, course.department, course.semester)
            if key not in unique_courses:
                unique_courses[key] = course
    
    # Verify each course
    unsatisfied_courses = []
    satisfied_courses = []
    
    for (code, dept, sem), course in unique_courses.items():
        # Skip combined courses (handled separately)
        if code in ['DS161', 'EC161', 'MA161', 'MA162', 'MA261', 'MA262', 'CS261']:
            continue
        
        # Get required sessions from LTPSC
        if not course.ltpsc:
            continue
        
        slots_needed = calculate_slots_needed(course.ltpsc)
        required_lectures = slots_needed['lectures']
        required_tutorials = slots_needed['tutorials']
        required_practicals = slots_needed['practicals']
        
        # Count scheduled sessions across ALL periods for this section
        scheduled_lectures = 0
        scheduled_tutorials = 0
        scheduled_practicals = 0
        
        # Find sections for this course
        relevant_sections = [s for s in sections if s.program == dept and s.semester == sem]
        
        for section in relevant_sections:
            section_label = f"{section.label}-Sem{sem}"
            
            # Count sessions across both PRE and POST
            for session in all_sessions:
                session_section = None
                if isinstance(session, dict):
                    session_sections = session.get('sections', [])
                    session_section = session_sections[0] if session_sections else ''
                    course_code = session.get('course_code', '').replace('-TUT', '').replace('-LAB', '').split('-')[0]
                    session_type = session.get('session_type', 'L')
                elif hasattr(session, 'section'):
                    session_section = session.section
                    course_code = session.course_code.replace('-TUT', '').replace('-LAB', '')
                    session_type = session.kind if hasattr(session, 'kind') else 'L'
                else:
                    continue
                
                if course_code != code:
                    continue
                
                if section_label not in str(session_section):
                    continue
                
                # Count by session type
                if session_type == 'L' or (not session_type or session_type == ''):
                    scheduled_lectures += 1
                elif session_type == 'T':
                    scheduled_tutorials += 1
                elif session_type == 'P':
                    scheduled_practicals += 1
        
        # Check satisfaction
        lectures_ok = scheduled_lectures >= required_lectures
        tutorials_ok = scheduled_tutorials >= required_tutorials
        practicals_ok = scheduled_practicals >= required_practicals
        
        status = "SATISFIED" if (lectures_ok and tutorials_ok and practicals_ok) else "UNSATISFIED"
        
        if status == "UNSATISFIED":
            unsatisfied_courses.append({
                'code': code,
                'dept': dept,
                'sem': sem,
                'required': (required_lectures, required_tutorials, required_practicals),
                'scheduled': (scheduled_lectures, scheduled_tutorials, scheduled_practicals),
                'ltpsc': course.ltpsc
            })
        else:
            satisfied_courses.append(code)
    
    # Print results
    print(f"Total courses verified: {len(unique_courses)}")
    print(f"Satisfied courses: {len(satisfied_courses)}")
    print(f"Unsatisfied courses: {len(unsatisfied_courses)}")
    print()
    
    if unsatisfied_courses:
        print("UNSATISFIED COURSES:")
        print("-" * 80)
        for course in unsatisfied_courses:
            req_l, req_t, req_p = course['required']
            sched_l, sched_t, sched_p = course['scheduled']
            print(f"{course['code']} ({course['dept']}, Sem{course['sem']}) - LTPSC: {course['ltpsc']}")
            print(f"  Required: L:{req_l}, T:{req_t}, P:{req_p}")
            print(f"  Scheduled: L:{sched_l}, T:{sched_t}, P:{sched_p}")
            print()
    else:
        print("ALL COURSES ARE SATISFIED!")
    
    print("=" * 80)
    return len(unsatisfied_courses) == 0

if __name__ == "__main__":
    verify_all_courses()

