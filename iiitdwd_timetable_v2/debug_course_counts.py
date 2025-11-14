#!/usr/bin/env python3
"""
Debug the course_counts logic to understand why wrong courses are being included.
"""

import pandas as pd
import os

def debug_course_counts():
    """Debug the course_counts logic"""
    
    # Load the latest generated file
    output_dir = "DATA/OUTPUT"
    files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2") and f.endswith(".xlsx")]
    if not files:
        print("ERROR: No generated timetable files found")
        return
    
    latest_file = sorted(files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    print(f"Debugging file: {latest_file}")
    
    # Check the problematic ECE sheet
    sheet_name = "ECE-A Sem1 PostMid"
    print(f"\n--- Debugging sheet: {sheet_name} ---")
    
    try:
        df = pd.read_excel(file_path, sheet_name=sheet_name)
        
        # Find verification table
        verification_start = None
        for i, row in df.iterrows():
            if pd.notna(row.iloc[0]) and str(row.iloc[0]).strip() == "Code":
                verification_start = i
                break
        
        if verification_start is None:
            print("No verification table found")
            return
        
        # Extract verification table
        verification_df = df.iloc[verification_start:].copy()
        verification_df.columns = verification_df.iloc[0]
        verification_df = verification_df.iloc[1:].reset_index(drop=True)
        verification_df = verification_df[verification_df['Code'].notna()]
        
        print(f"Found {len(verification_df)} courses in verification table:")
        for _, row in verification_df.iterrows():
            course_code = str(row['Code'])
            course_name = str(row['Course Name'])
            print(f"  {course_code} - {course_name}")
        
        # The issue is that CS161 appears 3 times, which means the course_counts
        # is including CS161 from all departments (CSE, DSAI, ECE)
        # This suggests that the Phase 5 session processing is not filtering correctly
        
        print(f"\nAnalysis:")
        print(f"  - CS161 appears 3 times (should be 1)")
        print(f"  - This means course_counts['CS161'] exists")
        print(f"  - But the filtering logic is not working correctly")
        print(f"  - The issue is likely in the Phase 5 session processing")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_course_counts()

