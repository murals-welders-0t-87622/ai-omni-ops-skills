# Shared Contract Compatibility Notes

Date: 2026-09-25  
Scope: local A-side implementation versus the supplied shared schemas and examples. This is a compatibility record, not a jointly approved contract freeze.

## Evidence and Limits

- Sources: `A-专家团优化开发交接包/shared/schemas/` and `shared/examples/`.
- Automated checks compare required and allowed top-level fields for the six valid fixtures, validate the sample command payload shape, and inspect the forged-actor and missing-lease fixtures.
- The full Draft 2020-12 schemas were not executed by a standards-compliant validator because no `jsonschema` package is installed. Nested types, patterns, `oneOf`, and all conditional branches are not comprehensively validated by the lightweight test.
- No B-side service, signed schema hash, or joint contract owner is available. Every result below is local-only.

## Mapping

| Contract | Local mapping | Status / decision |
|---|---|---|
| `task-create/1.0.0` | `create_task()` accepts the declared fields; `route_hint` is optional and defaults to `bounded_ad_hoc`. | Aligned after fixing an earlier local required-field mismatch. Local-only route policy remains draft. |
| `command/1.0.0` | `execute_command()` accepts the shared envelope and enforces action-specific payload field sets. Actor identity is server-local; client `actor_id` is rejected. | Field shape aligned for implemented actions; authorization is not equivalent to B-side identity/permission checks. |
| `artifact/1.0.0` | `register_artifact()` accepts a local file-registration request and returns `contract_artifact` with the shared DTO fields. | Output DTO field sets match. Local files use `locator.kind=local`; upload/managed storage requires an adapter. The local registration request is intentionally not the shared output DTO. |
| `gate-assessment/1.0.0` | The local assessor checks stage ID, input revision, policy version, threshold, evaluator kind, hard-check keys, applicability, and policy weights. | Shape is compatible, but the policy is draft-local. The supplied fixture uses `creative-gate/1.0.0`; local policy uses `gates/1.0.0`. The shared owner must decide the canonical policy-version naming before freeze. |
| `version-usage/1.0.0` | Shared fields are stored after validating desired manifest hash and downgrading client claims. | The local transport additionally accepts `command_id` and `idempotency_key`; these are local idempotency metadata and must be stripped from the shared DTO. Shared state `verified` is stored as `self_reported` unless evidence is independently verified; the database uses internal `evidence_verified` naming for a future trusted verifier. |
| `release-manifest/1.0.0` | Candidate creation emits schema version, package/version/route/contract/policy versions, hashed assets, validation refs, and compatibility metadata. | Local manifest shape follows the declared fields. `manifest_hash`, candidate status, and snapshot location are local release-record metadata, not manifest DTO fields. No release promotion occurs locally. |

## Outstanding Reconciliation

1. Jointly decide the canonical gate policy version and align the local assessment plus shared fixtures.
2. Confirm whether local idempotency metadata remains an adapter envelope or is standardized as a separate command wrapper.
3. Freeze the schema set and version/hash with A and B owners, then run a full JSON Schema validator against every positive and negative fixture.
4. Run the same serialized DTOs through the actual B service and compare accepted/rejected responses before enabling any authority handoff.
