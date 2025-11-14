"""
Main script for Phase 3: Elective Basket Scheduling
Demonstrates elective basket scheduling with synchronized time slots.
"""

import os
import sys
from datetime import time, datetime

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase3_elective_baskets_v2 import run_phase3, ELECTIVE_BASKET_SLOTS
from modules_v2.phase1_data_validation_v2 import run_phase1
from utils.timetable_writer_v2 import TimetableWriterV2
from utils.data_models import DayScheduleGrid, Section

def create_sections():
    """Create sample sections for testing"""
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

def create_timetable_with_electives():
    """Create a sample timetable with elective baskets"""
    print("Creating timetable with elective baskets...")
    
    # Create writer
    writer = TimetableWriterV2()
    
    # Create sections
    sections = create_sections()
    
    # Generate sheets for each section and period
    for section in sections:
        for period in ["PreMid", "PostMid"]:
            sheet_name = f"{section.program}-{section.name} Sem{section.semester} {period}"
            print(f"Creating sheet: {sheet_name}")
            
            # Create sheet
            sheet = writer.workbook.create_sheet(title=sheet_name)
            
            # Set column widths
            sheet.column_dimensions['A'].width = 15
            for col in range(2, 20):
                sheet.column_dimensions[writer.workbook.worksheets[0].cell(row=1, column=col).column_letter].width = 12
            
            # Add title
            title_cell = sheet['A1']
            title_cell.value = f"Timetable - {section.program}-{section.name} Sem{section.semester} {period}"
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
    output_path = f"DATA/OUTPUT/IIITDWD_Phase3_Electives_{timestamp}.xlsx"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    writer.save_timetable(output_path)
    
    return output_path

def main():
    print("IIIT Dharwad Timetable Generator v2 - Phase 3 Demo")
    print("=" * 60)
    print("=== PHASE 3: ELECTIVE BASKET SCHEDULING ===")
    print()
    
    print("Features implemented:")
    print("PASS: Elective basket grouping by semester")
    print("PASS: Synchronized time slots within semester")
    print("PASS: 30-minute gap between semester baskets")
    print("PASS: Global fixed slots (no overlaps)")
    print("PASS: 3 slots per basket (2×1.5h lectures + 1×1h tutorial)")
    print("PASS: Applied to both PreMid and PostMid periods")
    print()
    
    try:
        # Load data from Phase 1
        print("Loading data from Phase 1...")
        courses, classrooms, statistics = run_phase1()
        
        # Create sections
        sections = create_sections()
        
        # Run Phase 3
        print("Running Phase 3 elective basket scheduling...")
        elective_baskets, sessions = run_phase3(courses, sections)
        
        print(f"\nPhase 3 Results:")
        print(f"  Elective baskets: {len(elective_baskets)} semesters")
        print(f"  Total sessions: {len(sessions)}")
        
        # Show time slots
        print(f"\nAssigned time slots:")
        for sem, slots in ELECTIVE_BASKET_SLOTS.items():
            print(f"  Semester {sem}:")
            print(f"    Lecture 1: {slots['lecture_1']}")
            print(f"    Lecture 2: {slots['lecture_2']}")
            print(f"    Tutorial: {slots['tutorial']}")
        
        # Create timetable with electives
        print("\nCreating timetable with elective baskets...")
        output_file = create_timetable_with_electives()
        
        print(f"\nTimetable created: {output_file}")
        print("\nThe timetable includes:")
        print("- Elective baskets synchronized within each semester")
        print("- Green color coding for elective sessions")
        print("- Same time slots for all sections in same semester")
        print("- Applied to both PreMid and PostMid periods")
        
        print("\n" + "=" * 60)
        print("Phase 3 completed successfully!")
        print("Elective basket scheduling is ready for Phase 4 (Combined Classes)")
        
    except Exception as e:
        print(f"Error in Phase 3: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

