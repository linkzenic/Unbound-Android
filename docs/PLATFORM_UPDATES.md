# Shared platform updates

The **Sync shared platforms** workflow checks the latest published, non-prerelease release of `linkzenic/Shipwright-Ports` once a day. It can also be run from Actions using **Run workflow**. Updates to an existing release tag are checked by commit, not just its name.

When a release is newer than the verified revision in `platform-baseline.json`, the workflow prepares a draft PR in `linkzenic/Unbound-Ports`. The paths in `platform-sync.json` define the shared Android and Apple source code it can merge. Changes use a three-way merge against the verified platform baseline, preserving independent Unbound edits.

Conflicting files are left intact. The PR includes `platform-update.json` with applied, conflicting and out-of-scope paths, plus `platform-update.patch` when needed. New platform files in the configured source directories are eligible; assets, app identity, signing, workflows, engine files and submodule pins require manual review. Changes to libultraship need adaptation to Unbound's pinned engine and platform patches.

The workflow never merges PRs, force-pushes over a reviewer's branch, publishes releases, builds desktop ports, or installs apps. One platform PR is allowed at a time. An existing or closed PR for the same revision is respected, including a decision to skip that release.

## Reviewing an update

1. Review the report and the upstream release. Resolve conflicts and assess the out-of-scope paths for coupled platform changes. Preserve Unbound's engine, mod API, quest saves and branding.
2. Run the relevant Android/iOS/tvOS builds and regression checks. Verify affected behavior on hardware.
3. Update the release, commit, scope and verification details in `platform-baseline.json` only after those checks. Keep the Unbound engine revision separate.
4. Remove the temporary `platform-update.json` and `platform-update.patch` after completing review, mark the PR ready, and merge it normally.

The proposal does not claim that the verified baseline has advanced. If a report is merged without completing that process, the next update still compares against the last verified baseline and may need extra conflict resolution.

## Permissions and operation

The workflow uses GitHub's repository-scoped Actions token. It requires permission to write proposal branches and open PRs; the repository's default token permission remains read-only. No personal access token, signing key, game data or third-party texture download is needed. Repository ownership, workflow actor and destination are checked before writes. The source repository is read-only.

Automated PR events may require approval before additional PR workflows run under GitHub's token rules. The merge-policy tests and generated-source privacy audit run within the scheduled workflow itself. They do not substitute for mobile build or hardware checks.

GitHub can delay scheduled runs and disables schedules in public repositories after 60 days without repository activity. Re-enable the workflow in Actions if needed. Upstream history rewrites, permission errors and privacy findings stop the run for review. A failed run does not update the verified baseline or publish an app.

An integrated test candidate may be recorded under `pending_platform_update` while hardware checks are pending. The workflow avoids opening a duplicate PR for that candidate without advancing the verified baseline.
