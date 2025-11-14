"""
Final Comprehensive Report Generator
Uses actual generation output to create detailed report
"""

import os
import sys
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase5_core_courses import calculate_slots_needed
from generate_24_sheets import generate_24_sheets


def generate_final_report():
    """Generate comprehensive final report"""
    
    print("="*100)
    print("COMPREHENSIVE TIMETABLE GENERATION AND VERIFICATION REPORT")
    print("="*100)
    print(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Step 1: Load data
    print("[STEP 1] Loading course data...")
    courses, classrooms, sections = run_phase1()
    print(f"  [OK] Loaded {len(courses)} courses")
    print(f"  [OK] Loaded {len(classrooms)} classrooms")
    print(f"  [OK] Loaded {len(sections)} sections")
    
    # Step 2: Generate timetable
    print("\n[STEP 2] Generating timetable...")
    print("-"*100)
    try:
        generate_24_sheets()
        print("\n  [OK] Timetable generation completed successfully")
    except Exception as e:
        print(f"\n  ✗ Generation failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 3: Analyze courses
    print("\n[STEP 3] Analyzing courses and LTPSC requirements...")
    print("-"*100)
    
    course_stats = {
        'total': {'total': 0, 'elective': 0, 'combined': 0, 'phase5': 0, 'phase7': 0},
        'by_semester': defaultdict(int),
        'by_department': defaultdict(int)
    }
    
    for course in courses:
        course_stats['total']['total'] += 1
        course_stats['by_semester'][course.semester] += 1
        course_stats['by_department'][course.department] += 1
        
        if course.is_elective:
            course_stats['total']['elective'] += 1
        elif course.is_combined:
            course_stats['total']['combined'] += 1
        elif course.credits > 2:
            course_stats['total']['phase5'] += 1
        else:
            course_stats['total']['phase7'] += 1
    
    print(f"\n[COURSE STATISTICS]")
    print(f"  Total Courses: {course_stats['total']['total']}")
    print(f"    - Elective Courses: {course_stats['total']['elective']}")
    print(f"    - Combined Courses: {course_stats['total']['combined']}")
    print(f"    - Phase 5 Courses (>2 credits): {course_stats['total']['phase5']}")
    print(f"    - Phase 7 Courses (<=2 credits): {course_stats['total']['phase7']}")
    
    print(f"\n  By Semester:")
    for sem in sorted(course_stats['by_semester'].keys()):
        print(f"    - Semester {sem}: {course_stats['by_semester'][sem]} courses")
    
    print(f"\n  By Department:")
    for dept in sorted(course_stats['by_department'].keys()):
        print(f"    - {dept}: {course_stats['by_department'][dept]} courses")
    
    # Step 4: LTPSC Analysis
    print(f"\n[STEP 4] LTPSC Requirements Analysis...")
    print("-"*100)
    
    print(f"\n[LTPSC BREAKDOWN BY COURSE TYPE]")
    
    # Group courses by type
    elective_courses = [c for c in courses if c.is_elective]
    combined_courses = [c for c in courses if c.is_combined and not c.is_elective]
    phase5_courses = [c for c in courses if not c.is_elective and not c.is_combined and c.credits > 2]
    phase7_courses = [c for c in courses if not c.is_elective and not c.is_combined and c.credits <= 2]
    
    def analyze_course_group(group_name, course_list):
        if not course_list:
            return
        
        print(f"\n  {group_name} ({len(course_list)} courses):")
        total_lectures = 0
        total_tutorials = 0
        total_labs = 0
        
        for course in sorted(course_list, key=lambda c: (c.department, c.semester, c.code)):
            slots = calculate_slots_needed(course.ltpsc)
            total_lectures += slots['lectures']
            total_tutorials += slots['tutorials']
            total_labs += slots['practicals']
            
            print(f"    {course.code}: {course.name}")
            print(f"      LTPSC: {course.ltpsc} | Credits: {course.credits}")
            print(f"      Required: {slots['lectures']}L + {slots['tutorials']}T + {slots['practicals']}P")
            if course.credits > 2:
                print(f"      (Full requirement in BOTH PreMid and PostMid)")
            else:
                print(f"      (Full requirement in ONE period - half-semester)")
        
        print(f"\n    Total Requirements: {total_lectures}L + {total_tutorials}T + {total_labs}P")
    
    analyze_course_group("ELECTIVE COURSES", elective_courses)
    analyze_course_group("COMBINED COURSES", combined_courses)
    analyze_course_group("PHASE 5 COURSES (Core >2 credits)", phase5_courses)
    analyze_course_group("PHASE 7 COURSES (Remaining <=2 credits)", phase7_courses)
    
    # Step 5: Section Analysis
    print(f"\n[STEP 5] Section Analysis...")
    print("-"*100)
    
    print(f"\n[SECTIONS]")
    if sections and len(sections) > 0:
        # Check if sections is a list of Section objects or something else
        if hasattr(sections[0], 'program'):
            sections_by_dept = defaultdict(list)
            for section in sections:
                sections_by_dept[section.program].append(section)
            
            for dept in sorted(sections_by_dept.keys()):
                dept_sections = sections_by_dept[dept]
                print(f"\n  {dept} ({len(dept_sections)} sections):")
                for section in sorted(dept_sections, key=lambda s: (s.semester, s.name)):
                    print(f"    - {section.label}: {section.students} students")
        else:
            print(f"  Total sections: {len(sections)}")
    else:
        print("  No sections data available")
    
    # Step 6: Verification Summary
    print(f"\n[STEP 6] Running Verification...")
    print("-"*100)
    
    try:
        from generate_and_verify import main as verify_main
        print("\n  Running comprehensive verification...")
        verify_main()
    except Exception as e:
        print(f"\n  Verification error: {e}")
        import traceback
        traceback.print_exc()
    
    # Final Summary
    print("\n" + "="*100)
    print("FINAL SUMMARY")
    print("="*100)
    
    print(f"\n[OK] Timetable generation completed")
    print(f"[OK] {len(courses)} courses processed")
    print(f"[OK] {len(sections)} sections scheduled")
    print(f"[OK] {len(classrooms)} classrooms available")
    
    # Find Excel file
    output_dir = "DATA/OUTPUT"
    if os.path.exists(output_dir):
        excel_files = [f for f in os.listdir(output_dir) if f.endswith('.xlsx') and 'IIITDWD_24_Sheets' in f]
        if excel_files:
            excel_files.sort(key=lambda f: os.path.getmtime(os.path.join(output_dir, f)), reverse=True)
            latest_file = os.path.join(output_dir, excel_files[0])
            print(f"\n[OK] Excel file generated: {latest_file}")
    
    print("\n" + "="*100)
    print("REPORT COMPLETE")
    print("="*100)


if __name__ == "__main__":
    generate_final_report()

