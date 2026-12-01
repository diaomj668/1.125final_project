# Final requirements status

This audit distinguishes the final-project guidance on https://github.com/onexi/ps06 from the supplied seven-part video rubric and instructor feedback. The webpage's proposal PDF/five-minute PR rules apply to the proposal stage. Its final section asks for a completed project, build/run source, a README describing functionality/setup/architecture/resources, and a concise demonstration.

| Final requirement | Current evidence | Remaining work |
|---|---|---|
| Working project | Catalog planner, checker, bounded candidate comparison, maps, chat extraction, required meals and disruption recovery | The student must be able to explain the system and its limits |
| Source and build/run files | Python source, Docker/deployment configuration, external dataset instructions and synthetic fallback | Published on GitHub; Cloud Run revision `00005-cf4` verified against the evaluated runtime source |
| README | Functionality, installation, architecture and cited external resources | Keep final video/source links accessible |
| Testing | 102 passing offline tests, 9 synthetic disruption cases and 4 controlled real-catalog hard cases | Do not turn offline/synthetic results into live reliability claims |
| Concise demonstration | [Recorded demonstration (3:26)](https://www.youtube.com/watch?v=1ET_marv_z4) and suggested timed narration | Add the missing Next steps segment for the supplied seven-part video rubric, improve code-page readability, and complete course submission |
| Evaluation | Twenty matched shared-catalog pairs and twenty real anonymous AI judgments; final report and raw evidence | Independent human feedback remains uncollected; the webpage specifies no mandatory reviewer count |
| Historical data disclosure | September 2021 date, recorded hours and price-tier/default estimates shown in the interface | Travelers must verify current details |
| Closure/replanning evidence | Original/checker/revised workflow with preserved completed prefix and spending | Clearly label simulations and describe the actual recorded run |

The final evaluation retains only one score set: Planner 4.80/3.30 and Claude 4.35/3.85 (AI feasibility/usefulness, /5); preferences 2/17/1. See evaluation/final_report.md. AI review is a same-model development-set assessment, not human validation or verified real-world feasibility.

Review-text personalization and joint multi-day clustering are explicitly outside the current implementation. The project prioritizes the checked one-day core, recovery, difficult cases and reproducibility. Scope changes are permitted by the assignment; additional complexity is not itself a grading requirement.

The supplied webpage does not specify a final-specific deadline or submission portal. GitHub publication and a running service do not establish course submission. The student must confirm and complete the actual final delivery.
