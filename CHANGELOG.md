# Changelog

## Unreleased
- Report header counts (`patient.n_asosiy`, `patient.n_qoshimcha`) now follow the per-lesion triage tier: detector-only (approximately measured) primary lesions are counted as primary, as the triage rule defines; they are still not assessed with Lung-RADS and are reported separately in `patient.n_asosiy_taxminiy`. In the 30 local examinations this changed the header count of 4 examinations (one lesion each); `platform_local_exams.csv` primary/secondary columns were recomputed from the per-lesion table. The SenGuard-3D decision function and the per-lesion tiers are unchanged.
- Radiologist review of the platform drafts (29 of 30 local examinations, not blinded): `radiolog_review_*` tables and `research/senguard3d/radiolog_review_eval.py`.

## v1.0.2 (2026-11-13)
- Single-slice inputs (one DICOM slice, one image or one PDF page) are rejected before inference with a clear message (`err.single_slice`, uz/en/ru) instead of an nnU-Net crash ("axes don't match array" reported as "Background workers died"). Volumes with 2 or more slices are analysed; volumes with fewer than 16 slices get the `too_few_slices` warning (now also for NIfTI/MHA/NRRD).
- Result files that back the manuscripts: classifier metrics, segmentation complexity and local re-evaluation, retrained loss ablation, per-format timing, anonymised local tables (including the platform test on all 30 local CT volumes) and the patient-code merge log.
- The SenGuard-3D decision function (n8_runner.py, n8fusion.py, frozen thresholds) is unchanged from v1.0.1.

## v1.0.1 (2026-11-04, build 6)
- SenGuard-3D 1.0.1 with GPU/CPU adaptation; release bot 9/9, 23 automated tests, clean installation 8/8.
