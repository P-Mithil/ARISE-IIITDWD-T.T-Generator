#!/usr/bin/env python3
import pandas as pd

xl = pd.ExcelFile('DATA/OUTPUT/IIITDWD_24_Sheets_v2_20251025_190451.xlsx')
print('=== CHECKING HS123 IN LATEST TIMETABLE ===')

sheets_to_check = ['DSAI-A Sem1 PreMid', 'DSAI-A Sem1 PostMid', 'ECE-A Sem1 PreMid', 'ECE-A Sem1 PostMid']

for sheet in sheets_to_check:
    if sheet in xl.sheet_names:
        df = pd.read_excel(xl, sheet)
        hs123 = df[df.iloc[:, 0].astype(str).str.contains('HS123', na=False)]
        if not hs123.empty:
            status = hs123.iloc[0, -1]
            print(f'✅ {sheet}: FOUND - Status: {status}')
        else:
            print(f'❌ {sheet}: NOT FOUND')
    else:
        print(f'❌ {sheet}: Sheet not found')

print('\n=== SUMMARY ===')
print('HS123 should be scheduled for DSAI and ECE Sem1 sections')
