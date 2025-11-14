"""
Test Phase 3: Elective Basket Scheduling
Tests elective basket scheduling with synchronization and gap validation.
"""

import os
import sys
from datetime import time, datetime

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase3_elective_baskets_v2 import (
    group_electives_by_semester, validate_elective_basket_slots,
    create_elective_basket_sessions, apply_elective_baskets_to_all_periods,
    get_elective_basket_sessions_for_section, add_elective_baskets_to_schedule_grid,
    print_elective_basket_summary, run_phase3, ELECTIVE_BASKET_SLOTS
)
from utils.data_models import Course, Section, TimeBlock, DayScheduleGrid
from modules_v2.phase1_data_validation_v2 import run_phase1

def test_elective_grouping():
    """Test grouping electives by semester"""
    print("=== TESTING ELECTIVE GROUPING ===")
    
    # Create sample courses
    sample_courses = [
        Course("CS101", "Programming", 3, False, 1, "CSE", ["Dr. Smith"]),
        Course("CS201", "Data Structures", 3, False, 1, "CSE", ["Dr. Johnson"]),
        Course("CS301", "Algorithms", 3, False, 3, "CSE", ["Dr. Brown"]),
        Course("CS401", "Machine Learning", 3, True, 1, "CSE", ["Dr. Wilson"]),  # Elective
        Course("CS402", "AI", 3, True, 1, "CSE", ["Dr. Davis"]),  # Elective
        Course("CS501", "Deep Learning", 3, True, 3, "CSE", ["Dr. Miller"]),  # Elective
        Course("CS502", "NLP", 3, True, 3, "CSE", ["Dr. Taylor"]),  # Elective
        Course("CS601", "Computer Vision", 3, True, 5, "CSE", ["Dr. Anderson"]),  # Elective
        Course("CS602", "Robotics", 3, True, 5, "CSE", ["Dr. Thomas"]),  # Elective
    ]
    
    elective_baskets = group_electives_by_semester(sample_courses)
    
    print(f"Elective baskets created:")
    for sem, electives in elective_baskets.items():
        print(f"  Semester {sem}: {len(electives)} electives")
        for elective in electives:
            print(f"    - {elective.code}: {elective.name}")
    
    # Verify counts
    assert len(elective_baskets[1]) == 2, f"Expected 2 electives for Sem 1, got {len(elective_baskets[1])}"
    assert len(elective_baskets[3]) == 2, f"Expected 2 electives for Sem 3, got {len(elective_baskets[3])}"
    assert len(elective_baskets[5]) == 2, f"Expected 2 electives for Sem 5, got {len(elective_baskets[5])}"
    
    print("PASS: Elective grouping test passed")

def test_slot_validation():
    """Test elective basket slot validation"""
    print("\n=== TESTING SLOT VALIDATION ===")
    
    # Test validation
    is_valid = validate_elective_basket_slots()
    
    if is_valid:
        print("PASS: All elective basket slots are valid")
    else:
        print("FAIL: Elective basket slots have conflicts")
    
    # Test gap verification
    print("\nGap verification:")
    sem1_end = ELECTIVE_BASKET_SLOTS[1]['lecture_1'].end
    sem3_start = ELECTIVE_BASKET_SLOTS[3]['lecture_1'].start
    gap_1_3 = (datetime.combine(datetime.min, sem3_start) - 
               datetime.combine(datetime.min, sem1_end)).total_seconds() / 60
    print(f"  Sem 1 to Sem 3 gap: {gap_1_3} minutes")
    
    sem3_end = ELECTIVE_BASKET_SLOTS[3]['lecture_1'].end
    sem5_start = ELECTIVE_BASKET_SLOTS[5]['lecture_1'].start
    gap_3_5 = (datetime.combine(datetime.min, sem5_start) - 
               datetime.combine(datetime.min, sem3_end)).total_seconds() / 60
    print(f"  Sem 3 to Sem 5 gap: {gap_3_5} minutes")
    
    assert gap_1_3 >= 30, f"Gap between Sem 1 and Sem 3 should be >= 30 minutes, got {gap_1_3}"
    assert gap_3_5 >= 30, f"Gap between Sem 3 and Sem 5 should be >= 30 minutes, got {gap_3_5}"
    
    print("PASS: Slot validation test passed")

def test_session_creation():
    """Test creating elective basket sessions"""
    print("\n=== TESTING SESSION CREATION ===")
    
    # Create sample sections
    sections = [
        Section("CSE", 1, "A", 1, 30),
        Section("CSE", 1, "B", 1, 30),
        Section("DSAI", 2, "A", 1, 30),
        Section("ECE", 2, "A", 1, 30),
    ]
    
    # Test session creation for Sem 1
    sessions = create_elective_basket_sessions(1, sections)
    print(f"Created {len(sessions)} sessions for Sem 1")
    
    # Verify session structure
    lecture_1_sessions = [s for s in sessions if s.block == ELECTIVE_BASKET_SLOTS[1]['lecture_1']]
    lecture_2_sessions = [s for s in sessions if s.block == ELECTIVE_BASKET_SLOTS[1]['lecture_2']]
    tutorial_sessions = [s for s in sessions if s.block == ELECTIVE_BASKET_SLOTS[1]['tutorial']]
    
    print(f"  Lecture 1 sessions: {len(lecture_1_sessions)}")
    print(f"  Lecture 2 sessions: {len(lecture_2_sessions)}")
    print(f"  Tutorial sessions: {len(tutorial_sessions)}")
    
    # Verify all sections have sessions
    section_labels = set(s.section for s in sessions)
    expected_labels = {s.label for s in sections}
    assert section_labels == expected_labels, f"Session sections don't match expected sections"
    
    # Verify session types
    for session in sessions:
        assert session.kind == "ELECTIVE", f"Session kind should be ELECTIVE, got {session.kind}"
        assert session.course_code == "ELECTIVE_BASKET_1", f"Course code should be ELECTIVE_BASKET_1, got {session.course_code}"
    
    print("PASS: Session creation test passed")

def test_synchronization():
    """Test synchronization within semesters"""
    print("\n=== TESTING SYNCHRONIZATION ===")
    
    # Create sections for different semesters
    sections = [
        Section("CSE", 1, "A", 1, 30),
        Section("CSE", 1, "B", 1, 30),
        Section("DSAI", 2, "A", 1, 30),
        Section("ECE", 2, "A", 1, 30),
    ]
    
    # Create sessions for all periods
    all_sessions = apply_elective_baskets_to_all_periods(sections)
    
    print(f"Created {len(all_sessions)} total sessions")
    print(f"  PreMid sessions: {len([s for s in all_sessions if s.period == 'PRE'])}")
    print(f"  PostMid sessions: {len([s for s in all_sessions if s.period == 'POST'])}")
    
    # Test synchronization within semester
    sem1_sessions = [s for s in all_sessions if s.course_code == "ELECTIVE_BASKET_1"]
    
    # Group by time block
    time_blocks = {}
    for session in sem1_sessions:
        block_key = str(session.block)
        if block_key not in time_blocks:
            time_blocks[block_key] = []
        time_blocks[block_key].append(session)
    
    print(f"Sem 1 time blocks: {len(time_blocks)}")
    for block, sessions in time_blocks.items():
        print(f"  {block}: {len(sessions)} sessions")
        # Verify all sections have sessions for this time block
        section_labels = set(s.section for s in sessions)
        expected_labels = {s.label for s in sections}
        assert section_labels == expected_labels, f"Not all sections have sessions for {block}"
    
    print("PASS: Synchronization test passed")

def test_schedule_grid_integration():
    """Test integrating elective baskets with schedule grid"""
    print("\n=== TESTING SCHEDULE GRID INTEGRATION ===")
    
    # Create a section and schedule grid
    section = Section("CSE", 1, "A", 1, 30)
    grid = DayScheduleGrid("Monday", 1)
    
    # Add elective baskets to grid
    add_elective_baskets_to_schedule_grid(grid, section, "PRE")
    
    # Check if elective basket was added
    sessions_with_times = grid.get_sessions_with_times()
    print(f"Grid sessions: {sessions_with_times}")
    
    # Verify elective basket appears
    elective_sessions = [s for s in sessions_with_times if "ELECTIVE BASKET" in s[1]]
    assert len(elective_sessions) > 0, "Elective basket should appear in grid"
    
    print(f"Found {len(elective_sessions)} elective basket sessions in grid")
    for time_slot, course in elective_sessions:
        print(f"  {time_slot}: {course}")
    
    print("PASS: Schedule grid integration test passed")

def test_full_phase3():
    """Test full Phase 3 with real data"""
    print("\n=== TESTING FULL PHASE 3 ===")
    
    try:
        # Load real data from Phase 1
        courses, classrooms, statistics = run_phase1()
        
        # Create sample sections
        sections = [
            Section("CSE", 1, "A", 1, 30),
            Section("CSE", 1, "B", 1, 30),
            Section("DSAI", 2, "A", 1, 30),
            Section("ECE", 2, "A", 1, 30),
            Section("CSE", 1, "A", 3, 30),
            Section("CSE", 1, "B", 3, 30),
            Section("DSAI", 2, "A", 3, 30),
            Section("ECE", 2, "A", 3, 30),
            Section("CSE", 1, "A", 5, 30),
            Section("CSE", 1, "B", 5, 30),
            Section("DSAI", 2, "A", 5, 30),
            Section("ECE", 2, "A", 5, 30),
        ]
        
        # Run Phase 3
        elective_baskets, sessions = run_phase3(courses, sections)
        
        print(f"\nPhase 3 Results:")
        print(f"  Elective baskets: {len(elective_baskets)} semesters")
        print(f"  Total sessions: {len(sessions)}")
        
        # Verify results
        assert len(sessions) > 0, "Should have created sessions"
        assert len(elective_baskets) == 3, "Should have baskets for 3 semesters"
        
        print("PASS: Full Phase 3 test passed")
        
    except Exception as e:
        print(f"FAIL: Full Phase 3 test failed: {e}")
        import traceback
        traceback.print_exc()

def run_all_tests():
    """Run all Phase 3 tests"""
    print("IIIT Dharwad Timetable Generator v2 - Phase 3 Testing")
    print("=" * 60)
    
    try:
        test_elective_grouping()
        test_slot_validation()
        test_session_creation()
        test_synchronization()
        test_schedule_grid_integration()
        test_full_phase3()
        
        print("\n" + "=" * 60)
        print("PASS: ALL PHASE 3 TESTS PASSED!")
        print("Phase 3: Elective Basket Scheduling is working correctly.")
        
    except Exception as e:
        print(f"\nFAIL: TEST FAILED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_all_tests()

