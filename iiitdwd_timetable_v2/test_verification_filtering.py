#!/usr/bin/env python3
"""
Test script to verify that the verification table filtering is working correctly.
This script will check a few sample sheets to ensure they only show relevant courses.
"""

import pandas as pd
import sys
import os

def test_verification_filtering():
    """Test that verification tables show only relevant courses for each sheet"""
    
    print("=== TESTING VERIFICATION TABLE FILTERING ===")
    
    # Load the latest generated file
    output_dir = "DATA/OUTPUT"
    files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2") and f.endswith(".xlsx")]
    if not files:
        print("ERROR: No generated timetable files found")
        return False
    
    latest_file = sorted(files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    print(f"Testing file: {latest_file}")
    
    # Test a few specific sheets
    test_sheets = [
        ("CSE-A Sem1 PreMid", "CSE", 1, "PreMid"),
        ("CSE-A Sem3 PostMid", "CSE", 3, "PostMid"), 
        ("DSAI-A Sem5 PreMid", "DSAI", 5, "PreMid"),
        ("ECE-A Sem1 PostMid", "ECE", 1, "PostMid")
    ]
    
    all_passed = True
    
    for sheet_name, expected_dept, expected_sem, expected_period in test_sheets:
        print(f"\n--- Testing Sheet: {sheet_name} ---")
        
        try:
            # Read the sheet
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            # Find the verification table (look for "Code" column)
            verification_start = None
            for i, row in df.iterrows():
                if pd.notna(row.iloc[0]) and str(row.iloc[0]).strip() == "Code":
                    verification_start = i
                    break
            
            if verification_start is None:
                print(f"  [FAIL] No verification table found in {sheet_name}")
                all_passed = False
                continue
            
            # Extract verification table
            verification_df = df.iloc[verification_start:].copy()
            verification_df.columns = verification_df.iloc[0]
            verification_df = verification_df.iloc[1:].reset_index(drop=True)
            
            # Filter out empty rows
            verification_df = verification_df[verification_df['Code'].notna()]
            
            print(f"  Found {len(verification_df)} courses in verification table")
            
            # Check that courses are relevant to this sheet
            relevant_courses = []
            irrelevant_courses = []
            
            for _, row in verification_df.iterrows():
                course_code = str(row['Code'])
                
                # Skip elective basket entries
                if 'ELECTIVE_BASKET' in course_code:
                    relevant_courses.append(course_code)
                    continue
                
                # Check if this course should be in this sheet
                is_relevant = False
                
                # Combined courses (DS161, EC161, MA161, MA162, MA261, MA262)
                if course_code in ['DS161', 'EC161', 'MA161', 'MA162', 'MA261', 'MA262']:
                    # These should only appear if scheduled in this period
                    is_relevant = True
                
                # Department-specific courses
                elif course_code.startswith('CS') and expected_dept in ['CSE', 'DSAI']:
                    is_relevant = True
                elif course_code.startswith('DA') and expected_dept == 'DSAI':
                    is_relevant = True
                elif course_code.startswith('EC') and expected_dept == 'ECE':
                    is_relevant = True
                elif course_code.startswith('HS') and expected_dept in ['CSE', 'DSAI', 'ECE']:
                    is_relevant = True
                elif course_code == 'nan' and expected_dept in ['DSAI', 'ECE']:  # Economics/IET
                    is_relevant = True
                
                if is_relevant:
                    relevant_courses.append(course_code)
                else:
                    irrelevant_courses.append(course_code)
            
            print(f"  Relevant courses: {relevant_courses}")
            if irrelevant_courses:
                print(f"  [FAIL] Irrelevant courses found: {irrelevant_courses}")
                all_passed = False
            else:
                print(f"  [PASS] All courses are relevant to {sheet_name}")
                
        except Exception as e:
            print(f"  [ERROR] Failed to test {sheet_name}: {e}")
            all_passed = False
    
    if all_passed:
        print(f"\n[PASS] All verification tables show only relevant courses!")
    else:
        print(f"\n[FAIL] Some verification tables show irrelevant courses")
    
    return all_passed

if __name__ == "__main__":
    success = test_verification_filtering()
    sys.exit(0 if success else 1)
