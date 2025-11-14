import pandas as pd

df = pd.read_excel('../DATA/INPUT/course_data.xlsx')

print("=== CHECKING COMBINED COURSES ===\n")

for sem in [1, 3, 5]:
    sem_core = df[(df['Semester'] == sem) & 
                  (df['Elective (Yes/No)'].str.lower() == 'no') & 
                  (df['Credits'] <= 2)]
    
    unique = sem_core['Course Code'].unique()
    print(f"Sem {sem}: {len(unique)} unique courses")
    print(f"  Courses: {list(unique)}")
    print()

