#!/usr/bin/env python3
"""
Simple Phase Verification Script
Verifies the current timetable output for all phases and core courses
"""

import pandas as pd
import os
from collections import defaultdict
import math

def verify_timetable_output():
    """Verify the current timetable output file"""
    print("=" * 80)
    print("COMPREHENSIVE TIMETABLE VERIFICATION")
    print("=" * 80)
    
    # Find the latest output file
    output_dir = "../DATA/OUTPUT"
    if not os.path.exists(output_dir):
        output_dir = "DATA/OUTPUT"
    
    # Get the latest file
    files = [f for f in os.listdir(output_dir) if f.endswith('.xlsx') and 'IIITDWD_24_Sheets' in f]
    if not files:
        print("❌ No timetable output files found")
        return
    
    latest_file = sorted(files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    print(f"📁 Analyzing: {latest_file}")
    
    try:
        xl = pd.ExcelFile(file_path)
        print(f"✅ File loaded successfully with {len(xl.sheet_names)} sheets")
        
        # Verify each sheet
        total_sessions = 0
        combined_courses_found = set()
        core_courses_found = set()
        elective_courses_found = set()
        
        for sheet_name in xl.sheet_names:
            if 'sem' in sheet_name.lower():
                print(f"\n--- {sheet_name} ---")
                df = pd.read_excel(xl, sheet_name)
                
                # Check verification table (usually at the bottom)
                verification_start = None
                for i, row in df.iterrows():
                    if pd.notna(row.iloc[0]) and 'Course Code' in str(row.iloc[0]):
                        verification_start = i
                        break
                
                if verification_start is not None:
                    print(f"📊 Verification table found at row {verification_start}")
                    
                    # Analyze verification table
                    for i in range(verification_start + 1, len(df)):
                        row = df.iloc[i]
                        if pd.isna(row.iloc[0]) or row.iloc[0] == '':
                            break
                            
                        course_code = str(row.iloc[0])
                        if course_code in ['Course Code', 'Elective Name', 'NaN', 'nan']:
                            continue
                            
                        # Check if it's a combined course
                        if course_code in ['DS161', 'EC161', 'MA161', 'MA162', 'MA261', 'MA262']:
                            combined_courses_found.add(course_code)
                            status = row.iloc[-1] if len(row) > 8 else 'UNKNOWN'
                            print(f"  🔗 {course_code}: {status}")
                            
                        # Check if it's a core course
                        elif course_code.startswith('CS') and len(course_code) == 5:
                            core_courses_found.add(course_code)
                            status = row.iloc[-1] if len(row) > 8 else 'UNKNOWN'
                            print(f"  🎯 {course_code}: {status}")
                            
                        # Check if it's an elective
                        elif 'ELECTIVE' in course_code or course_code.startswith('HS') or course_code.startswith('DA'):
                            elective_courses_found.add(course_code)
                            status = row.iloc[-1] if len(row) > 8 else 'UNKNOWN'
                            print(f"  🎨 {course_code}: {status}")
                
                # Count sessions in the grid
                grid_sessions = 0
                for col in df.columns:
                    for val in df[col].dropna():
                        if isinstance(val, str) and ('L' in val or 'T' in val or 'P' in val):
                            grid_sessions += 1
                
                total_sessions += grid_sessions
                print(f"  📈 Grid sessions: {grid_sessions}")
        
        # Summary
        print("\n" + "=" * 80)
        print("VERIFICATION SUMMARY")
        print("=" * 80)
        print(f"📊 Total sheets analyzed: {len(xl.sheet_names)}")
        print(f"📈 Total sessions in grids: {total_sessions}")
        print(f"🔗 Combined courses found: {len(combined_courses_found)} - {sorted(combined_courses_found)}")
        print(f"🎯 Core courses found: {len(core_courses_found)} - {sorted(core_courses_found)}")
        print(f"🎨 Elective courses found: {len(elective_courses_found)} - {sorted(elective_courses_found)}")
        
        # Check for missing core courses
        expected_core = ['CS101', 'CS102', 'CS201', 'CS202', 'CS301', 'CS302', 'CS401', 'CS402']
        missing_core = [c for c in expected_core if c not in core_courses_found]
        if missing_core:
            print(f"❌ Missing core courses: {missing_core}")
        else:
            print("✅ All expected core courses found")
        
        # Check combined courses
        expected_combined = ['DS161', 'EC161', 'MA161', 'MA162', 'MA261', 'MA262']
        missing_combined = [c for c in expected_combined if c not in combined_courses_found]
        if missing_combined:
            print(f"❌ Missing combined courses: {missing_combined}")
        else:
            print("✅ All expected combined courses found")
            
        return True
        
    except Exception as e:
        print(f"❌ Error analyzing file: {e}")
        return False

def verify_specific_sheet():
    """Verify a specific sheet in detail"""
    print("\n" + "=" * 80)
    print("DETAILED SHEET VERIFICATION")
    print("=" * 80)
    
    # Check CSE-A Sem1 PreMid specifically
    output_dir = "../DATA/OUTPUT"
    if not os.path.exists(output_dir):
        output_dir = "DATA/OUTPUT"
    
    files = [f for f in os.listdir(output_dir) if f.endswith('.xlsx') and 'IIITDWD_24_Sheets' in f]
    if not files:
        print("❌ No timetable output files found")
        return
    
    latest_file = sorted(files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    
    try:
        xl = pd.ExcelFile(file_path)
        
        # Check CSE-A Sem1 PreMid
        sheet_name = 'CSEA_sem1_premid'
        if sheet_name in xl.sheet_names:
            print(f"📋 Analyzing {sheet_name} in detail...")
            df = pd.read_excel(xl, sheet_name)
            
            # Look for combined courses in the verification table
            print("\n🔍 Looking for combined courses (DS161, EC161)...")
            for i, row in df.iterrows():
                if pd.notna(row.iloc[0]):
                    course_code = str(row.iloc[0])
                    if course_code in ['DS161', 'EC161']:
                        print(f"Found {course_code}:")
                        print(f"  Row {i}: {row.tolist()}")
                        
        else:
            print(f"❌ Sheet {sheet_name} not found")
            print(f"Available sheets: {xl.sheet_names[:5]}...")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Main verification function"""
    print("SIMPLE TIMETABLE VERIFICATION")
    print("=" * 80)
    
    # Verify overall timetable
    success = verify_timetable_output()
    
    if success:
        # Verify specific sheet
        verify_specific_sheet()
    
    print("\n" + "=" * 80)
    print("VERIFICATION COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()



