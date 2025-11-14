#!/usr/bin/env python3
"""
Debug initial allocation to see what's happening
"""

from datetime import time
from utils.data_models import TimeBlock
from modules_v2.phase4_combined_classes_v2_fixed import get_sequential_slots

def debug_initial_allocation():
    """Debug the initial allocation logic"""
    
    print("Testing initial allocation for Semester 1:")
    print("=" * 50)
    
    base_slots = get_sequential_slots()
    _used_time_blocks = []  # Simulate empty used blocks
    allocated = []
    
    print("First 10 slots and their conflict status:")
    for i, (day, start, end) in enumerate(base_slots[:10]):
        candidate_block = TimeBlock(day, start, end)
        
        # Check if this candidate overlaps with ANY used block
        has_conflict = False
        for used_block in _used_time_blocks:
            if candidate_block.overlaps(used_block):
                has_conflict = True
                break
        
        lunch_overlap = candidate_block.overlaps_with_lunch(1)
        
        print(f"Slot {i+1}: {candidate_block}")
        print(f"  - Conflict with used blocks: {has_conflict}")
        print(f"  - Lunch overlap: {lunch_overlap}")
        
        # Only use this slot if it has NO conflicts
        if not has_conflict:
            allocated.append(candidate_block)
            _used_time_blocks.append(candidate_block)
            print(f"  -> ADDED to allocated (count: {len(allocated)})")
        else:
            print(f"  -> SKIPPED due to conflict")
    
    print(f"\nFinal allocated slots ({len(allocated)}):")
    for i, slot in enumerate(allocated):
        lunch_overlap = slot.overlaps_with_lunch(1)
        print(f"  {i+1}: {slot} - Lunch overlap: {lunch_overlap}")

if __name__ == "__main__":
    debug_initial_allocation()
