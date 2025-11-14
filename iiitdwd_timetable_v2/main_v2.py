#!/usr/bin/env python3
"""
IIIT Dharwad Timetable Generator v2
Phase 1: Data Validation & Statistics
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1

def main():
    """Main entry point for Phase 1"""
    try:
        print("Starting IIIT Dharwad Timetable Generator v2 - Phase 1")
        print("=" * 60)
        
        # Run Phase 1
        courses, classrooms, statistics = run_phase1()
        
        print("\n" + "=" * 60)
        print("Phase 1 completed successfully!")
        print(f"Processed {len(courses)} courses and {len(classrooms)} classrooms")
        print("Statistics saved to DATA/OUTPUT/phase1_statistics.txt")
        
    except Exception as e:
        print(f"Error in Phase 1: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

