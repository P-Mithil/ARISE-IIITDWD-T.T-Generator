#!/usr/bin/env python3
"""
Debug fallback logic to see exactly what's happening
"""

from datetime import time
from utils.data_models import TimeBlock
from modules_v2.phase4_combined_classes_v2_fixed import get_sequential_slots

def debug_fallback_logic():
    """Debug the fallback logic in detail"""
    
    print("Testing fallback logic for Semester 1:")
    print("=" * 50)
    
    base_slots = get_sequential_slots()
    print(f"Total base slots: {len(base_slots)}")
    
    # Simulate the fallback logic
    allocated = []
    semester = 1
    
    print("\nFirst 10 slots and their lunch overlap status:")
    for i, (day, start, end) in enumerate(base_slots[:10]):
        time_block = TimeBlock(day, start, end)
        lunch_overlap = time_block.overlaps_with_lunch(semester)
        
        print(f"Slot {i+1}: {time_block} - Lunch overlap: {lunch_overlap}")
        
        if not lunch_overlap and len(allocated) < 3:
            allocated.append(time_block)
            print(f"  -> ADDED to allocated (count: {len(allocated)})")
        elif lunch_overlap:
            print(f"  -> SKIPPED due to lunch overlap")
        else:
            print(f"  -> SKIPPED (already have 3 slots)")
    
    print(f"\nFinal allocated slots ({len(allocated)}):")
    for i, slot in enumerate(allocated):
        print(f"  {i+1}: {slot}")

if __name__ == "__main__":
    debug_fallback_logic()
