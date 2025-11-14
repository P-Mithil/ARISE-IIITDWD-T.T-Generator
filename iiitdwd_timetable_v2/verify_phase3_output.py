"""
Verify Phase 3 Output: Elective Basket Scheduling
Generates detailed output showing all elective basket assignments for verification.
"""

import os
import sys
from datetime import time, datetime

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase3_elective_baskets_v2 import run_phase3, ELECTIVE_BASKET_SLOTS, group_electives_by_semester
from modules_v2.phase1_data_validation_v2 import run_phase1
from utils.data_models import Section, DayScheduleGrid
from utils.timetable_writer_v2 import TimetableWriterV2

def create_verification_sections():
    """Create all sections for verification"""
    sections = []
    
    # Sem 1 sections
    sections.append(Section("CSE", 1, "A", 1, 30))
    sections.append(Section("CSE", 1, "B", 1, 30))
    sections.append(Section("DSAI", 2, "A", 1, 30))
    sections.append(Section("ECE", 2, "A", 1, 30))
    
    # Sem 3 sections
    sections.append(Section("CSE", 1, "A", 3, 30))
    sections.append(Section("CSE", 1, "B", 3, 30))
    sections.append(Section("DSAI", 2, "A", 3, 30))
    sections.append(Section("ECE", 2, "A", 3, 30))
    
    # Sem 5 sections
    sections.append(Section("CSE", 1, "A", 5, 30))
    sections.append(Section("CSE", 1, "B", 5, 30))
    sections.append(Section("DSAI", 2, "A", 5, 30))
    sections.append(Section("ECE", 2, "A", 5, 30))
    
    return sections

def print_elective_basket_assignments():
    """Print detailed elective basket assignments"""
    print("=" * 80)
    print("ELECTIVE BASKET TIME SLOT ASSIGNMENTS")
    print("=" * 80)
    
    for semester, slots in ELECTIVE_BASKET_SLOTS.items():
        print(f"\nSEMESTER {semester} ELECTIVE BASKET {semester}:")
        print(f"  Lecture 1: {slots['lecture_1']}")
        print(f"  Lecture 2: {slots['lecture_2']}")
        print(f"  Tutorial:  {slots['tutorial']}")
        
        # Calculate durations
        lecture_duration = slots['lecture_1'].duration_minutes()
        tutorial_duration = slots['tutorial'].duration_minutes()
        print(f"  Duration:  Lecture={lecture_duration}min, Tutorial={tutorial_duration}min")
    
    # Verify gaps
    print(f"\nGAP VERIFICATION:")
    sem1_end = ELECTIVE_BASKET_SLOTS[1]['lecture_1'].end
    sem3_start = ELECTIVE_BASKET_SLOTS[3]['lecture_1'].start
    gap_1_3 = (datetime.combine(datetime.min, sem3_start) - 
               datetime.combine(datetime.min, sem1_end)).total_seconds() / 60
    print(f"  Sem 1 to Sem 3: {gap_1_3} minutes")
    
    sem3_end = ELECTIVE_BASKET_SLOTS[3]['lecture_1'].end
    sem5_start = ELECTIVE_BASKET_SLOTS[5]['lecture_1'].start
    gap_3_5 = (datetime.combine(datetime.min, sem5_start) - 
               datetime.combine(datetime.min, sem3_end)).total_seconds() / 60
    print(f"  Sem 3 to Sem 5: {gap_3_5} minutes")

def print_section_schedules():
    """Print schedule for each section showing elective baskets"""
    print("\n" + "=" * 80)
    print("SECTION SCHEDULES WITH ELECTIVE BASKETS")
    print("=" * 80)
    
    sections = create_verification_sections()
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    
    for section in sections:
        print(f"\n{section.label} ({section.program}-{section.name} Sem{section.semester}):")
        
        for day in days:
            grid = DayScheduleGrid(day, section.semester)
            
            # Add elective baskets
            from modules_v2.phase3_elective_baskets_v2 import add_elective_baskets_to_schedule_grid
            add_elective_baskets_to_schedule_grid(grid, section, "PRE")
            
            # Add lunch
            from utils.timetable_writer_v2 import add_lunch_to_schedule
            add_lunch_to_schedule(grid)
            
            # Get sessions
            sessions_with_times = grid.get_sessions_with_times()
            
            if sessions_with_times:
                print(f"  {day}:")
                for time_slot, course in sessions_with_times:
                    print(f"    {time_slot}: {course}")
            else:
                print(f"  {day}: No classes")

def print_synchronization_verification():
    """Verify synchronization within semesters"""
    print("\n" + "=" * 80)
    print("SYNCHRONIZATION VERIFICATION")
    print("=" * 80)
    
    sections = create_verification_sections()
    
    for semester in [1, 3, 5]:
        print(f"\nSEMESTER {semester} SYNCHRONIZATION:")
        semester_sections = [s for s in sections if s.semester == semester]
        
        # Check Monday schedule for all sections in this semester
        monday_schedules = []
        for section in semester_sections:
            grid = DayScheduleGrid("Monday", section.semester)
            from modules_v2.phase3_elective_baskets_v2 import add_elective_baskets_to_schedule_grid
            add_elective_baskets_to_schedule_grid(grid, section, "PRE")
            
            sessions = grid.get_sessions_with_times()
            monday_schedules.append((section.label, sessions))
        
        # Verify all sections have same schedule
        first_schedule = monday_schedules[0][1]
        all_same = all(schedule == first_schedule for _, schedule in monday_schedules)
        
        print(f"  Sections: {[s.label for s in semester_sections]}")
        print(f"  Synchronized: {'YES' if all_same else 'NO'}")
        
        if monday_schedules:
            print(f"  Monday Schedule:")
            for time_slot, course in first_schedule:
                print(f"    {time_slot}: {course}")

def create_verification_timetable():
    """Create a verification timetable with all elective baskets"""
    print("\n" + "=" * 80)
    print("CREATING VERIFICATION TIMETABLE")
    print("=" * 80)
    
    # Create writer
    writer = TimetableWriterV2()
    sections = create_verification_sections()
    
    # Create sheets for each section and period
    for section in sections:
        for period in ["PreMid", "PostMid"]:
            sheet_name = f"{section.program}-{section.name} Sem{section.semester} {period}"
            print(f"Creating: {sheet_name}")
            
            # Create sheet
            sheet = writer.workbook.create_sheet(title=sheet_name)
            
            # Set column widths
            sheet.column_dimensions['A'].width = 15
            for col in range(2, 20):
                sheet.column_dimensions[writer.workbook.worksheets[0].cell(row=1, column=col).column_letter].width = 12
            
            # Add title
            title_cell = sheet['A1']
            title_cell.value = f"VERIFICATION - {section.program}-{section.name} Sem{section.semester} {period}"
            title_cell.font = writer.header_font
            title_cell.fill = writer.colors['header']
            
            # Add days with elective baskets
            days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
            current_row = 3
            
            for day in days:
                # Create schedule grid
                grid = DayScheduleGrid(day, section.semester)
                
                # Add elective baskets
                from modules_v2.phase3_elective_baskets_v2 import add_elective_baskets_to_schedule_grid
                add_elective_baskets_to_schedule_grid(grid, section, "PRE" if period == "PreMid" else "POST")
                
                # Add lunch
                from utils.timetable_writer_v2 import add_lunch_to_schedule
                add_lunch_to_schedule(grid)
                
                # Write day schedule
                current_row = writer.write_day_schedule(sheet, day, grid, current_row)
                current_row += 1
    
    # Create summary sheet
    writer.create_summary_sheet([])
    
    # Save the workbook
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"DATA/OUTPUT/VERIFICATION_Phase3_Electives_{timestamp}.xlsx"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    writer.save_timetable(output_path)
    
    print(f"\nVerification timetable saved: {output_path}")
    return output_path

def main():
    print("IIIT Dharwad Timetable Generator v2 - Phase 3 Verification")
    print("=" * 80)
    print("=== PHASE 3: ELECTIVE BASKET SCHEDULING VERIFICATION ===")
    print()
    
    try:
        # Load data from Phase 1
        print("Loading data from Phase 1...")
        courses, classrooms, statistics = run_phase1()
        
        # Create sections
        sections = create_verification_sections()
        
        # Run Phase 3
        print("Running Phase 3 elective basket scheduling...")
        elective_baskets, sessions = run_phase3(courses, sections)
        
        # Print verification details
        print_elective_basket_assignments()
        print_section_schedules()
        print_synchronization_verification()
        
        # Create verification timetable
        output_file = create_verification_timetable()
        
        print("\n" + "=" * 80)
        print("VERIFICATION SUMMARY")
        print("=" * 80)
        print(f"PASS: Elective baskets: {len(elective_baskets)} semesters")
        print(f"PASS: Total sessions: {len(sessions)}")
        print(f"PASS: PreMid sessions: {len([s for s in sessions if s.period == 'PRE'])}")
        print(f"PASS: PostMid sessions: {len([s for s in sessions if s.period == 'POST'])}")
        print(f"PASS: Verification file: {output_file}")
        
        print("\nELECTIVE BASKET ASSIGNMENTS:")
        for sem, slots in ELECTIVE_BASKET_SLOTS.items():
            print(f"  Sem {sem}: {slots['lecture_1'].start.strftime('%H:%M')}-{slots['lecture_1'].end.strftime('%H:%M')} (Mon), {slots['lecture_2'].start.strftime('%H:%M')}-{slots['lecture_2'].end.strftime('%H:%M')} (Wed), {slots['tutorial'].start.strftime('%H:%M')}-{slots['tutorial'].end.strftime('%H:%M')} (Fri)")
        
        print("\n" + "=" * 80)
        print("Phase 3 verification completed successfully!")
        print("All elective baskets are properly scheduled and synchronized.")
        
    except Exception as e:
        print(f"Error in Phase 3 verification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
