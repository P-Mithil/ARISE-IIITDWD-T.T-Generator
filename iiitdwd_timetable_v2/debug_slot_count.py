#!/usr/bin/env python3
"""
Debug script to count available slots and required slots
"""

from modules_v2.phase4_combined_classes_v2_fixed import get_sequential_slots

def debug_slot_analysis():
    """Analyze slot availability vs requirements"""
    
    # Get all available slots
    base_slots = get_sequential_slots()
    print(f"Total available slots: {len(base_slots)}")
    
    # Calculate required slots with simplified cross-group synchronization
    # We need: 15 unique courses × 2 groups × 3 slots each = 90 slots
    # (Same course uses same slots across periods within each group)
    required_slots = 15 * 2 * 3
    print(f"Required slots: {required_slots}")
    
    print(f"Slots available: {len(base_slots)}")
    print(f"Slots required: {required_slots}")
    print(f"Deficit: {required_slots - len(base_slots)}")
    
    # Show first 10 slots
    print("\nFirst 10 slots:")
    for i, (day, start, end) in enumerate(base_slots[:10]):
        print(f"  {i+1}: {day} {start}-{end}")
    
    # Check for overlaps in our own pool
    print("\nChecking for overlaps in slot pool...")
    overlaps = 0
    for i in range(len(base_slots)):
        for j in range(i+1, len(base_slots)):
            day1, start1, end1 = base_slots[i]
            day2, start2, end2 = base_slots[j]
            
            if day1 == day2:
                # Check if times overlap
                if not (end1 <= start2 or end2 <= start1):
                    overlaps += 1
                    print(f"OVERLAP: {day1} {start1}-{end1} vs {day2} {start2}-{end2}")
    
    print(f"Overlaps found in pool: {overlaps}")

if __name__ == "__main__":
    debug_slot_analysis()
