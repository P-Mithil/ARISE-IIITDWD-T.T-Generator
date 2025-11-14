# Timetable Verification Results Summary

**Generated:** 2025-11-12 20:05:41  
**Output File:** `IIITDWD_24_Sheets_v2_20251112_200351.xlsx`  
**Log File:** `time_slot_log_20251112_200541.csv`

## ✅ PASSED CHECKS

### 1. Time Range Validation (9:00-18:00)
- **Status:** ✅ **PASS**
- **Time violations:** 0
- **All 337 sessions are within 9:00-18:00**

### 2. Session Distribution
- **Total sessions:** 337
- **By Phase:**
  - Phase 3 (Electives): 72 sessions
  - Phase 4 (Combined): 66 sessions
  - Phase 5 (Core): 188 sessions
  - Phase 7 (Remaining): 11 sessions
- **By Session Type:**
  - Lectures (L): 228 sessions
  - Tutorials (T): 72 sessions
  - Practicals (P): 37 sessions

## ⚠️ WARNINGS (Non-Critical)

### 1. One Session Per Day Per Course
- **Status:** ⚠️ **WARNING**
- **Issues found:** 17 courses with multiple sessions on same day
- **Note:** This may be intentional for courses with both lectures and labs/tutorials on the same day
- **Examples:**
  - EC161 in CSE-A-Sem1 PRE on Wednesday: 2 sessions (Lecture + Lab)
  - CS262 in CSE-A-Sem3 PRE on Wednesday: 2 sessions (Lecture + Tutorial)
  - CS161 in DSAI-A-Sem1 POST on Friday: 2 sessions

### 2. Room Conflicts
- **Status:** ⚠️ **WARNING**
- **Potential conflicts:** 557
- **Note:** Many of these are intentional:
  - Electives scheduled in same room (C002) for multiple sections (expected behavior)
  - Combined classes sharing rooms (C004, C003)
  - Same course in different sections (expected for combined classes)
- **Action needed:** Review to ensure no unintended conflicts

## ❌ CRITICAL ISSUES FOUND

### 1. Faculty Conflicts
- **Status:** ❌ **FAIL**
- **Conflicts found:** 19 faculty conflicts
- **Issue:** Faculty members scheduled to teach multiple classes at overlapping times

#### Faculty Conflict Details:

1. **Sunil P V** - Thursday:
   - CS161 (CSE-A-Sem1) at 15:00-16:30
   - CS262 (CSE-A-Sem3) at 16:00-17:30
   - **Overlap:** 15:00-16:30 vs 16:00-17:30 (30-minute overlap)

2. **Rajesh N S** - Thursday:
   - HS161 (CSE-A-Sem1) at 10:45-12:15
   - HS161 (CSE-B-Sem1) at 10:45-12:15
   - **Overlap:** Same time slot (likely intentional for combined class, but verify)

3. **Rajesh N S** - Wednesday:
   - HS161 (CSE-A-Sem1) at 09:00-10:30
   - HS161 (CSE-B-Sem1) at 09:15-10:45
   - **Overlap:** 09:15-10:30 (75-minute overlap)

4. **Sunil C K** - Friday:
   - CS161 (CSE-B-Sem1) at 14:00-15:30
   - CS161 (CSE-B-Sem1) at 14:00-15:30 (duplicate session?)

5. **Sunil C K** - Thursday:
   - CS161 (CSE-B-Sem1) at 14:00-15:30
   - CS309 (CSE-A-Sem5) at 15:00-16:30
   - **Overlap:** 15:00-15:30 (30-minute overlap)

6. **Sunil C K** - Monday:
   - CS309 (CSE-A-Sem5) at 15:45-17:15
   - CS309 (CSE-A-Sem5) at 15:15-16:45
   - **Overlap:** 15:45-16:45 (1-hour overlap, duplicate session?)

7. **Prabhu Prasad B M** - Wednesday:
   - CS264 (CSE-A-Sem3) at 16:30-17:30
   - CS264 (CSE-B-Sem3) at 16:30-18:00
   - **Overlap:** 16:30-17:30 (1-hour overlap)

8. **Girish** - Wednesday:
   - CS304 (CSE-B-Sem5) at 16:30-18:00
   - CS304 (CSE-B-Sem5) at 16:30-18:00 (duplicate session?)

9. **Anushree Kini** - Tuesday:
   - HS123 (DSAI-A-Sem1) at 14:15-15:45
   - HS123 (DSAI-A-Sem1) at 15:15-16:45
   - **Overlap:** 15:15-15:45 (30-minute overlap)

10. **Anushree Kini** - Thursday:
    - HS123 (DSAI-A-Sem1) at 15:00-16:30
    - HS123 (DSAI-A-Sem1) at 14:00-15:30
    - **Overlap:** 14:00-16:30 (full overlap, duplicate session?)

... and 9 more faculty conflicts

## 📊 Summary

### Overall Status: ❌ **FAIL**
- **Critical issues:** 19 faculty conflicts
- **Warnings:** 17 one-session-per-day violations, 557 room conflicts (many intentional)
- **Passed checks:** Time range validation (0 violations)

### Action Required

1. **URGENT: Resolve Faculty Conflicts**
   - Review all 19 faculty conflicts
   - Reschedule overlapping sessions
   - Some conflicts may be duplicate sessions that need to be removed
   - Some conflicts may require different faculty assignments

2. **Review One-Session-Per-Day Violations**
   - Verify if multiple sessions on same day are intentional (e.g., lecture + lab)
   - If not intentional, reschedule to different days

3. **Verify Room Conflicts**
   - Review room conflicts to ensure they're intentional (combined classes, electives)
   - Resolve any unintended room conflicts

## Recommendations

1. **Run Phase 6 (Faculty Conflict Resolution)** again after fixing the issues
2. **Review duplicate sessions** - some courses appear to have duplicate sessions
3. **Verify combined class scheduling** - ensure synchronization is working correctly
4. **Check faculty availability** - ensure faculty members are not over-committed

## Next Steps

1. Fix faculty conflicts by rescheduling sessions
2. Remove duplicate sessions if any
3. Re-run generation and verification
4. Review and approve final timetable

---

**Report Generated:** 2025-11-12 20:05:41  
**Verification Status:** ❌ **FAIL** - Faculty conflicts need resolution  
**Priority:** **HIGH** - Faculty conflicts must be resolved before timetable is usable

