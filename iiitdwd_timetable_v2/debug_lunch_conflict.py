#!/usr/bin/env python3
"""
Debug lunch time conflict
"""

from datetime import time
from utils.data_models import TimeBlock

def test_lunch_overlap():
    """Test if time blocks overlap with lunch times"""
    
    # Test cases for different semesters
    test_cases = [
        # Semester 1 (12:30-1:30)
        (TimeBlock("Monday", time(12, 0), time(13, 0)), 1, "Should overlap"),
        (TimeBlock("Monday", time(12, 30), time(13, 30)), 1, "Should overlap"),
        (TimeBlock("Monday", time(13, 0), time(14, 0)), 1, "Should overlap"),
        (TimeBlock("Monday", time(11, 0), time(12, 0)), 1, "Should NOT overlap"),
        (TimeBlock("Monday", time(14, 0), time(15, 0)), 1, "Should NOT overlap"),
        
        # Semester 3 (12:45-1:45)
        (TimeBlock("Monday", time(12, 30), time(13, 30)), 3, "Should overlap"),
        (TimeBlock("Monday", time(12, 45), time(13, 45)), 3, "Should overlap"),
        (TimeBlock("Monday", time(13, 0), time(14, 0)), 3, "Should overlap"),
        (TimeBlock("Monday", time(11, 0), time(12, 0)), 3, "Should NOT overlap"),
        (TimeBlock("Monday", time(14, 0), time(15, 0)), 3, "Should NOT overlap"),
        
        # Semester 5 (1:00-2:00)
        (TimeBlock("Monday", time(12, 30), time(13, 30)), 5, "Should overlap"),
        (TimeBlock("Monday", time(13, 0), time(14, 0)), 5, "Should overlap"),
        (TimeBlock("Monday", time(13, 30), time(14, 30)), 5, "Should overlap"),
        (TimeBlock("Monday", time(11, 0), time(12, 0)), 5, "Should NOT overlap"),
        (TimeBlock("Monday", time(15, 0), time(16, 0)), 5, "Should NOT overlap"),
    ]
    
    print("Testing lunch time overlap detection:")
    print("=" * 50)
    
    for time_block, semester, expected in test_cases:
        result = time_block.overlaps_with_lunch(semester)
        status = "✓" if result else "✗"
        print(f"{status} {time_block} (Sem {semester}): {expected} -> {result}")

if __name__ == "__main__":
    test_lunch_overlap()
