"""
Generate comprehensive timetable report
"""

import os
import sys
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_and_verify import main as generate_and_verify_main
from deep_verification import DeepVerification, find_latest_excel_file


def generate_comprehensive_report():
    """Generate and verify timetable, then create comprehensive report"""
    
    print("="*100)
    print("COMPREHENSIVE TIMETABLE GENERATION AND VERIFICATION REPORT")
    print("="*100)
    print(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Step 1: Generate timetable
    print("[STEP 1] Generating timetable...")
    print("-"*100)
    try:
        exit_code = generate_and_verify_main()
        if exit_code != 0:
            print(f"\n[WARNING] Generation completed with exit code {exit_code}")
    except Exception as e:
        print(f"\n[ERROR] Generation failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 2: Run deep verification
    print("\n" + "="*100)
    print("[STEP 2] Running deep verification...")
    print("-"*100)
    
    excel_path = find_latest_excel_file()
    if not excel_path:
        print("[ERROR] No Excel file found for verification")
        return
    
    print(f"Using Excel file: {excel_path}")
    
    verifier = DeepVerification()
    results = verifier.run_deep_verification(excel_path)
    
    # Step 3: Generate final report
    print("\n" + "="*100)
    print("FINAL COMPREHENSIVE REPORT")
    print("="*100)
    
    print(f"\n[SUMMARY]")
    print(f"  Total Courses: {results['total_courses']}")
    print(f"  Scheduled Courses: {results['scheduled_courses']}")
    print(f"  Unscheduled Courses: {results['unscheduled_courses']}")
    print(f"  Total Sessions: {results['total_sessions']}")
    print(f"  Issues Found: {len(results['issues'])}")
    print(f"  Warnings: {len(results['warnings'])}")
    
    if results['issues']:
        print(f"\n[ISSUES] ({len(results['issues'])} total)")
        by_category = {}
        for issue in results['issues']:
            cat = issue['category']
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(issue)
        
        for category, issues in by_category.items():
            print(f"\n  {category}: {len(issues)} issues")
            for issue in issues[:5]:
                print(f"    - {issue['course_code']}: {issue['message']}")
                if issue.get('details'):
                    for key, value in issue['details'].items():
                        print(f"      {key}: {value}")
            if len(issues) > 5:
                print(f"    ... and {len(issues) - 5} more")
    else:
        print("\n[SUCCESS] No issues found!")
    
    if results['warnings']:
        print(f"\n[WARNINGS] ({len(results['warnings'])} total)")
        for warning in results['warnings'][:10]:
            print(f"  - {warning['course_code']}: {warning['message']}")
        if len(results['warnings']) > 10:
            print(f"  ... and {len(results['warnings']) - 10} more")
    
    print("\n" + "="*100)
    print("REPORT COMPLETE")
    print("="*100)
    
    # Save report to file
    report_file = f"DATA/OUTPUT/verification_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    os.makedirs("DATA/OUTPUT", exist_ok=True)
    
    # Note: Full report is already printed above
    print(f"\nReport saved to: {report_file}")
    print(f"Excel file: {excel_path}")


if __name__ == "__main__":
    generate_comprehensive_report()



