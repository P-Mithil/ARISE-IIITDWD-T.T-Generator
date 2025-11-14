#!/usr/bin/env python3
"""
Simple debug to check what's in the verification table.
"""

import pandas as pd
import os

def simple_debug():
    """Simple debug of verification tables"""
    
    # Load the latest generated file
    output_dir = "DATA/OUTPUT"
    files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2") and f.endswith(".xlsx")]
    if not files:
        print("ERROR: No generated timetable files found")
        return
    
    latest_file = sorted(files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    print(f"Debugging file: {latest_file}")
    
    # Check specific problematic sheets
    test_sheets = [
        ("DSAI-A Sem5 PreMid", "DSAI", 5),
        ("ECE-A Sem1 PostMid", "ECE", 1)
    ]
    
    for sheet_name, expected_dept, semester in test_sheets:
        print(f"\n--- Sheet: {sheet_name} ---")
        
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
                continue
            
            # Extract verification table
            verification_df = df.iloc[verification_start:].copy()
            verification_df.columns = verification_df.iloc[0]
            verification_df = verification_df.iloc[1:].reset_index(drop=True)
            verification_df = verification_df[verification_df['Code'].notna()]
            
            print(f"Found {len(verification_df)} courses:")
            for _, row in verification_df.iterrows():
                course_code = str(row['Code'])
                course_name = str(row['Course Name'])
                print(f"  {course_code} - {course_name}")
                
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    simple_debug()

