<!-- SPECTRA:START v1.5.0 -->

# Spectra Instructions

This project uses Spectra for Spec-Driven Development(SDD). Specs live in `docs/spectra/specs/`, change proposals in `docs/spectra/changes/`.

## Use `$spectra-*` skills when:

- An explicitly requested Spectra decision needs structure → `$spectra-discuss`
- User explicitly requests a Spectra change proposal → `$spectra-propose`
- Continue tasks for an identified change → `$spectra-apply`
- Update requirements or plans for an identified change → `$spectra-ingest`
- Check implementation matches artifacts → `$spectra-verify`
- An identified change has implementation ready for code-quality review → `$spectra-review`
- Analyze artifact consistency before coding → `$spectra-analyze`
- A security audit of changed code is explicitly requested → `$spectra-audit`
- Check stale changes before resuming → `$spectra-drift`
- Systematic debugging is explicitly requested, or a failure persists after two focused attempts → `$spectra-debug`
- An identified change has every task done and verified → `$spectra-archive`
- Commit only files related to a specific change → `$spectra-commit`

Explicit skill invocation takes precedence. Apply existing authorization within its unchanged scope.

## Workflow

discuss? → propose → apply ⇄ ingest → verify / review → archive

- `discuss` is optional — skip if requirements are clear
- Requirements change mid-work? `ingest` → resume `apply`. When the user drafted the change in plan mode (`/plan`), that plan is the `ingest` source.

## Parked Changes

Changes can be parked（暫存）— temporarily moved out of `docs/spectra/changes/`. Parked changes won't appear in `spectra list` but can be found with `spectra list --parked`. To restore: `spectra unpark <name>`. The `$spectra-apply` and `$spectra-ingest` skills disclose parking and restore when the named operation is already explicitly requested; respect a known refusal, otherwise ask for missing authorization.

<!-- SPECTRA:END -->


## Docker handoff after verified changes

- Keep the existing Spectra approval workflow. After an authorized Apply changes runtime behavior or deployment inputs (app code, templates, static assets, dependencies, or Compose configuration), run Spectra Verify and relevant tests. If they pass, update the existing ChessOracle Docker Compose deployment on this machine before marking the task complete, unless the user expressly asks to skip deployment. This does not authorize Apply, archive, commit, or push by itself.
- Check the build/deployment scope first. Use the project's established Compose configuration and env file without exposing secret values. Rebuild the affected image as needed and recreate only the affected services. Keep the web, worker, and beat on the same application image when they share one. Do not delete volumes or data, reset databases, or restart unrelated services.
- Confirm the running services picked up the new image/configuration, the web health check passes, and any affected worker/scheduler is healthy. Where practical, smoke-test the changed feature. Report verification and Docker status separately. If validation fails, Docker is unavailable, or the build would include unrelated unapproved changes, stop before deploying and state the blocker; do not claim Docker is updated.
- Discussion, proposals, and changes that only touch documentation or project instructions do not require a Docker reload; report that it was not needed.
