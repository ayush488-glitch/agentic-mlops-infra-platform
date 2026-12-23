# Private pilot decision and recovery procedure

**Blocked before rental.** No host, bucket, public DNS, outbound email, remote upload or teardown has been authorized for this phase. The local API allowance is separate.

## Proposed cost and scope

For a 48-hour trial, a [4 GiB Basic Droplet](https://www.digitalocean.com/pricing/droplets) with two vCPUs and 80 GiB disk at $0.03571/hour costs about $1.72 rounded up. Budget a full $5 month for [Spaces](https://www.digitalocean.com/pricing/spaces-object-storage) within 250 GiB storage and 1 TiB outbound. The indicative subtotal is $6.72 before taxes, additional transfer, DNS, email and API use. Seven days would bring this subtotal to about $11. Confirm actual billing, retention and a total cap before any order. A powered-down VM or retained storage may still incur costs.

The five rehearsal limits leave only 128 MiB of 4 GiB for everything else. Sampled consumption was lower, but this is insufficient evidence of whole-host headroom. Rehearse with OS and proxy headroom before committing to the size.

## Before launch

1. Record itemized spending authority, region, account, invite address, verified mail sender, hostname, storage identity, named operator and reviewer, UTC expiry, retention deadline and separate removal permission. Confirm hosted access to the seeded table and registry. Reconcile all model usage into one budget ledger. Do not clone allowances.
2. Resolve open items in VERIFICATION.md. Use the reviewed SHA and restricted private image with licensed assets. Supply secrets through the approved host secret store. Replace Mailpit, loopback origin and test cookies with approved email delivery, canonical HTTPS links and Secure cookies. Keep database, metrics, MLflow and management ports private. Refuse public access until authentication and isolation pass.
3. Record build and source hashes. Repeat each SPEC acceptance case AC-1 through AC-17, including a new hosted browser request, lost response, bounded training under load and authenticated rollback. Capture timings, errors, cost, release identity and actual resource pressure. Stop work at expiry or budget exhaustion. Never auto-promote.

## Independent recovery

Back up the database including decisions, approvals, usage and operation receipts, DVC objects and pointers, verified registry receipt and candidate bundles to approved encrypted storage. Exclude credentials, login links and active sessions. Revoke serving access during recovery. On a different machine under separate read credentials, restore into an empty isolated database and clean directories. Verify ledger totals and request history against the originals. Export the recovered request using the read schema and restore the DVC files and immutable MLflow bundle. Run without the original VM mounted.

For the offline gate, use a trusted read-only recovery directory with request.json, registration.json, snapshot/, download/ and one JSON file per AC-1 through AC-17 plus authorization, expiry, recovery and costs. Each evidence file contains id (filename stem), commit, origin, source, passed and substantive observations. The reviewer must examine the underlying results and attest to host separation, identities, release and spending. The program cannot establish these facts from a file alone.

The reviewer supplies receipt.json with provider, origin, commit, source, vm, restore_host, operator, reviewer, version and predictions (SHA-256 of canonical held-out prediction list). Include evidence mapping each evidence stem and request to SHA-256 and files mapping registration.json and each snapshot file path to SHA-256. Verify the trusted origin and model provenance before loading serialized files. Obtain the reviewed receipt hash independently of the archive.

Set PILOT_RESTORE, REVIEWED_RECEIPT_SHA256, PILOT_ORIGIN and PILOT_SOURCE_SHA256 on the checked-out build and run `python checks/pilot.py`. Capture proof of recovered predictions. A pass grants no removal authority. On failure quarantine the copy, preserve the original and seek an extension before expiry. After explicit removal approval, remove only the inventoried pilot resources, revoke pilot secrets, verify billing stopped and record retained backups and their deletion date.
