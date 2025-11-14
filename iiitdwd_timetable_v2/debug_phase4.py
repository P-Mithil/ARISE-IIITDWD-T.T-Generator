#!/usr/bin/env python3
"""
Debug Phase 4 to see what's happening with combined course scheduling
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected

def debug_phase4():
    print("=== DEBUGGING PHASE 4 ===")
    
    # Run Phase 1
    courses, classrooms, statistics = run_phase1()
    
    # Run Phase 4
    result = run_phase4_corrected(courses, [])
    
    print("\n=== PHASE 4 SCHEDULE ===")
    for semester, data in result['schedule'].items():
        print(f"\nSemester {semester}:")
        
        if 'premid' in data:
            print(f"  PreMid courses: {data['premid']['courses']}")
            print(f"  PreMid slots: {len(data['premid']['slots'])}")
            for i, slot in enumerate(data['premid']['slots']):
                print(f"    Slot {i}: {slot}")
        
        if 'postmid' in data:
            print(f"  PostMid courses: {data['postmid']['courses']}")
            print(f"  PostMid slots: {len(data['postmid']['slots'])}")
            for i, slot in enumerate(data['postmid']['slots']):
                print(f"    Slot {i}: {slot}")

if __name__ == "__main__":
    debug_phase4()



