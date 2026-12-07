# December 6 approved repair implementation batch

Carter Beau Benson accepted **SR1B, RV2, H11 and F6H** by replying **"approve"**
to the preceding update naming those four packages. Their separate decisions
were committed and pushed in `1bf36cda` before implementation began.

This record consolidates the engineering artifact ownership required by the
existing single-decision Git gate. It does not request or record a second
semantic decision, expand any inventory, or change the accepted meanings.

| Decision | Exact accepted scope |
| --- | --- |
| [SR1B](../mlb-game-revised-scoring-process/README.md) | Separate corrected scoring account and explicit predecessor-decision chain; retained 824785/47 only. |
| [RV2](../mlb-abs-review-evidence/README.md) | Detachable explicit ABS source, one-game fixture, exact correspondence, then bounded existing 2026 regular-season games. |
| [H11](../mlb-game-completed-history-dependency-isolation/README.md) | Three completed scoring histories unaffected by later unrelated defects. |
| [F6H](../mlb-game-f6-personal-history-reuse/README.md) | Three scoring histories using the unchanged F6 event recognizer. |

The individual archived READMEs, evidence and user-decision records remain the
semantic authority. The following executable artifacts implement those scopes;
ordinary engineering file selection is covered by the repository instructions.
No new ontology terms, object properties or database rebuild is authorized.
