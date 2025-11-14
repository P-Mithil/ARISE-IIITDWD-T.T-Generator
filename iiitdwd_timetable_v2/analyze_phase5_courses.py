"""
Analyze Phase 5 courses (credits > 2, core, non-combined) by semester and branch
"""
import pandas as pd
from collections import defaultdict

# Read course data
df = pd.read_excel(r'D:\NO T.T\DATA\INPUT\course_data.xlsx')

# Filter for odd semesters and relevant departments
df = df[df['Semester'].isin([1, 3, 5])]
df = df[df['Department'].isin(['CSE', 'DSAI', 'ECE'])]

# Filter for core courses (not electives)
df = df[df['Elective (Yes/No)'].str.lower() != 'yes']

# Filter for credits > 2
df = df[df['Credits'] > 2]

# Parse instructors to count faculty
def count_faculty(instructor_string):
    if pd.isna(instructor_string):
        return 0
    return len([x.strip() for x in str(instructor_string).split(',') if x.strip()])

df['num_faculty'] = df['Instructor'].apply(count_faculty)

# Identify combined courses (credits <= 2, single instructor) - these are already handled in Phase 4
# Phase 5 should exclude these
# But our filter already excludes them since we're looking at credits > 2

print("=" * 80)
print("PHASE 5 COURSES ANALYSIS (Credits > 2, Core, Non-Combined)")
print("=" * 80)
print()

# Overall summary
print(f"Total Phase 5 courses to schedule: {len(df)}")
print()

# Group by semester
print("=" * 80)
print("BREAKDOWN BY SEMESTER")
print("=" * 80)
for sem in [1, 3, 5]:
    sem_df = df[df['Semester'] == sem]
    print(f"\nSemester {sem}: {len(sem_df)} courses")
    print("-" * 40)
    
    # Group by department
    for dept in ['CSE', 'DSAI', 'ECE']:
        dept_df = sem_df[sem_df['Department'] == dept]
        if len(dept_df) > 0:
            print(f"  {dept}: {len(dept_df)} courses")
            
            # Further breakdown by faculty count
            single_faculty = dept_df[dept_df['num_faculty'] == 1]
            multi_faculty = dept_df[dept_df['num_faculty'] >= 2]
            
            if len(single_faculty) > 0:
                print(f"    - Single faculty: {len(single_faculty)} courses")
            if len(multi_faculty) > 0:
                print(f"    - Multiple faculty: {len(multi_faculty)} courses")

print()
print("=" * 80)
print("DETAILED COURSE LIST BY SEMESTER AND BRANCH")
print("=" * 80)

for sem in [1, 3, 5]:
    sem_df = df[df['Semester'] == sem]
    if len(sem_df) == 0:
        continue
        
    print(f"\n{'='*80}")
    print(f"SEMESTER {sem}")
    print(f"{'='*80}")
    
    for dept in ['CSE', 'DSAI', 'ECE']:
        dept_df = sem_df[sem_df['Department'] == dept]
        if len(dept_df) == 0:
            continue
            
        print(f"\n{dept} Branch:")
        print("-" * 80)
        
        for idx, row in dept_df.iterrows():
            code = row['Course Code']
            name = row['Course Name']
            credits = row['Credits']
            ltpsc = row['LTPSC']
            instructor = row['Instructor']
            num_fac = row['num_faculty']
            
            # Parse LTPSC
            ltpsc_str = str(ltpsc) if not pd.isna(ltpsc) else "00000"
            ltpsc_str = ''.join(c for c in ltpsc_str if c.isdigit())  # Keep only digits
            if len(ltpsc_str) >= 5:
                L = int(ltpsc_str[0])
                T = int(ltpsc_str[1])
                P = int(ltpsc_str[2])
            else:
                L = T = P = 0
            
            # Calculate slots
            lecture_slots = int(L / 1.5) if L > 0 else 0
            tutorial_slots = int(T / 1) if T > 0 else 0
            practical_slots = int(P / 2) if P > 0 else 0
            total_slots = lecture_slots + tutorial_slots + practical_slots
            
            faculty_type = "Multi-faculty" if num_fac >= 2 else "Single-faculty"
            
            print(f"  {code}: {name}")
            print(f"    Credits: {credits} | LTPSC: {ltpsc} | {faculty_type} ({num_fac})")
            print(f"    Instructor(s): {instructor}")
            print(f"    Slots needed: {total_slots} total ({lecture_slots}L + {tutorial_slots}T + {practical_slots}P)")
            print()

print("=" * 80)
print("SUMMARY BY FACULTY TYPE")
print("=" * 80)

single_faculty_total = df[df['num_faculty'] == 1]
multi_faculty_total = df[df['num_faculty'] >= 2]

print(f"\nSingle-faculty courses: {len(single_faculty_total)}")
print(f"Multi-faculty courses: {len(multi_faculty_total)}")

print()
print("=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)

