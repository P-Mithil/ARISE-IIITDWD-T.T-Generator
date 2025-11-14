import pandas as pd
from collections import defaultdict

df = pd.read_excel('DATA/INPUT/course_data.xlsx')
# Get <=2 credits core courses
combined = df[(df['Credits'] <= 2) & (df['Elective (Yes/No)'] == 'No')]

# Group by (Course Code, Instructor) to find truly combined courses
course_groups = defaultdict(list)
for _, row in combined.iterrows():
    key = (row['Course Code'], row['Instructor'])
    course_groups[key].append((row['Department'], row['Semester']))

print('Phase 4 Combined Courses (same code + same instructor across departments):')
phase4_codes = set()
for (code, instructor), dept_sems in course_groups.items():
    if len(dept_sems) > 1:
        phase4_codes.add(code)
        ltpsc_row = combined[combined['Course Code'] == code].iloc[0]
        print(f'  {code} ({instructor}): {dept_sems} - LTPSC: {ltpsc_row["LTPSC"]}')

print('\n\nPhase 7 Courses (remaining <=2 credit courses):')
print('Within-group combined (same course, multiple sections within ONE department):')
within_group = defaultdict(list)
for _, row in combined.iterrows():
    if row['Course Code'] not in phase4_codes:
        key = (row['Department'], row['Semester'], row['Course Code'])
        within_group[key].append(row)

for key, rows in within_group.items():
    dept, sem, code = key
    if len(rows) > 1:
        print(f'  {code} - {rows[0]["Course Name"]} ({dept}, Sem{sem}) - {len(rows)} sections - LTPSC: {rows[0]["LTPSC"]}')

print('\nNon-combined (section-specific courses):')
for key, rows in within_group.items():
    dept, sem, code = key
    if len(rows) == 1:
        row = rows[0]
        print(f'  {code} - {row["Course Name"]} ({dept}, Sem{sem}) - LTPSC: {row["LTPSC"]}')




