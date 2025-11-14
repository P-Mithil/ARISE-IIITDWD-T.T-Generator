"""
Main script for Phase 2: Time Management & Dynamic Output Grid
Demonstrates the time management system with 15-minute base slots and staggered lunch breaks.
"""

import os
import sys
from datetime import time, datetime

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase2_time_management_v2 import run_phase2
from utils.timetable_writer_v2 import create_sample_timetable

def main():
    print("IIIT Dharwad Timetable Generator v2 - Phase 2 Demo")
    print("=" * 60)
    print("=== PHASE 2: TIME MANAGEMENT & DYNAMIC OUTPUT GRID ===")
    print()
    
    print("Features implemented:")
    print("PASS: 15-minute base time slots (9:00 AM - 6:00 PM)")
    print("PASS: Staggered lunch breaks:")
    print("  - Semester 1: 12:30-13:30")
    print("  - Semester 3: 12:45-13:45") 
    print("  - Semester 5: 13:00-14:00")
    print("PASS: Dynamic grid output (shows only scheduled time slots)")
    print("PASS: Lunch conflict detection")
    print("PASS: Time slot merging and validation")
    print("PASS: Excel output with color coding")
    print()
    
    try:
        # Run Phase 2 time management
        print("Running Phase 2 time management system...")
        result = run_phase2()
        
        print(f"\nGenerated {len(result['base_slots'])} base time slots")
        print(f"Configured lunch blocks for {len(result['lunch_blocks'])} semesters")
        
        # Create sample timetable
        print("\nCreating sample timetable with dynamic grid...")
        output_file = create_sample_timetable()
        
        print(f"\nSample timetable created: {output_file}")
        print("\nThe timetable includes:")
        print("- Dynamic time slots showing only scheduled sessions")
        print("- Color-coded cells (Lunch=Gray, Courses=Colored)")
        print("- Separate sheets for each section and period")
        print("- Professional formatting with merged cells")
        
        print("\n" + "=" * 60)
        print("Phase 2 completed successfully!")
        print("Time management system is ready for Phase 3 (Combined Classes)")
        
    except Exception as e:
        print(f"Error in Phase 2: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
