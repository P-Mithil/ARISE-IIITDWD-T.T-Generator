#!/usr/bin/env python3
"""
Debug detailed slot assignment to see exactly what's happening
"""

from datetime import time
from utils.data_models import TimeBlock
from modules_v2.phase4_combined_classes_v2_fixed import get_sequential_slots, allocate_unique_slots_for_course

def debug_detailed_slot_assignment():
    """Debug what time slots are being assigned in detail"""
    
    print("Testing slot assignment for MA161_1_Group1:")
    print("=" * 50)
    
    # Initialize global variables
    import modules_v2.phase4_combined_classes_v2_fixed as phase4
    phase4._allocated_slots = {}
    phase4._used_time_blocks = []
    phase4._slot_counter = 0
    
    # Test the allocation function directly
    try:
        result = allocate_unique_slots_for_course("MA161_1_Group1", 1)
        print("Allocation successful!")
        print(f"Lecture 1: {result['lecture_1']}")
        print(f"Lecture 2: {result['lecture_2']}")
        print(f"Tutorial: {result['tutorial']}")
        
        # Check lunch overlaps
        print("\nLunch overlap checks:")
        print(f"Lecture 1 overlaps with lunch: {result['lecture_1'].overlaps_with_lunch(1)}")
        print(f"Lecture 2 overlaps with lunch: {result['lecture_2'].overlaps_with_lunch(1)}")
        print(f"Tutorial overlaps with lunch: {result['tutorial'].overlaps_with_lunch(1)}")
        
    except Exception as e:
        print(f"Allocation failed: {e}")

if __name__ == "__main__":
    debug_detailed_slot_assignment()
