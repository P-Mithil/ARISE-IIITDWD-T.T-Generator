#!/usr/bin/env python3
import pandas as pd

xl = pd.ExcelFile('DATA/OUTPUT/IIITDWD_24_Sheets_v2_20251025_190451.xlsx')
print('=' * 80)
print('CHECKING ALL CORE COURSES IN TIMETABLE')
print('=' * 80)

core_courses = ['CS161', 'CS262', 'CS263', 'CS264', 'CS303', 'CS304', 'CS307', 'CS309',
                'DA262', 'DS302', 'DS303', 'EC301', 'EC302', 'EC304', 'HS123', 'HS161', 'HS201']

found_courses = {}

for sheet in xl.sheet_names:
    df = pd.read_excel(xl, sheet)
    for code in core_courses:
        rows = df[df.iloc[:, 0].astype(str).str.contains(code, na=False)]
        if not rows.empty:
            status = rows.iloc[0, -1]
            if code not in found_courses:
                found_courses[code] = []
            found_courses[code].append((sheet, status))

print(f'\nFound {len(found_courses)} out of {len(core_courses)} core courses\n')

for code in sorted(core_courses):
    if code in found_courses:
        print(f'✅ {code}: FOUND')
        for sheet, status in found_courses[code]:
            print(f'   - {sheet}: {status}')
    else:
        print(f'❌ {code}: NOT FOUND')

print(f'\n' + '=' * 80)
print(f'SUMMARY: {len(found_courses)}/{len(core_courses)} core courses scheduled')
print('=' * 80)

