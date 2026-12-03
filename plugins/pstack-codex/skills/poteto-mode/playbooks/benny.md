### Benny triage and verification

Work from a report the operator supplied by text, artifact, or a scoped thread link. Keep its source identity and original coordinates in the run record.

1. **Triage.** Classify the report as a bug, performance issue, feature request, question, feedback or reroute. Trace the likely owning layer. If the configured tracker is accessible, look for duplicates and identify an existing owner or fix. Record `[benny:bug]`, `[benny:performance]` or `[benny:other]` with the evidence and any ticket reference. Keep draft tracker updates and replies local until the corresponding external write is authorized.
2. **Verify before creating work.** Respect an existing owner. If a PR or merged commit plausibly fixes the report, compare the base and candidate with the repository's verification skill or UI driver. Report the outcome to the operator.
3. **Reproduce a confirmed product issue.** Use a safe, local verification fixture and the relevant feature map. Exercise the reported behavior twice through the real interface and cross-check the observed state. Retain scoped evidence. Missing runtime or ambiguous evidence leaves the report unconfirmed.
4. **Fix a confirmed, authorized issue.** Use the [Bug fix playbook](bug-fix.md) for one scoped root-cause change. Verify the original behavior before and after, then smoke-test adjacent behavior. A draft PR is optional and requires the operator's authorization. Keep draft messages tied to the source thread.

This is the on-demand equivalent of the upstream two-phase workflow. A background event trigger requires a separate configured scheduler, tracker and chat connector. Keep service credentials in the operator's existing secret store.
