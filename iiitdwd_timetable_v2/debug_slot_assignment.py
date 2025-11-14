#!/usr/bin/env python3
"""
Debug slot assignment to see what time slots are being assigned
"""

from datetime import time
from utils.data_models import TimeBlock
from modules_v2.phase4_combined_classes_v2_fixed import get_sequential_slots

def debug_slot_assignment():
    """Debug what time slots are being assigned"""
    
    print("First 10 slots from get_sequential_slots():")
    print("=" * 50)
    
    base_slots = get_sequential_slots()
    
    for i, (day, start, end) in enumerate(base_slots[:10]):
        time_block = TimeBlock(day, start, end)
        
        # Check lunch overlaps for all semesters
        sem1_overlap = time_block.overlaps_with_lunch(1)
        sem3_overlap = time_block.overlaps_with_lunch(3)
        sem5_overlap = time_block.overlaps_with_lunch(5)
        
        print(f"Slot {i+1}: {time_block}")
        print(f"  - Sem 1 lunch overlap: {sem1_overlap}")
        print(f"  - Sem 3 lunch overlap: {sem3_overlap}")
        print(f"  - Sem 5 lunch overlap: {sem5_overlap}")
        print()

if __name__ == "__main__":
    debug_slot_assignment()
