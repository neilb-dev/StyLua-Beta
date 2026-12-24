# Maintaining StyLua Beta

Merge these workflows into main. Enable Issues under Settings → General → Features.
Dependabot checks Cargo daily for lockfile updates and Actions weekly. The daily
workflow compares release versions and the latest Luau RFC repository commit.
An RFC commit is a review signal, including documentation changes. Update the
reviewed SHA in maintenance.yml after reviewing proposals. Changed baselines
produce tracking issues. Failed main and release runs update an open issue.
A successful run closes the matching Actions bot failure issue. Tag failures
are tracked separately. Pull requests cannot close main issues. Upstream review
issues still need manual review.

## Hosted runner shortages

Follow up on CI retries once when all failed jobs were unassigned and GitHub
explicitly reported a runner acquisition failure. It reads job metadata on main
and never checks out PR code. Test and build failures require investigation.
A manual cancellation of the workflow does not trigger a retry.

Apple Silicon builds start on native hardware. On a retry the Intel Mac runner
cross-compiles for aarch64-apple-darwin and checks the architecture and signature.
It cannot execute the ARM binary. A failed native smoke test blocks this fallback.
Use a fresh workflow dispatch for a new native check. Publishing still requires
the test job, all six builds and all six intact ZIP files.

## Optional automation

Use Settings → Secrets and variables → Actions. Leave switches unset to disable.
Protect main against unreviewed code changes and limit write access to trusted
maintainers. A required approval will also pause automatic merges.

1. Create a fine-grained personal access token for this repository only with
   Contents and Pull requests set to Read and write. Store it as the repository
   secret `MAINTENANCE_TOKEN`. Use a dedicated bot account if available. Set an
   expiry and rotate it. This credential lets bot pushes and merges trigger CI.
2. Set the repository variable `AUTO_MERGE` to `true` to squash eligible PRs
   after successful pull request CI. Keep squash merging enabled. This uses the
   merge API directly and respects branch rules. Native auto-merge is optional.
   Only single-package Dependabot registry patch updates with unchanged
   dependencies and exact generated beta increments qualify. Parser packages,
   workflow updates and AI changes need review. Stale branches need an update.
3. Set `AUTO_RELEASE` to `true` to propose the next beta after daily validation
   when src or Cargo files differ from the current version tag. Only one PR is
   proposed per version. Reopen a closed PR to resume. With this switch enabled,
   a main commit changing the package to a new beta version triggers tagging
   and prerelease publication after all six builds and tests pass. Existing
   manual tag releases remain available. If publication fails after tagging,
   inspect the tag and assets before retrying via a tag push or manual release.
4. For optional AI fixes add an OpenAI project key as `OPENAI_API_KEY` and set
   `AI_FIXES` to `true`. Use project billing alerts. Scheduled export test
   failures can make one GPT-4.1 mini request per daily run, with at most
   20,000 bytes of context and 1,800 output tokens. This is a usage limit,
   not a dollar cap. Formatter excerpts, tests and up to 4 KB of diagnostics
   go to OpenAI. No call on reruns, manual runs, upstream notices or download
   failures. A previous proposal for the same commit suppresses another PR.
   Review generated code and test assertions before merging. The proposal job
   never executes the generated code.

Run Actions → Daily Luau compatibility → Run workflow on main to check the
configuration. This can open issues and a version PR when enabled.
Run `python3 -B -m unittest discover -s .github` locally from the repository root.
