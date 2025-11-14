"""Deep verification of generated timetable"""
import pandas as pd
import os
from datetime import time

# Find latest output file
output_dir = 'DATA/OUTPUT'
files = [f for f in os.listdir(output_dir) if f.startswith('IIITDWD_24_Sheets') and f.endswith('.xlsx')]
if not files:
    print("ERROR: No output files found!")
    exit(1)

latest = max(files, key=lambda x: os.path.getmtime(os.path.join(output_dir, x)))
print(f"=== VERIFYING: {latest} ===\n")

# Read time slot log
log_file = latest.replace('.xlsx', '').replace('IIITDWD_24_Sheets_v2_', 'time_slot_log_') + '.csv'
log_path = os.path.join(output_dir, log_file)

if not os.path.exists(log_path):
    print(f"WARNING: Log file not found: {log_path}")
    print("Checking for any log file...")
    log_files = [f for f in os.listdir(output_dir) if f.startswith('time_slot_log')]
    if log_files:
        log_path = os.path.join(output_dir, max(log_files, key=lambda x: os.path.getmtime(os.path.join(output_dir, x))))
        print(f"Using: {log_path}")
    else:
        print("ERROR: No log file found!")
        exit(1)

df = pd.read_csv(log_path)

print("=== TIME SLOT LOG VERIFICATION ===")
print(f"Total sessions logged: {len(df)}")
print(f"\nBy Phase:")
print(df.groupby('Phase').size())
print(f"\nBy Session Type:")
print(df.groupby('Session Type').size())

print(f"\n=== TIME RANGE CHECK (9:00-18:00) ===")
# Convert time strings to time objects
df['Start'] = pd.to_datetime(df['Start Time'], format='%H:%M').dt.time
df['End'] = pd.to_datetime(df['End Time'], format='%H:%M').dt.time

min_start = time(9, 0)
max_end = time(18, 0)

violations = df[(df['Start'] < min_start) | (df['End'] > max_end)]
print(f"Time violations (outside 9:00-18:00): {len(violations)}")
if len(violations) > 0:
    print("\nViolations found:")
    print(violations[['Phase', 'Course Code', 'Section', 'Start Time', 'End Time', 'Session Type']].head(10))
else:
    print("[OK] All time slots are within 9:00-18:00")

print(f"\n=== MA162 VERIFICATION ===")
ma162 = df[df['Course Code'] == 'MA162']
print(f"Total MA162 sessions: {len(ma162)}")
if len(ma162) > 0:
    print("\nBy Session Type:")
    print(ma162.groupby('Session Type').size())
    print("\nBy Period:")
    print(ma162.groupby('Period').size())
    print("\nSample MA162 sessions:")
    print(ma162[['Section', 'Day', 'Start Time', 'End Time', 'Session Type', 'Period']].head(10))
else:
    print("WARNING: No MA162 sessions found!")

print(f"\n=== LAB SESSIONS VERIFICATION ===")
labs = df[df['Session Type'] == 'P']
print(f"Total lab sessions: {len(labs)}")
if len(labs) > 0:
    print("\nBy Phase:")
    print(labs.groupby('Phase').size())
    print("\nBy Room:")
    print(labs.groupby('Room').size().head(10))
    print("\nSample lab sessions:")
    print(labs[['Phase', 'Course Code', 'Section', 'Day', 'Start Time', 'End Time', 'Room']].head(10))
else:
    print("WARNING: No lab sessions found!")

print(f"\n=== SUMMARY ===")
print(f"✅ Total sessions: {len(df)}")
print(f"✅ Time violations: {len(violations)}")
print(f"✅ MA162 sessions: {len(ma162)}")
print(f"✅ Lab sessions: {len(labs)}")
print(f"✅ Output file: {latest} ({os.path.getsize(os.path.join(output_dir, latest))} bytes)")

