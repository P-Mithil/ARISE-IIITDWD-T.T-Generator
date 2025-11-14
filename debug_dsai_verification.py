import pandas as pd
import openpyxl

# Load the Excel file
file_path = 'DATA/OUTPUT/IIITDWD_24_Sheets_v2_20251024_234628.xlsx'
workbook = openpyxl.load_workbook(file_path)

# Check DSAI-A Sem1 PreMid sheet
sheet_name = 'DSAI-A Sem1 PreMid'
if sheet_name in workbook.sheetnames:
    ws = workbook[sheet_name]
    print(f'=== {sheet_name} ===')
    
    # Find the verification table
    verification_start = None
    for row in range(1, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=row, column=col).value
            if cell_value and 'Course Code' in str(cell_value):
                verification_start = row
                break
        if verification_start:
            break
    
    if verification_start:
        print(f'Verification table starts at row {verification_start}')
        # Print the verification table
        for row in range(verification_start, verification_start + 10):
            row_data = []
            for col in range(1, 6):  # Assuming 5 columns
                cell_value = ws.cell(row=row, column=col).value
                row_data.append(str(cell_value) if cell_value else '')
            if any(row_data):  # Only print non-empty rows
                print(f'Row {row}: {" | ".join(row_data)}')
    else:
        print('Verification table not found')
else:
    print(f'Sheet {sheet_name} not found')

# Also check DSAI-A Sem1 PostMid
sheet_name = 'DSAI-A Sem1 PostMid'
if sheet_name in workbook.sheetnames:
    ws = workbook[sheet_name]
    print(f'\n=== {sheet_name} ===')
    
    # Find the verification table
    verification_start = None
    for row in range(1, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            cell_value = ws.cell(row=row, column=col).value
            if cell_value and 'Course Code' in str(cell_value):
                verification_start = row
                break
        if verification_start:
            break
    
    if verification_start:
        print(f'Verification table starts at row {verification_start}')
        # Print the verification table
        for row in range(verification_start, verification_start + 10):
            row_data = []
            for col in range(1, 6):  # Assuming 5 columns
                cell_value = ws.cell(row=row, column=col).value
                row_data.append(str(cell_value) if cell_value else '')
            if any(row_data):  # Only print non-empty rows
                print(f'Row {row}: {" | ".join(row_data)}')
    else:
        print('Verification table not found')
else:
    print(f'Sheet {sheet_name} not found')