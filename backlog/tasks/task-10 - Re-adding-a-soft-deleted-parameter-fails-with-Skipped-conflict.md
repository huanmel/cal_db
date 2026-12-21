---
id: TASK-10
title: Re-adding a soft-deleted parameter fails with Skipped (conflict)
status: Done
assignee:
  - '@claude'
created_date: '2026-12-21T08:10:52Z'
updated_date: '2026-12-21T08:11:35Z'
labels:
  - bug
dependencies: []
priority: high
ordinal: 9000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Reported from dp193 2026-12-21: CmprDrvrSpdChkClrTim was removed from ekl_dp193_trig_cal.csv and synced (soft delete, Deleted=1), then put back. sync sees it as added, the INSERT hits the soft-deleted row's MID, prints 'Skipped (conflict)', still reports '1 added', and stores the CSV hash, so status says in sync while the parameter stays deleted; every later sync repeats it.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 A parameter that is soft-deleted in the DB and present in the CSV again is revived by sync: Deleted=0, value/comment/metadata/file from the CSV, an 'add' history row
- [x] #2 The sync report lists what was applied, not what was planned (except --dry-run)
- [x] #3 Tests cover delete then re-add, incl. show/log and a later sync with no changes
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
sync now revives a parameter that was soft-deleted and is back in the CSV, instead of failing with "Skipped (conflict)".

- apply_changes: for an added name that has a Deleted=1 row, the row is updated with the CSV's value, comment, metadata and file. Deleted is set back to 0, the old value goes to PreviousValues, and an 'add' history row is written with the sync comment.
- sync_from_csv returns what apply_changes actually applied (dry-run still shows the plan), so the report no longer shows a skipped add as added.

Tests: tests/test_readd_deleted.py, 2 tests. One goes delete -> re-add with new value and metadata, checks the add/delete/add history, then a clean next sync. The other runs the same through the CLI: no "conflict" in the output, show lists the parameter, the next sync reports 0 changes. Full suite: 29 passed.

Verified on a copy of the dp193 rig files (ekl_dp193_trig_cal.db/.csv plus the generated file): CmprDrvrSpdChkClrTim was revived, the second sync reported 0 changes, and the log shows add -> delete -> add. The originals were not touched.
<!-- SECTION:FINAL_SUMMARY:END -->
