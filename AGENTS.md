# BOF1R recovery

Astra holds integration and tracker write authority during recovery. Development lanes and schedules are paused. The owner approves merging, publishing and restarting separately. Historical assignments in the board, memory, README notes and QA archives are context. Keep all historical work, claims and paused features. Contact the owner for changes of scope.

## Assignments after authorized resumption

The integrator starts each lane in an isolated checkout at current main. Before concurrent work starts, serialize the claim in `agent-docs/leases.json` on main through a reviewed PR. Include the lane branch, owner, full base SHA and exclusive paths. Reserve direct repository paths and each changed upstream path as `upstream/<path>`. Use `git apply --numstat patches/<name>.patch` for every overlay. Changes to different patches can change the same upstream file. Queue overlapping assignments until the prior claim is released through integration. The source and packaging build registries, patch order, task store and underlying runtime files are exclusive too. The integrator commits structured tracker proposals with their expected revisions, runs the generator and retains memory history.

## Integration and release

Refresh origin/main. Inspect the combined diff against that commit and compare removed assertions, code, registrations and tests with prior fixes. Record the evidence and reason for any deliberate replacement. Preserve both changes through conflicts. Keep stable identifiers for menu actions, settings and cache fields. Each defect change needs a permanent regression check. Where ROMs or hardware are restricted, provide the exact platform, region, save identity, executable identity, command and private evidence in the ledger. Record verified builds, synthetic runtime and real gameplay separately.

Only the integrator submits the approved result for a serialized merge. Require branch rules for pull requests, fresh base or merge queue, passing cumulative checks and owner review of protected files. Refresh and repeat if main advances. Check the merged SHA. Reconcile code and release metadata on main before publishing. An emergency exception requires owner approval and immediate reconciliation. Keep published tags immutable. Record artifact checksums and first shipped version. New release QA starts from the published ZIP and records the actual launched executable and its profile and save path. Authenticate the download against its release manifest. Verify built-game identity independently from the QA label. Retain separate cold and cached launch evidence.

The active Windows launcher is root BOF1R.cpp. launcher/launcher.cpp is historical. EU ROM program identity is ABFX. Some historical telemetry uses ABFP. During the freeze, additional package runs need explicit authorization. The last ordinary QA schedule specified one official profile per region against the latest published stable release, yielding three packages per chime.
