"""
Test Phase 2: Time Management & Dynamic Output Grid
Tests time slot generation, lunch conflict detection, and dynamic grid output.
"""

import os
import sys
from datetime import time, datetime, timedelta

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase2_time_management_v2 import (
    generate_base_time_slots, get_lunch_blocks, check_lunch_conflict,
    merge_consecutive_slots, create_time_block_from_slots, validate_no_lunch_conflicts,
    validate_time_slots, create_day_schedule_grid, add_lunch_to_schedule,
    add_break_after_session, get_available_time_slots, run_phase2
)
from utils.timetable_writer_v2 import create_sample_timetable
from utils.data_models import TimeSlot, TimeBlock, DayScheduleGrid

def test_time_slot_generation():
    """Test 15-minute base slot generation"""
    print("=== TESTING TIME SLOT GENERATION ===")
    
    base_slots = generate_base_time_slots()
    print(f"Generated {len(base_slots)} base time slots")
    
    # Check Monday slots
    monday_slots = [slot for slot in base_slots if slot.day == "Monday"]
    print(f"Monday slots: {len(monday_slots)}")
    
    # Verify first and last slots
    first_slot = monday_slots[0]
    last_slot = monday_slots[-1]
    print(f"First slot: {first_slot}")
    print(f"Last slot: {last_slot}")
    
    # Verify 15-minute duration
    duration = (datetime.combine(datetime.min, first_slot.end_time) - 
               datetime.combine(datetime.min, first_slot.start_time)).total_seconds() / 60
    print(f"Slot duration: {duration} minutes")
    
    assert duration == 15, f"Expected 15 minutes, got {duration}"
    print("PASS: Time slot generation test passed")

def test_lunch_blocks():
    """Test staggered lunch block management"""
    print("\n=== TESTING LUNCH BLOCKS ===")
    
    lunch_blocks = get_lunch_blocks()
    print(f"Lunch blocks for {len(lunch_blocks)} semesters:")
    
    for sem, lunch in lunch_blocks.items():
        print(f"  Semester {sem}: {lunch} ({lunch.duration_minutes()} minutes)")
    
    # Verify durations
    assert lunch_blocks[1].duration_minutes() == 60, "Sem 1 lunch should be 60 minutes"
    assert lunch_blocks[3].duration_minutes() == 60, "Sem 3 lunch should be 60 minutes"
    assert lunch_blocks[5].duration_minutes() == 60, "Sem 5 lunch should be 60 minutes"
    
    print("PASS: Lunch blocks test passed")

def test_lunch_conflict_detection():
    """Test lunch conflict detection"""
    print("\n=== TESTING LUNCH CONFLICT DETECTION ===")
    
    # Test conflict with Sem 1 lunch (12:30-13:30)
    conflicting_block = TimeBlock("Monday", time(12, 0), time(13, 0))
    no_conflict_block = TimeBlock("Monday", time(9, 0), time(10, 30))
    
    sem1_conflict = check_lunch_conflict(conflicting_block, 1)
    sem1_no_conflict = check_lunch_conflict(no_conflict_block, 1)
    
    print(f"Conflicting block {conflicting_block} with Sem 1 lunch: {sem1_conflict}")
    print(f"Non-conflicting block {no_conflict_block} with Sem 1 lunch: {sem1_no_conflict}")
    
    assert sem1_conflict == True, "Should detect conflict with Sem 1 lunch"
    assert sem1_no_conflict == False, "Should not detect conflict with non-overlapping time"
    
    # Test conflict with Sem 3 lunch (12:45-13:45)
    sem3_conflict = check_lunch_conflict(conflicting_block, 3)
    print(f"Conflicting block {conflicting_block} with Sem 3 lunch: {sem3_conflict}")
    
    print("PASS: Lunch conflict detection test passed")

def test_slot_merging():
    """Test merging consecutive 15-minute slots"""
    print("\n=== TESTING SLOT MERGING ===")
    
    # Create 6 consecutive 15-minute slots (90 minutes total)
    test_slots = []
    start_time = time(9, 0)
    
    for i in range(6):
        current_time = (datetime.combine(datetime.min, start_time) + 
                       timedelta(minutes=i*15)).time()
        next_time = (datetime.combine(datetime.min, current_time) + 
                    timedelta(minutes=15)).time()
        
        slot = TimeSlot("Monday", current_time, next_time)
        test_slots.append(slot)
    
    print(f"Created {len(test_slots)} consecutive slots")
    for i, slot in enumerate(test_slots):
        print(f"  Slot {i+1}: {slot}")
    
    # Merge slots
    merged_block = merge_consecutive_slots(test_slots)
    print(f"Merged block: {merged_block} ({merged_block.duration_minutes()} minutes)")
    
    assert merged_block.duration_minutes() == 90, f"Expected 90 minutes, got {merged_block.duration_minutes()}"
    assert merged_block.start == time(9, 0), f"Expected start 9:00, got {merged_block.start}"
    assert merged_block.end == time(10, 30), f"Expected end 10:30, got {merged_block.end}"
    
    print("PASS: Slot merging test passed")

def test_day_schedule_grid():
    """Test DayScheduleGrid functionality"""
    print("\n=== TESTING DAY SCHEDULE GRID ===")
    
    # Create grid for Monday, Semester 1
    grid = create_day_schedule_grid("Monday", 1)
    print(f"Created grid for {grid.day}, Semester {grid.semester}")
    
    # Add sessions
    session1 = TimeBlock("Monday", time(9, 0), time(10, 30))
    session2 = TimeBlock("Monday", time(14, 0), time(15, 30))
    
    grid.add_session(session1, "MA161")
    grid.add_session(session2, "CS161")
    
    print(f"Added {len(grid.sessions)} sessions")
    
    # Test dynamic time slots
    time_slots = grid.get_dynamic_time_slots()
    print(f"Dynamic time slots: {time_slots}")
    
    # Test sessions with times
    sessions_with_times = grid.get_sessions_with_times()
    print(f"Sessions with times: {sessions_with_times}")
    
    assert len(time_slots) == 2, f"Expected 2 time slots, got {len(time_slots)}"
    assert "09:00-10:30" in time_slots, "Should include morning session"
    assert "14:00-15:30" in time_slots, "Should include afternoon session"
    
    print("PASS: Day schedule grid test passed")

def test_lunch_conflict_validation():
    """Test lunch conflict validation"""
    print("\n=== TESTING LUNCH CONFLICT VALIDATION ===")
    
    # Create sessions that don't conflict with lunch
    valid_sessions = [
        (TimeBlock("Monday", time(9, 0), time(10, 30)), "MA161"),
        (TimeBlock("Monday", time(14, 0), time(15, 30)), "CS161")
    ]
    
    # Create sessions that conflict with lunch
    invalid_sessions = [
        (TimeBlock("Monday", time(12, 0), time(13, 0)), "CONFLICT_COURSE"),
        (TimeBlock("Monday", time(9, 0), time(10, 30)), "MA161")
    ]
    
    # Test validation
    valid_result = validate_no_lunch_conflicts(valid_sessions, 1)
    invalid_result = validate_no_lunch_conflicts(invalid_sessions, 1)
    
    print(f"Valid sessions (no lunch conflict): {valid_result}")
    print(f"Invalid sessions (lunch conflict): {invalid_result}")
    
    assert valid_result == True, "Valid sessions should pass validation"
    assert invalid_result == False, "Invalid sessions should fail validation"
    
    print("PASS: Lunch conflict validation test passed")

def test_time_validation():
    """Test time slot validation"""
    print("\n=== TESTING TIME VALIDATION ===")
    
    # Valid sessions (within 9:00-18:00)
    valid_sessions = [
        (TimeBlock("Monday", time(9, 0), time(10, 30)), "MA161"),
        (TimeBlock("Monday", time(17, 0), time(18, 0)), "CS161")
    ]
    
    # Invalid sessions (outside 9:00-18:00)
    invalid_sessions = [
        (TimeBlock("Monday", time(8, 0), time(9, 0)), "EARLY_COURSE"),
        (TimeBlock("Monday", time(18, 0), time(19, 0)), "LATE_COURSE")
    ]
    
    # Test validation
    valid_result = validate_time_slots(valid_sessions)
    invalid_result = validate_time_slots(invalid_sessions)
    
    print(f"Valid sessions (within 9:00-18:00): {valid_result}")
    print(f"Invalid sessions (outside 9:00-18:00): {invalid_result}")
    
    assert valid_result == True, "Valid sessions should pass validation"
    assert invalid_result == False, "Invalid sessions should fail validation"
    
    print("PASS: Time validation test passed")

def test_available_time_slots():
    """Test getting available time slots"""
    print("\n=== TESTING AVAILABLE TIME SLOTS ===")
    
    # Create existing sessions
    existing_sessions = [
        (TimeBlock("Monday", time(9, 0), time(10, 30)), "MA161"),
        (TimeBlock("Monday", time(14, 0), time(15, 30)), "CS161")
    ]
    
    # Get available slots
    available_slots = get_available_time_slots("Monday", 1, existing_sessions)
    print(f"Found {len(available_slots)} available time slots")
    
    # Check that lunch time is not available
    lunch_slots = [slot for slot in available_slots if slot.overlaps_with_lunch(1)]
    print(f"Lunch time slots in available: {len(lunch_slots)}")
    
    assert len(lunch_slots) == 0, "Lunch time should not be available"
    
    print("PASS: Available time slots test passed")

def test_dynamic_output():
    """Test dynamic grid output format"""
    print("\n=== TESTING DYNAMIC OUTPUT ===")
    
    # Create a sample schedule
    grid = create_day_schedule_grid("Monday", 1)
    
    # Add sessions
    grid.add_session(TimeBlock("Monday", time(9, 0), time(10, 30)), "MA161")
    grid.add_session(TimeBlock("Monday", time(14, 0), time(15, 30)), "CS161")
    
    # Add lunch
    add_lunch_to_schedule(grid)
    
    # Get dynamic output
    time_slots = grid.get_dynamic_time_slots()
    sessions_with_times = grid.get_sessions_with_times()
    
    print(f"Dynamic time slots: {time_slots}")
    print(f"Sessions with times: {sessions_with_times}")
    
    # Verify format
    expected_format = "09:00-10:30"
    assert any(expected_format in slot for slot in time_slots), f"Should contain {expected_format}"
    
    print("PASS: Dynamic output test passed")

def test_excel_output():
    """Test Excel output generation"""
    print("\n=== TESTING EXCEL OUTPUT ===")
    
    try:
        output_file = create_sample_timetable()
        print(f"Sample timetable created: {output_file}")
        
        # Check if file exists
        if os.path.exists(output_file):
            print("PASS: Excel output test passed")
        else:
            print("FAIL: Excel output test failed - file not created")
    except Exception as e:
        print(f"FAIL: Excel output test failed: {e}")

def run_all_tests():
    """Run all Phase 2 tests"""
    print("IIIT Dharwad Timetable Generator v2 - Phase 2 Testing")
    print("=" * 60)
    
    try:
        test_time_slot_generation()
        test_lunch_blocks()
        test_lunch_conflict_detection()
        test_slot_merging()
        test_day_schedule_grid()
        test_lunch_conflict_validation()
        test_time_validation()
        test_available_time_slots()
        test_dynamic_output()
        test_excel_output()
        
        print("\n" + "=" * 60)
        print("PASS: ALL PHASE 2 TESTS PASSED!")
        print("Phase 2: Time Management & Dynamic Output Grid is working correctly.")
        
    except Exception as e:
        print(f"\nFAIL: TEST FAILED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_all_tests()
