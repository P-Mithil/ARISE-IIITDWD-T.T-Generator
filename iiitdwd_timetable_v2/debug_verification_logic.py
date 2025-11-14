#!/usr/bin/env python3
"""
Debug the verification table logic to understand why wrong courses are showing up.
"""

import pandas as pd
import os

def debug_verification_logic():
    """Debug the verification table logic"""
    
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
        
        # Now let's check what should be there
        print(f"\nExpected for ECE-A Sem1 PostMid:")
        print("  - ELECTIVE_BASKET_SEM1 (elective basket)")
        print("  - CS161 (ECE department, 4 credits)")
        print("  - Economics/IET (ECE department, 3 credits)")
        print("  - Should NOT have CSE or DSAI courses")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_verification_logic()

