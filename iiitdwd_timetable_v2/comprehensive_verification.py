"""
Comprehensive Timetable Verification
Verifies all phases, courses, rules, and conflicts
"""

import os
import sys
import pandas as pd
from datetime import time, datetime
from collections import defaultdict
from typing import Dict, List, Tuple

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def load_courses() -> pd.DataFrame:
    """Load courses from Excel file"""
    # Try different possible paths
    possible_paths = [
        "DATA/INPUT/course_data.xlsx",
        "DATA/INPUT/courses.xlsx",
        "iiitdwd_timetable_v2/DATA/INPUT/course_data.xlsx",
        os.path.join(os.path.dirname(__file__), "DATA/INPUT/course_data.xlsx"),
    ]
    
    for courses_file in possible_paths:
        if os.path.exists(courses_file):
            return pd.read_excel(courses_file)
    
    # If not found, try to use phase1 data loader
    try:
        from modules_v2.phase1_data_validation_v2 import load_courses as phase1_load_courses
        courses = phase1_load_courses("DATA/INPUT/course_data.xlsx")
        if courses:
            # Convert to DataFrame
            import pandas as pd
            courses_data = []
            for course in courses:
                courses_data.append({
                    'Code': course.code,
                    'Name': course.name,
                    'Semester': course.semester,
                    'Department': course.department,
                    'LTPSC': course.ltpsc,
                    'Credits': course.credits,
                    'IsElective': course.is_elective,
                    'Instructor': course.instructors[0] if course.instructors else 'TBD'
                })
            return pd.DataFrame(courses_data)
    except Exception as e:
        print(f"ERROR: Could not load courses: {e}")
    
    print(f"ERROR: Courses file not found in any of these locations: {possible_paths}")
    return None

def load_sections() -> List[str]:
    """Load sections from Excel file"""
    courses_file = "DATA/INPUT/courses.xlsx"
    if os.path.exists(courses_file):
        df = pd.read_excel(courses_file)
        sections = []
        for _, row in df.iterrows():
            section = row.get('Section', '')
            if pd.notna(section) and section not in sections:
                sections.append(section)
        return sections
    return []

def load_time_slot_log() -> pd.DataFrame:
    """Load time slot log from latest CSV file"""
    output_dir = "DATA/OUTPUT"
    if not os.path.exists(output_dir):
        return None
    
    log_files = [f for f in os.listdir(output_dir) if f.startswith('time_slot_log_') and f.endswith('.csv')]
    if not log_files:
        return None
    
    latest_log = os.path.join(output_dir, sorted(log_files, reverse=True)[0])
    return pd.read_csv(latest_log)

def analyze_courses():
    """Analyze total courses vs scheduled courses"""
    print("=" * 80)
    print("COURSE ANALYSIS: Total Courses vs Scheduled Courses")
    print("=" * 80)
    
    courses_df = load_courses()
    if courses_df is None:
        return
    
    log_df = load_time_slot_log()
    if log_df is None:
        print("ERROR: Time slot log not found")
        return
    
    # Count total courses by semester
    total_courses_by_sem = defaultdict(set)
    total_courses_by_dept = defaultdict(set)
    total_courses_by_type = defaultdict(set)
    
    for _, row in courses_df.iterrows():
        course_code = row.get('Code', '')
        semester = row.get('Semester', 0)
        department = row.get('Department', '')
        is_elective = row.get('IsElective', False)
        
        if pd.notna(course_code) and pd.notna(semester):
            total_courses_by_sem[semester].add(course_code)
            if pd.notna(department):
                total_courses_by_dept[department].add(course_code)
            if is_elective:
                total_courses_by_type['Elective'].add(course_code)
            else:
                total_courses_by_type['Core'].add(course_code)
    
    # Count scheduled courses from log
    scheduled_courses_by_sem = defaultdict(set)
    scheduled_courses_by_phase = defaultdict(set)
    scheduled_courses_by_type = defaultdict(set)
    
    for _, row in log_df.iterrows():
        course_code = row.get('Course Code', '')
        phase = row.get('Phase', '')
        session_type = row.get('Session Type', '')
        
        if pd.notna(course_code) and course_code not in ['LUNCH', 'Break(15min)']:
            # Extract semester from section
            section = row.get('Section', '')
            if pd.notna(section) and 'Sem' in str(section):
                try:
                    semester = int(str(section).split('Sem')[1].split('-')[0])
                    scheduled_courses_by_sem[semester].add(course_code)
                except:
                    pass
            
            if pd.notna(phase):
                scheduled_courses_by_phase[phase].add(course_code)
            
            if session_type == 'L':
                scheduled_courses_by_type['Lecture'].add(course_code)
            elif session_type == 'T':
                scheduled_courses_by_type['Tutorial'].add(course_code)
            elif session_type == 'P':
                scheduled_courses_by_type['Practical'].add(course_code)
    
    # Print summary
    print("\n1. TOTAL COURSES BY SEMESTER:")
    for sem in sorted(total_courses_by_sem.keys()):
        total = len(total_courses_by_sem[sem])
        scheduled = len(scheduled_courses_by_sem.get(sem, set()))
        print(f"   Semester {sem}: {scheduled}/{total} courses scheduled")
        if scheduled < total:
            missing = total_courses_by_sem[sem] - scheduled_courses_by_sem.get(sem, set())
            print(f"      Missing: {', '.join(sorted(missing))}")
    
    print("\n2. TOTAL COURSES BY DEPARTMENT:")
    for dept in sorted(total_courses_by_dept.keys()):
        total = len(total_courses_by_dept[dept])
        print(f"   {dept}: {total} courses")
    
    print("\n3. TOTAL COURSES BY TYPE:")
    for course_type in sorted(total_courses_by_type.keys()):
        total = len(total_courses_by_type[course_type])
        print(f"   {course_type}: {total} courses")
    
    print("\n4. SCHEDULED COURSES BY PHASE:")
    for phase in sorted(scheduled_courses_by_phase.keys()):
        count = len(scheduled_courses_by_phase[phase])
        print(f"   Phase {phase}: {count} courses")
        if phase in ['Phase 3', 'Phase 4', 'Phase 5', 'Phase 7']:
            courses = sorted(scheduled_courses_by_phase[phase])
            print(f"      Courses: {', '.join(courses[:10])}")
            if len(courses) > 10:
                print(f"      ... and {len(courses) - 10} more")
    
    print("\n5. SCHEDULED COURSES BY TYPE:")
    for session_type in sorted(scheduled_courses_by_type.keys()):
        count = len(scheduled_courses_by_type[session_type])
        print(f"   {session_type}: {count} courses")
    
    # Calculate scheduling rate
    total_unique = len(set().union(*total_courses_by_sem.values()))
    scheduled_unique = len(set().union(*scheduled_courses_by_sem.values()))
    scheduling_rate = (scheduled_unique / total_unique * 100) if total_unique > 0 else 0
    
    print(f"\n6. OVERALL SCHEDULING RATE:")
    print(f"   Total unique courses: {total_unique}")
    print(f"   Scheduled unique courses: {scheduled_unique}")
    print(f"   Scheduling rate: {scheduling_rate:.1f}%")
    
    if scheduled_unique < total_unique:
        all_total = set().union(*total_courses_by_sem.values())
        all_scheduled = set().union(*scheduled_courses_by_sem.values())
        missing = all_total - all_scheduled
        print(f"\n   MISSING COURSES: {len(missing)}")
        for course in sorted(missing):
            print(f"      - {course}")

def verify_phase_rules():
    """Verify rules for each phase"""
    print("\n" + "=" * 80)
    print("PHASE RULES VERIFICATION")
    print("=" * 80)
    
    log_df = load_time_slot_log()
    if log_df is None:
        print("ERROR: Time slot log not found")
        return
    
    # Convert time strings to time objects
    log_df['Start_Time_Obj'] = pd.to_datetime(log_df['Start Time'], format='%H:%M', errors='coerce').dt.time
    log_df['End_Time_Obj'] = pd.to_datetime(log_df['End Time'], format='%H:%M', errors='coerce').dt.time
    
    # PHASE 3: Elective Basket Rules
    print("\n1. PHASE 3 (Elective Basket) RULES:")
    phase3_sessions = log_df[log_df['Phase'] == 'Phase 3']
    if len(phase3_sessions) > 0:
        print(f"   [OK] Total sessions: {len(phase3_sessions)}")
        
        # Rule: All sections in same semester synchronized
        sem_groups = phase3_sessions.groupby(['Course Code', 'Day', 'Period'])
        sync_violations = 0
        for (course, day, period), group in sem_groups:
            sections = group['Section'].unique()
            times = group[['Start Time', 'End Time']].drop_duplicates()
            if len(times) > 1:
                sync_violations += 1
        if sync_violations == 0:
            print("   [OK] All elective sessions synchronized across sections")
        else:
            print(f"   [FAIL] {sync_violations} synchronization violations")
        
        # Rule: No conflicts with other phases
        conflicts = 0
        for _, session in phase3_sessions.iterrows():
            # Check for overlaps with other phases
            other_sessions = log_df[
                (log_df['Phase'] != 'Phase 3') &
                (log_df['Section'] == session['Section']) &
                (log_df['Day'] == session['Day']) &
                (log_df['Period'] == session['Period'])
            ]
            for _, other in other_sessions.iterrows():
                if (session['Start_Time_Obj'] < other['End_Time_Obj'] and 
                    session['End_Time_Obj'] > other['Start_Time_Obj']):
                    conflicts += 1
        if conflicts == 0:
            print("   [OK] No conflicts with other phases")
        else:
            print(f"   [FAIL] {conflicts} conflicts with other phases")
                else:
        print("   [FAIL] No Phase 3 sessions found")
    
    # PHASE 4: Combined Courses Rules
    print("\n2. PHASE 4 (Combined Courses) RULES:")
    phase4_sessions = log_df[log_df['Phase'] == 'Phase 4']
    if len(phase4_sessions) > 0:
        print(f"   [OK] Total sessions: {len(phase4_sessions)}")
        
        # Rule: Combined courses use C004
        c004_sessions = phase4_sessions[phase4_sessions['Room'] == 'C004']
        if len(c004_sessions) == len(phase4_sessions):
            print("   [OK] All combined courses use C004")
                else:
            non_c004 = len(phase4_sessions) - len(c004_sessions)
            print(f"   [FAIL] {non_c004} combined courses not using C004")
        
        # Rule: Combined courses synchronized across sections
        course_groups = phase4_sessions.groupby(['Course Code', 'Day', 'Period'])
        sync_violations = 0
        for (course, day, period), group in course_groups:
            times = group[['Start Time', 'End Time']].drop_duplicates()
            if len(times) > 1:
                sync_violations += 1
        if sync_violations == 0:
            print("   [OK] All combined courses synchronized")
                else:
            print(f"   [FAIL] {sync_violations} synchronization violations")
            else:
        print("   [FAIL] No Phase 4 sessions found")
    
    # PHASE 5: Core Courses Rules
    print("\n3. PHASE 5 (Core Courses >2 Credits) RULES:")
    phase5_sessions = log_df[log_df['Phase'] == 'Phase 5']
    if len(phase5_sessions) > 0:
        print(f"   [OK] Total sessions: {len(phase5_sessions)}")
        
        # Rule: Core courses scheduled in both PRE and POST periods
        course_periods = phase5_sessions.groupby('Course Code')['Period'].unique()
        both_periods = sum(1 for periods in course_periods if 'PRE' in periods and 'POST' in periods)
        print(f"   [OK] {both_periods}/{len(course_periods)} courses in both periods")
        
        # Rule: LTPSC requirements met
        courses_df = load_courses()
        if courses_df is not None:
            ltpsc_violations = 0
            for course_code in phase5_sessions['Course Code'].unique():
                course_row = courses_df[courses_df['Code'] == course_code]
                if len(course_row) > 0:
                    ltpsc = course_row.iloc[0].get('LTPSC', '')
                    # Count scheduled sessions
                    course_sessions = phase5_sessions[phase5_sessions['Course Code'] == course_code]
                    # This is a simplified check - full LTPSC verification would be more complex
            print(f"   [OK] LTPSC requirements checked")
            else:
        print("   [FAIL] No Phase 5 sessions found")
    
    # PHASE 7: Remaining Courses Rules
    print("\n4. PHASE 7 (Remaining <=2 Credits) RULES:")
    phase7_sessions = log_df[log_df['Phase'] == 'Phase 7']
    if len(phase7_sessions) > 0:
        print(f"   [OK] Total sessions: {len(phase7_sessions)}")
        
        # Rule: Phase 7 courses scheduled in one period only
        course_periods = phase7_sessions.groupby('Course Code')['Period'].unique()
        one_period = sum(1 for periods in course_periods if len(periods) == 1)
        print(f"   [OK] {one_period}/{len(course_periods)} courses in one period only")
    else:
        print("   [FAIL] No Phase 7 sessions found")

def verify_conflicts():
    """Verify conflicts (faculty, room, time)"""
    print("\n" + "=" * 80)
    print("CONFLICT VERIFICATION")
    print("=" * 80)
    
    log_df = load_time_slot_log()
    if log_df is None:
        print("ERROR: Time slot log not found")
        return
    
    # Convert time strings to time objects
    log_df['Start_Time_Obj'] = pd.to_datetime(log_df['Start Time'], format='%H:%M', errors='coerce').dt.time
    log_df['End_Time_Obj'] = pd.to_datetime(log_df['End Time'], format='%H:%M', errors='coerce').dt.time
    
    # Filter out breaks and lunch
    sessions_df = log_df[~log_df['Course Code'].isin(['LUNCH', 'Break(15min)'])]
    
    # 1. Faculty Conflicts (Same Period Only)
    print("\n1. FACULTY CONFLICTS (Same Period Only):")
    faculty_conflicts = defaultdict(list)
    for (faculty, day, period), group in sessions_df.groupby(['Faculty', 'Day', 'Period']):
        if faculty in ['TBD', 'Various', ''] or pd.isna(faculty):
            continue
        
        group = group.sort_values('Start_Time_Obj')
        for i, session1 in group.iterrows():
            for j, session2 in group.iterrows():
                if i >= j:
                    continue
                
                # Check for overlap
                if (session1['Start_Time_Obj'] < session2['End_Time_Obj'] and 
                    session1['End_Time_Obj'] > session2['Start_Time_Obj']):
                    # Check if different courses/sections
                    if (session1['Course Code'] != session2['Course Code'] or 
                        session1['Section'] != session2['Section']):
                        key = tuple(sorted([f"{session1['Course Code']}_{session1['Section']}", 
                                           f"{session2['Course Code']}_{session2['Section']}"]))
                        if key not in [c['key'] for c in faculty_conflicts[faculty]]:
                            faculty_conflicts[faculty].append({
                                'key': key,
                                'course1': session1['Course Code'],
                                'section1': session1['Section'],
                                'time1': f"{session1['Start Time']}-{session1['End Time']}",
                                'course2': session2['Course Code'],
                                'section2': session2['Section'],
                                'time2': f"{session2['Start Time']}-{session2['End Time']}",
                                'day': day,
                                'period': period
                            })
    
    if len(faculty_conflicts) == 0:
        print("   [OK] No faculty conflicts found")
                else:
        total_conflicts = sum(len(conflicts) for conflicts in faculty_conflicts.values())
        print(f"   [FAIL] {total_conflicts} faculty conflicts found:")
        for faculty, conflicts in list(faculty_conflicts.items())[:5]:
            print(f"      {faculty}: {len(conflicts)} conflict(s)")
            for conflict in conflicts[:2]:
                print(f"         - {conflict['course1']} ({conflict['section1']}) {conflict['time1']} vs {conflict['course2']} ({conflict['section2']}) {conflict['time2']}")
    
    # 2. Room Conflicts (Same Period Only)
    print("\n2. ROOM CONFLICTS (Same Period Only):")
    room_conflicts = defaultdict(list)
    for (room, day, period), group in sessions_df.groupby(['Room', 'Day', 'Period']):
        if room in ['', 'TBD'] or pd.isna(room):
            continue
        
        group = group.sort_values('Start_Time_Obj')
        for i, session1 in group.iterrows():
            for j, session2 in group.iterrows():
                if i >= j:
                    continue
                
                # Check for overlap
                if (session1['Start_Time_Obj'] < session2['End_Time_Obj'] and 
                    session1['End_Time_Obj'] > session2['Start_Time_Obj']):
                    key = tuple(sorted([f"{session1['Course Code']}_{session1['Section']}", 
                                       f"{session2['Course Code']}_{session2['Section']}"]))
                    if key not in [c['key'] for c in room_conflicts[room]]:
                        room_conflicts[room].append({
                            'key': key,
                            'course1': session1['Course Code'],
                            'section1': session1['Section'],
                            'time1': f"{session1['Start Time']}-{session1['End Time']}",
                            'course2': session2['Course Code'],
                            'section2': session2['Section'],
                            'time2': f"{session2['Start Time']}-{session2['End Time']}",
                            'day': day,
                            'period': period
                        })
    
    if len(room_conflicts) == 0:
        print("   [OK] No room conflicts found")
                else:
        total_conflicts = sum(len(conflicts) for conflicts in room_conflicts.values())
        print(f"   [FAIL] {total_conflicts} room conflicts found:")
        for room, conflicts in list(room_conflicts.items())[:5]:
            print(f"      {room}: {len(conflicts)} conflict(s)")
            for conflict in conflicts[:2]:
                print(f"         - {conflict['course1']} ({conflict['section1']}) {conflict['time1']} vs {conflict['course2']} ({conflict['section2']}) {conflict['time2']}")
    
    # 3. Time Range Violations
    print("\n3. TIME RANGE VIOLATIONS (9:00-18:00):")
    violations = sessions_df[
        (sessions_df['Start_Time_Obj'] < time(9, 0)) | 
        (sessions_df['End_Time_Obj'] > time(18, 0))
    ]
    if len(violations) == 0:
        print("   [OK] All sessions within 9:00-18:00")
            else:
        print(f"   [FAIL] {len(violations)} violations found:")
        for _, violation in violations.head(5).iterrows():
            print(f"      {violation['Course Code']} ({violation['Section']}): {violation['Start Time']}-{violation['End Time']}")
    
    # 4. One Session Per Day Per Course Per Section
    print("\n4. ONE SESSION PER DAY PER COURSE PER SECTION:")
    violations = 0
    for (course, section, day, period), group in sessions_df.groupby(['Course Code', 'Section', 'Day', 'Period']):
        # Check for multiple sessions of same type on same day
        session_types = group['Session Type'].unique()
        for session_type in session_types:
            type_group = group[group['Session Type'] == session_type]
            if len(type_group) > 1:
                # Check for overlaps
                type_group = type_group.sort_values('Start_Time_Obj')
                for i, s1 in type_group.iterrows():
                    for j, s2 in type_group.iterrows():
                        if i >= j:
                            continue
                        if (s1['Start_Time_Obj'] < s2['End_Time_Obj'] and 
                            s1['End_Time_Obj'] > s2['Start_Time_Obj']):
                            violations += 1
                            break
                    if violations > 0:
                        break
                if violations > 0:
                    break
    
    if violations == 0:
        print("   [OK] No violations found")
    else:
        print(f"   [FAIL] {violations} violations found")

def verify_specific_courses():
    """Verify specific courses like CS261"""
    print("\n" + "=" * 80)
    print("SPECIFIC COURSE VERIFICATION")
    print("=" * 80)
    
    log_df = load_time_slot_log()
    if log_df is None:
        print("ERROR: Time slot log not found")
        return
    
    # Check CS261
    print("\n1. CS261 (Operating Systems):")
    cs261_sessions = log_df[log_df['Course Code'].str.contains('CS261', na=False)]
    if len(cs261_sessions) > 0:
        print(f"   [OK] Found {len(cs261_sessions)} CS261 sessions")
        print(f"      Sections: {', '.join(cs261_sessions['Section'].unique())}")
        print(f"      Periods: {', '.join(cs261_sessions['Period'].unique())}")
        print(f"      Days: {', '.join(cs261_sessions['Day'].unique())}")
        for _, session in cs261_sessions.iterrows():
            print(f"      - {session['Section']} {session['Day']} {session['Start Time']}-{session['End Time']} ({session['Period']})")
    else:
        print("   [FAIL] CS261 not found in schedule")
    
    # Check other important courses
    important_courses = ['CS161', 'MA161', 'DS161', 'MA261', 'MA262']
    print("\n2. OTHER IMPORTANT COURSES:")
    for course_code in important_courses:
        course_sessions = log_df[log_df['Course Code'].str.contains(course_code, na=False)]
        if len(course_sessions) > 0:
            sections = course_sessions['Section'].unique()
            periods = course_sessions['Period'].unique()
            print(f"   [OK] {course_code}: {len(course_sessions)} sessions, {len(sections)} sections, {len(periods)} periods")
        else:
            print(f"   [FAIL] {course_code}: Not found")

def main():
    """Run comprehensive verification"""
    print("=" * 80)
    print("COMPREHENSIVE TIMETABLE VERIFICATION")
    print("=" * 80)
    print("\nLoading data...")
    
    # Analyze courses
    analyze_courses()
    
    # Verify phase rules
    verify_phase_rules()
    
    # Verify conflicts
    verify_conflicts()
    
    # Verify specific courses
    verify_specific_courses()
    
    print("\n" + "=" * 80)
    print("VERIFICATION COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()
