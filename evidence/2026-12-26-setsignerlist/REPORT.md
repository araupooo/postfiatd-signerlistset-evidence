# SetSignerList — source evidence report

Pinned upstream: `postfiatorg/postfiatd` at commit `0085a1ff885d6a446369cf73a4430f75af22be55`. Every line citation below was taken
from a local checkout of that commit with `grep -n` / direct reading; no other source was used for line numbers.

Labels: [FAKTA] is a fact read directly from the pinned source, with its citation (source-proven). [ANALISIS] is modelled inference
about how those facts compose. [ESTIMASI] is a numeric example computed from a stated rule, not a measured value. The accompanying
harness (`harness/model.py`) is synthetic: it does not execute postfiatd, builds and links no upstream code, and observes no ledger.
It mirrors branch order only. Section A8 separates what is source-proven, what is only modelled, and what is unproven / not
executed.

## A1. Format, feature gates, and flags

- [FAKTA] The transaction type is `ttSIGNER_LIST_SET`, numeric type 12, named `SignerListSet` in the macro
  (`include/xrpl/protocol/detail/transactions.macro:193`), handled by class `SetSignerList`
  (`src/xrpld/app/tx/detail/SetSignerList.h:38`), with `SignerListSet` as an alias for that class
  (`src/xrpld/app/tx/detail/SetSignerList.h:99`). The macro comment states the type modifies the signer list associated with
  an account, and that the entries are optional because a list is deleted by setting the quorum to zero and omitting them
  (`include/xrpl/protocol/detail/transactions.macro:188-190`).
- [FAKTA] The macro entry marks the type `Delegation::notDelegatable`
  (`include/xrpl/protocol/detail/transactions.macro:194`), gives it amendment `uint256{}`
  (`include/xrpl/protocol/detail/transactions.macro:195`), and assigns `noPriv`
  (`include/xrpl/protocol/detail/transactions.macro:196`).
- [FAKTA] The type-specific format lists one required field, `sfSignerQuorum`, and one optional field, `sfSignerEntries`
  (`include/xrpl/protocol/detail/transactions.macro:197-200`). Field codes: `sfSignerQuorum` UINT32 code 35
  (`include/xrpl/protocol/detail/sfields.macro:103`) and `sfSignerEntries` ARRAY code 4
  (`include/xrpl/protocol/detail/sfields.macro:421`). Inner entries carry `sfAccount` ACCOUNT code 1
  (`include/xrpl/protocol/detail/sfields.macro:324`), `sfSignerWeight` UINT16 code 3
  (`include/xrpl/protocol/detail/sfields.macro:52`), and optional `sfWalletLocator` UINT256 code 7
  (`include/xrpl/protocol/detail/sfields.macro:191`).
- [FAKTA] The common fields shared by all transaction formats are added to the type-specific fields
  (`src/libxrpl/protocol/TxFormats.cpp:58-60`): required `sfTransactionType`, `sfAccount`, `sfSequence`, `sfFee`, and
  `sfSigningPubKey`, and optional `sfFlags`, `sfSourceTag`, `sfPreviousTxnID`, `sfLastLedgerSequence`, `sfAccountTxnID`,
  `sfOperationLimit`, `sfMemos`, `sfTicketSequence`, `sfTxnSignature`, `sfSigners`, `sfNetworkID`, and `sfDelegate`
  (`src/libxrpl/protocol/TxFormats.cpp:32-50`). A missing required field, including `sfSignerQuorum`, is rejected at
  transaction construction (`src/libxrpl/protocol/STTx.cpp:90-94`) before any result code exists.
- [ANALISIS] The harness labels that construction outcome `format_rejected`; it is a modelling label, not a TER from the
  source.
- [FAKTA] There is no feature gate for this type itself. The amendment slot is `uint256{}`
  (`include/xrpl/protocol/detail/transactions.macro:195`); the feature map is built from that slot
  (`src/libxrpl/protocol/Permissions.cpp:33-36`), and `getTxFeature` returns no feature when the stored value is `uint256{}`
  (`src/libxrpl/protocol/Permissions.cpp:158-160`). Generic preflight returns `temDISABLED` from the type gate only when a
  feature exists and is not enabled (`src/xrpld/app/tx/detail/Transactor.h:416-420`), so that return cannot fire for this
  type. There is also no `checkExtraFeatures` override, so the base implementation, which always returns true, applies
  (`src/xrpld/app/tx/detail/Transactor.h:293-295`).
- [FAKTA] The class uses the `Blocker` consequences factory (`src/xrpld/app/tx/detail/SetSignerList.h:48`) and keeps the
  operation, quorum, and signer list determined in `preCompute` as member state
  (`src/xrpld/app/tx/detail/SetSignerList.h:42-45`). Its declared surface is `getFlagsMask`, `preflight`, `doApply`,
  `preCompute`, and the static `removeFromLedger` interface used by account deletion, plus private
  `determineOperation`, `validateQuorumAndSignerEntries`, `replaceSignerList`, `destroySignerList`, and
  `writeSignersToSLE` (`src/xrpld/app/tx/detail/SetSignerList.h:55-96`). There is no `preclaim`, `checkPermission`, or
  `makeTxConsequences` override.
- [FAKTA] `noPriv` is privilege value `0x0000` (`src/xrpld/app/tx/detail/InvariantCheck.cpp:68-70`). Generic preflight
  order is type feature, extra features, `preflight1` (which receives the transactor's flag mask), the transactor's own
  `preflight`, `preflight2`, then `preflightSigValidated` (`src/xrpld/app/tx/detail/Transactor.h:416-434`).
- [FAKTA] `getFlagsMask` returns `tfUniversalMask` when `fixInvalidTxFlags` is enabled and 0 otherwise, with the comment
  that 0 means allow any flags (`src/xrpld/app/tx/detail/SetSignerList.cpp:80-85`). The universal bits are
  `tfFullyCanonicalSig` (`0x80000000`) and `tfInnerBatchTxn` (`0x40000000`), and `tfUniversalMask` is their complement
  (`include/xrpl/protocol/TxFlags.h:60-63`). This type has no flag bits of its own.
- [ESTIMASI] With `fixInvalidTxFlags` on, the permitted bits evaluate to `0xC0000000` and the mask to `0x3FFFFFFF`; with
  it off the mask is 0 and every bit pattern passes the mask check. The inner-batch check in `preflight1` is independent:
  `tfInnerBatchTxn` without `featureBatch` is `temINVALID_FLAG` in either mask state
  (`src/xrpld/app/tx/detail/Transactor.cpp:234-235`), and generic `preflight0` returns `temINVALID_FLAG` when
  `flags & flagMask` is nonzero (`src/xrpld/app/tx/detail/Transactor.cpp:87-93`).
- [FAKTA] Amendments consulted inside the transactor: `fixInvalidTxFlags` for the mask, `featureExpandedSignerList` for
  the signer maximum and tags, `featureMultiSignReserve` for owner count, and `fixIncludeKeyletFields` for writing
  `sfOwner` (cited in A2-A5). Their declarations are at `include/xrpl/protocol/detail/features.macro:56` (InvalidTxFlags
  fix), `include/xrpl/protocol/detail/features.macro:97` (ExpandedSignerList), and
  `include/xrpl/protocol/detail/features.macro:115` (MultiSignReserve), all supported with default-yes voting;
  `fixIncludeKeyletFields` is supported with default-no voting (`include/xrpl/protocol/detail/features.macro:38`).
- [FAKTA] The ledger entry is `ltSIGNER_LIST`, code `0x0053` (`include/xrpl/protocol/detail/ledger_entries.macro:122`),
  with optional `sfOwner` and required `sfOwnerNode`, `sfSignerQuorum`, `sfSignerEntries`, `sfSignerListID`,
  `sfPreviousTxnID`, and `sfPreviousTxnLgrSeq` (`include/xrpl/protocol/detail/ledger_entries.macro:123-130`).
  `sfSignerListID` is UINT32 code 38 (`include/xrpl/protocol/detail/sfields.macro:106`) and is always written as the
  default value 0 (`src/xrpld/app/tx/detail/SetSignerList.cpp:40`,
  `src/xrpld/app/tx/detail/SetSignerList.cpp:432-433`).

## A2. determineOperation and preflight

- [FAKTA] `determineOperation` reads `sfSignerQuorum` and whether `sfSignerEntries` is present
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:52-58`). Quorum nonzero with entries present deserializes the entries,
  propagates a deserialize error, sorts the signers by account, and yields operation `set`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:59-71`). Quorum zero without entries yields `destroy`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:73-75`). Anything else — quorum nonzero without entries, or quorum zero with
  entries present even if empty — remains `unknown` (`src/xrpld/app/tx/detail/SetSignerList.cpp:55-77`).
- [FAKTA] Deserialization rejects any element whose field name is not `sfSignerEntry` with `temMALFORMED`, and otherwise
  extracts account, weight, and the optional wallet-locator tag
  (`src/xrpld/app/tx/detail/SignerEntries.cpp:47-67`).
- [FAKTA] Own preflight runs `determineOperation`, propagates its error, returns `temMALFORMED` for `unknown`, validates
  quorum and entries only for `set`, and otherwise returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:87-120`). The destroy shape therefore receives no validation in preflight:
  no alternative-key, reserve, or account-existence check happens until apply (A5).
- [FAKTA] `validateQuorumAndSignerEntries` step 1: signer count below `minMultiSigners` (1) or above
  `maxMultiSigners(rules)` gives `temMALFORMED` (`src/xrpld/app/tx/detail/SetSignerList.cpp:268-277`), where the maximum
  is 8 when rules are supplied and `featureExpandedSignerList` is off, and 32 otherwise
  (`include/xrpl/protocol/STTx.h:53-63`).
- [FAKTA] Step 2: adjacent duplicates in the sorted list give `temBAD_SIGNER`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:279-289`); equality is by signer account, so duplicates fail regardless of
  weight or tag. Step 3, per signer in sorted-account order: weight at or below zero gives `temBAD_WEIGHT`, the weight is
  accumulated into a 64-bit total, a signer equal to the transaction account gives `temBAD_SIGNER`, and a present tag
  without `featureExpandedSignerList` gives `temMALFORMED`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:291-323`). A comment states signer accounts are not verified to exist;
  phantom accounts are permitted (`src/xrpld/app/tx/detail/SetSignerList.cpp:321-322`).
- [FAKTA] Step 4: quorum at or below zero, or total weight below quorum, gives `temBAD_QUORUM`; otherwise `tesSUCCESS`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:325-331`).
- [ANALISIS] The quorum-at-or-below-zero arm is unreachable through the set path, which requires a nonzero quorum before
  validation. Ordering consequences: count masks duplicates, duplicates mask the per-signer loop, and inside the loop the
  sorted order decides which signer's defect is reported first, with weight before self-reference within one entry.
- [ESTIMASI] Eight signers of weight 1 with quorum 8 pass without the expanded feature; nine such signers fail on count
  alone. A single signer of weight 65535 (the UINT16 maximum) can satisfy any quorum up to 65535, and a quorum of
  4294967295 against total weight 1 is `temBAD_QUORUM` with no accumulator overflow because the total is 64-bit.

## A3. Preclaim: none of its own

- [FAKTA] There is no `preclaim` override, so the base `Transactor::preclaim` applies, which does nothing after the
  generic checks and returns `tesSUCCESS` (`src/xrpld/app/tx/detail/Transactor.h:232-238`). Before it, generic dispatch
  performs sequence-proxy, prior-transaction/last-ledger, and signature checks, then fee and permission checks, returning
  early on any failure (`src/xrpld/app/tx/detail/applySteps.cpp:196-221`).
- [ANALISIS] Account existence, reserve, directory state, and the alternative-key condition are therefore all apply-stage
  outcomes (A4-A5); nothing in preclaim reads the existing signer list. The harness models the generic stage as a
  passthrough and the base preclaim as success.

## A4. Apply: replaceSignerList and writeSignersToSLE

- [FAKTA] `preCompute` re-runs `determineOperation`, asserts success and a known operation, stores quorum, signers, and
  operation, and calls the base `preCompute` (`src/xrpld/app/tx/detail/SetSignerList.cpp:143-160`). `doApply` dispatches
  `set` to `replaceSignerList` and `destroy` to `destroySignerList`; the default is `UNREACHABLE` with `temMALFORMED`,
  coverage-excluded (`src/xrpld/app/tx/detail/SetSignerList.cpp:122-141`).
- [FAKTA] `replaceSignerList` first removes any old signer list preemptively, with the comment that this may reduce the
  reserve and is therefore done before checking it, and propagates a removal error
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:340-350`). It then peeks the account entry, absent giving `tefINTERNAL`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:352-354`).
- [FAKTA] Owner-count accounting: by default the new list adds 1 and carries `lsfOneOwnerCount` (`0x00010000`,
  `include/xrpl/protocol/LedgerFormats.h:173`); without `featureMultiSignReserve` it adds the legacy delta of 2 plus the
  signer count and carries no flag (`src/xrpld/app/tx/detail/SetSignerList.cpp:356-367`,
  `src/xrpld/app/tx/detail/SetSignerList.cpp:168-193`).
- [FAKTA] The new reserve is `accountReserve(oldOwnerCount + addedOwnerCount)`, with the owner count read after the old
  list removal, and is compared against the prior (pre-fee) balance so the fee may dip into reserve; below it the result
  is `tecINSUFFICIENT_RESERVE` (`src/xrpld/app/tx/detail/SetSignerList.cpp:369-376`).
- [ESTIMASI] Legacy accounting: a 1-signer list costs 3 owner-count units and an 8-signer list costs 10. Replacing a
  one-owner-count list under `featureMultiSignReserve` nets 0; replacing a legacy 8-entry list under the feature nets
  -10 + 1 = -9. Prior balance exactly equal to the new reserve passes.
- [FAKTA] The new entry is inserted and populated by `writeSignersToSLE`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:378-381`), inserted into the owner directory with `tecDIR_FULL` on failure
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:384-392`), the directory page stored as `sfOwnerNode`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:394`), and the owner count adjusted by the added amount before returning
  `tesSUCCESS` (`src/xrpld/app/tx/detail/SetSignerList.cpp:396-399`).
- [FAKTA] `writeSignersToSLE` writes `sfOwner` only when `fixIncludeKeyletFields` is enabled, then quorum,
  `sfSignerListID` 0, and `sfFlags` only when nonzero (`src/xrpld/app/tx/detail/SetSignerList.cpp:427-435`). Entries are
  written in sorted order with account and weight, and the wallet-locator tag only when
  `featureExpandedSignerList` is enabled and a tag is present, described in the source as a defensive check
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:437-457`). It does not write `sfOwnerNode`; the caller does that after
  directory insertion.
- [ANALISIS] Replacement is whole-list, never incremental: the old entry is erased and a new one created even for a
  one-weight change, and the reserve comparison uses the post-removal owner count, so shrinking a legacy list can make a
  replacement affordable that a fresh creation would not be. The old-list removal and the new-entry insert both precede
  later failure returns in-function; persistence after a tec return is apply machinery (A8).

## A5. Apply: destroySignerList and removal

- [FAKTA] `destroySignerList` peeks the account entry, absent giving `tefINTERNAL`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:406-410`). Destroying is allowed only if the master key is enabled or a
  regular key exists: `lsfDisableMaster` (`0x00100000`, `include/xrpl/protocol/LedgerFormats.h:131`) without
  `sfRegularKey` gives `tecNO_ALTERNATIVE_KEY` (`src/xrpld/app/tx/detail/SetSignerList.cpp:412-414`). Only then does it
  delegate to the removal helper (`src/xrpld/app/tx/detail/SetSignerList.cpp:416-419`).
- [ANALISIS] The alternative-key gate runs before list existence is consulted, so destroying a nonexistent list with a
  disabled master and no regular key still fails, while the same destroy with the master enabled succeeds as a no-op.
- [FAKTA] The removal helper peeks the stored list; absent is already `tesSUCCESS`
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:203-210`). The owner-count release is -1 when the stored entry carries
  `lsfOneOwnerCount`, otherwise the negated legacy delta computed from the stored entry count
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:212-222`). Directory removal failure is `tefBAD_LEDGER`, coverage-excluded
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:224-232`); then the owner count is adjusted and the entry erased
  (`src/xrpld/app/tx/detail/SetSignerList.cpp:234-243`). The static `removeFromLedger` builds the keylets and delegates,
  and is the interface used by account deletion (`src/xrpld/app/tx/detail/SetSignerList.cpp:246-259`).
- [ANALISIS] Removal accounting reads the stored entry, not the transaction and not current feature state for the delta
  shape: a legacy list releases 2 + stored count even if `featureMultiSignReserve` has since enabled, because the stored
  flag, not the feature, selects the rule.

## A6. Ordering composition

- [ANALISIS] The complete modelled order is: format construction; the absent type gate and base extra-features; generic
  flag checks (mask, then inner-batch); own preflight (`determineOperation`, unknown rejection, then validation for set);
  generic preclaim passthrough; base preclaim; `preCompute`; then `doApply` (replace: old removal, account peek, reserve,
  insert and write, directory, owner count; destroy: account peek, alternative-key gate, removal). Each stage's failure
  masks every later stage.
- [ANALISIS] `temMALFORMED` arises at four depths: unknown operation shape, wrong inner entry name, signer count out of
  range, and tag without the expanded feature. `temBAD_SIGNER` means both duplicate signer and self-signer. Feature state
  changes outcomes without any input change: arbitrary flag bits flip with `fixInvalidTxFlags`, the signer maximum and
  tags flip with `featureExpandedSignerList`, owner-count cost flips with `featureMultiSignReserve`, and `sfOwner`
  appears with `fixIncludeKeyletFields`. Any evidence statement about this type that omits feature state is incomplete.
- [FAKTA] `tesSUCCESS` is code 0 (`include/xrpl/protocol/TER.h:244`). `temMALFORMED` is -299
  (`include/xrpl/protocol/TER.h:87`), with `temINVALID_FLAG` (`include/xrpl/protocol/TER.h:111`), `temBAD_SIGNER`
  (`include/xrpl/protocol/TER.h:115`), `temBAD_QUORUM` (`include/xrpl/protocol/TER.h:116`), and `temBAD_WEIGHT`
  (`include/xrpl/protocol/TER.h:117`) following in declaration order. `tefBAD_LEDGER`
  (`include/xrpl/protocol/TER.h:170`) and `tefINTERNAL` (`include/xrpl/protocol/TER.h:173`) follow `tefFAILURE` at -199
  (`include/xrpl/protocol/TER.h:166`). The tec codes here are explicit constants: `tecDIR_FULL` 121
  (`include/xrpl/protocol/TER.h:287`), `tecNO_ALTERNATIVE_KEY` 130 (`include/xrpl/protocol/TER.h:296`), and
  `tecINSUFFICIENT_RESERVE` 141 (`include/xrpl/protocol/TER.h:307`).
- [ANALISIS] Complete negative-case map, in the order the checks can first fire: missing `sfSignerQuorum` or common
  required field (construction rejection, no TER); a non-universal flag bit with `fixInvalidTxFlags` on, or inner-batch
  without `featureBatch` (`temINVALID_FLAG`); wrong inner entry name (`temMALFORMED`); unknown operation shape
  (`temMALFORMED`); signer count out of range (`temMALFORMED`); duplicate signer (`temBAD_SIGNER`); zero weight
  (`temBAD_WEIGHT`); self-signer (`temBAD_SIGNER`); tag without the expanded feature (`temMALFORMED`); quorum above
  total weight (`temBAD_QUORUM`); generic preclaim failure (passthrough); old-list directory removal failure
  (`tefBAD_LEDGER`); account entry absent at apply (`tefINTERNAL`); prior balance below the new reserve
  (`tecINSUFFICIENT_RESERVE`); owner directory full (`tecDIR_FULL`); destroy with disabled master and no regular key
  (`tecNO_ALTERNATIVE_KEY`). No signer-existence, duplicate-list, or balance-transfer case exists in this transactor;
  replacing an existing list is the normal set path, not an error.

## A8. Limitations: proven, modelled, unproven

- Source-proven [FAKTA]: format and field codes, the absent type gate, the `fixInvalidTxFlags`-gated flag mask,
  `determineOperation` shapes, validation branch order and limits, the absent preclaim, replace order including
  preemptive old-list removal and post-removal reserve accounting, both owner-count rules, `writeSignersToSLE` field
  gating, the destroy alternative-key gate order, and removal accounting from the stored entry, as cited above, at the
  single pinned commit named at the top. Behaviour at any other commit is out of scope.
- Modelled only [ANALISIS]/[ESTIMASI]: the harness mirrors that branch order in Python with synthetic inputs, signer
  entries as (account, weight, tag) triples, the reserve as a modelled function of owner count, and generic preclaim as
  a passthrough. It does not execute postfiatd, does not serialize transactions, does not verify multisignatures, and
  observes no ledger, so it cannot evidence consensus, fee, sequence-proxy, ticket, delegation, or directory-page
  behaviour beyond the rules stated in the source. Owner-count and flag-mask arithmetic are modelled interpretations of
  the cited code, checked for internal consistency by the harness cases, not measured on a ledger. `Blocker` consequences
  semantics are not analysed beyond the factory name.
- Unproven / not executed: paths the source marks coverage-excluded (the `doApply` default, both directory-failure
  returns, and the account-absent `tefINTERNAL` returns) are modelled from the code text; no claim is made that upstream
  tests reach them. Partial-effect persistence after a tec or tef return (old list removed before
  `tecINSUFFICIENT_RESERVE`, new entry inserted before `tecDIR_FULL`), invariant enforcement, metadata contents, and
  owner-count confinement at its limits are not analysed beyond the cited order. The missing-required-field path produces
  no TER in the source; its harness label is a modelling label, flagged wherever it appears.
