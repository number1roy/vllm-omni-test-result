# Validation — 0.2.0

Validated on 2026-12-10, Windows, Python 3.12.10.

- Official skill-creator quick_validate: passed.
- MindIE-SD-only UI/discovery metadata, skill name, package manifest and local documentation links: passed.
- Manager behavior tests: 10 passed, no skips. Covers round-trip/idempotency, preservation of other skills, unmanaged targets, changed/missing/extra content, explicit upgrades, failed-upgrade recovery, Windows junction protection and path containment.
- Actual package CLI: status, install, idempotent install, verify, locked-operation refusal, modified-installation upgrade refusal, uninstall and idempotent uninstall passed in an isolated workspace skills root.
- ZIP payload byte-for-byte comparison and extracted-package CLI round-trip: passed.
- Real archived 0.1.0 package -> 0.2.0: install, explicit upgrade requirement, upgrade, exact current payload, verify and uninstall passed; an adjacent unrelated skill remained byte-for-byte unchanged.
- Compared with archived 0.1.0: manage.py and test_manage.py are byte-for-byte unchanged. Five technical references add only the scope banner after CRLF/LF normalization; the normalized original method text is byte-for-byte unchanged.
- Current 0.2.0: 8 independent static routing scenarios passed, covering MindIE-SD kernels/comparators, framework calls, general code, other projects, documentation-only edits, mixed changes and behavior-changing runtime configuration. The report and its skill/protocol-candidate SHA256 snapshots were checked.
- Historical 0.1.0: four earlier forward checks (620 regressions, distribution/950 defaults, invalid claims, CPU-only device checks) remain historical evidence. They were not re-run and are not included in the current eight routing scenarios.

Installation and uninstallation only operated on temporary workspace directories. No global skill was installed or removed. NPU kernels were not executed: this validates skill packaging, management and instruction behavior, not device accuracy, performance or host automatic discovery. The Python standard-library manager is designed for Python 3.10+; actual execution was validated on Windows/Python 3.12.10 only.
