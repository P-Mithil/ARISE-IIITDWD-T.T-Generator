#!/usr/bin/env python3
"""
Quick verification of current timetable status
"""

import pandas as pd
import os

def main():
    print("=" * 80)
    print("QUICK TIMETABLE VERIFICATION")
    print("=" * 80)
    
    # Check the latest file
    file_path = "../DATA/OUTPUT/ULTIMATE_PERFECT_TIMETABLE.xlsx"
    
    try:
        xl = pd.ExcelFile(file_path)
        print(f"✅ File loaded: {len(xl.sheet_names)} sheets")
        
        # Check combined courses
        print("\n🔗 COMBINED COURSES VERIFICATION:")
        combined_courses = ['DS161', 'EC161', 'MA161', 'MA162']
        
        for course in combined_courses:
            found = False
            for sheet in xl.sheet_names[:4]:  # Check first 4 sheets
                df = pd.read_excel(xl, sheet)
                rows = df[df.iloc[:, 0].astype(str).str.contains(course, na=False)]
                if not rows.empty:
                    status = rows.iloc[0, -1]
                    print(f"  {course}: {status} (in {sheet})")
                    found = True
                    break
            if not found:
                print(f"  {course}: NOT FOUND")
        
        # Check core courses
        print("\n🎯 CORE COURSES VERIFICATION:")
        core_courses = ['CS101', 'CS102', 'CS201', 'CS202', 'CS301', 'CS302', 'CS401', 'CS402']
        found_core = []
        
        for course in core_courses:
            found = False
            for sheet in xl.sheet_names:
                df = pd.read_excel(xl, sheet)
                rows = df[df.iloc[:, 0].astype(str).str.contains(course, na=False)]
                if not rows.empty:
                    status = rows.iloc[0, -1]
                    print(f"  {course}: {status}")
                    found_core.append(course)
                    found = True
                    break
            if not found:
                print(f"  {course}: NOT FOUND")
        
        print(f"\n📊 SUMMARY:")
        print(f"  Combined courses found: {len([c for c in combined_courses if any(c in str(sheet) for sheet in xl.sheet_names)])}")
        print(f"  Core courses found: {len(found_core)}/{len(core_courses)}")
        
        # Check for conflicts
        print(f"\n🔍 CONFLICT CHECK:")
        total_sessions = 0
        for sheet in xl.sheet_names[:3]:
            df = pd.read_excel(xl, sheet)
            sessions = 0
            for col in df.columns:
                for val in df[col].dropna():
                    if isinstance(val, str) and ('L' in val or 'T' in val or 'P' in val):
                        sessions += 1
            total_sessions += sessions
            print(f"  {sheet}: {sessions} sessions")
        
        print(f"  Total sessions: {total_sessions}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()



