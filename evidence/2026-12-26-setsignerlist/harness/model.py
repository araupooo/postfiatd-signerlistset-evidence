#!/usr/bin/env python3
"""Synthetic branch model of SetSignerList (SignerListSet) at a pin.

This harness is synthetic: it does NOT execute postfiatd, does not build or
link any upstream code, and observes no ledger. It mirrors, in pure Python
(standard library only), the branch order read from the pinned source:
the absent type amendment, the base checkExtraFeatures, getFlagsMask
(fixInvalidTxFlags gates tfUniversalMask, otherwise mask 0 allows any flag
bits), determineOperation (quorum plus entries is set, quorum zero without
entries is destroy, anything else is unknown), signer-entry deserialization
shape, validateQuorumAndSignerEntries (count, duplicates, per-signer
weight/self/tag in sorted order, quorum reachability), the absent preclaim
(base success), replaceSignerList (preemptive old-list removal, reserve
against the prior balance, owner-count rules with and without
featureMultiSignReserve, directory insertion, writeSignersToSLE), and
destroySignerList (alternative-key gate before removal). Signer entries are
modelled as (account, weight, tag) triples; tag None means no
sfWalletLocator. Effect lists record in-function order before the return
code; whether partial effects persist after a tec/tef return is
surrounding apply machinery, flagged in the report. One label
("format_rejected") is a modelling label for a path where the source
produces no TER at all.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

TF_FULLY_CANONICAL_SIG = 0x80000000
TF_INNER_BATCH_TXN = 0x40000000
TF_UNIVERSAL = TF_FULLY_CANONICAL_SIG | TF_INNER_BATCH_TXN
TF_UNIVERSAL_MASK = (~TF_UNIVERSAL) & 0xFFFFFFFF

MIN_MULTI_SIGNERS = 1
LSF_ONE_OWNER_COUNT = 0x00010000
DEFAULT_SIGNER_LIST_ID = 0

TX_FIELDS = (
    ("sfSignerQuorum", "soeREQUIRED"),
    ("sfSignerEntries", "soeOPTIONAL"),
    ("sfTransactionType", "soeREQUIRED"),
    ("sfFlags", "soeOPTIONAL"),
    ("sfSourceTag", "soeOPTIONAL"),
    ("sfAccount", "soeREQUIRED"),
    ("sfSequence", "soeREQUIRED"),
    ("sfPreviousTxnID", "soeOPTIONAL"),
    ("sfLastLedgerSequence", "soeOPTIONAL"),
    ("sfAccountTxnID", "soeOPTIONAL"),
    ("sfFee", "soeREQUIRED"),
    ("sfOperationLimit", "soeOPTIONAL"),
    ("sfMemos", "soeOPTIONAL"),
    ("sfSigningPubKey", "soeREQUIRED"),
    ("sfTicketSequence", "soeOPTIONAL"),
    ("sfTxnSignature", "soeOPTIONAL"),
    ("sfSigners", "soeOPTIONAL"),
    ("sfNetworkID", "soeOPTIONAL"),
    ("sfDelegate", "soeOPTIONAL"),
)

ALL_REQUIRED = frozenset(
    name for name, style in TX_FIELDS if style == "soeREQUIRED")


def format_check(present_fields):
    for name, style in TX_FIELDS:
        if style == "soeREQUIRED" and name not in present_fields:
            return "format_rejected"
    return "format_ok"


def gate(amendment=None, enabled=False):
    """invokePreflight feature gate. This type's amendment is uint256{},
    which getTxFeature maps to no feature, so no temDISABLED can fire
    from the type gate itself."""
    if amendment is not None and not enabled:
        return "temDISABLED"
    return "tesSUCCESS"


def flags_mask(fix_invalid_tx_flags=True):
    """SetSignerList::getFlagsMask: 0 means allow any flags."""
    return TF_UNIVERSAL_MASK if fix_invalid_tx_flags else 0


def flag_check(flags, fix_invalid_tx_flags=True, feature_batch=True):
    if flags & flags_mask(fix_invalid_tx_flags):
        return "temINVALID_FLAG"
    if flags & TF_INNER_BATCH_TXN and not feature_batch:
        return "temINVALID_FLAG"
    return "tesSUCCESS"


def deserialize(entries):
    """SignerEntries::deserialize shape: entries is a list of
    (fname_ok, account, weight, tag). Returns (error, signers)."""
    signers = []
    for fname_ok, account, weight, tag in entries:
        if not fname_ok:
            return ("temMALFORMED", [])
        signers.append((account, weight, tag))
    return ("tesSUCCESS", signers)


def determine_operation(quorum, entries):
    """SetSignerList::determineOperation. entries None means
    sfSignerEntries absent; otherwise the raw entry list. Returns
    (result, quorum, sorted_signers, operation)."""
    signers = []
    operation = "unknown"
    if quorum and entries is not None:
        error, signers = deserialize(entries)
        if error != "tesSUCCESS":
            return (error, quorum, [], operation)
        signers = sorted(signers, key=lambda entry: entry[0])
        operation = "set"
    elif quorum == 0 and entries is None:
        operation = "destroy"
    return ("tesSUCCESS", quorum, signers, operation)


def max_multi_signers(expanded_signer_list=False):
    return 32 if expanded_signer_list else 8


def validate(quorum, signers, account="alice",
             expanded_signer_list=False):
    """SetSignerList::validateQuorumAndSignerEntries in source order.
    signers must already be sorted by account."""
    count = len(signers)
    if count < MIN_MULTI_SIGNERS or count > max_multi_signers(
            expanded_signer_list):
        return "temMALFORMED"
    for previous, current in zip(signers, signers[1:]):
        if previous[0] == current[0]:
            return "temBAD_SIGNER"
    total_weight = 0
    for signer_account, weight, tag in signers:
        if weight <= 0:
            return "temBAD_WEIGHT"
        total_weight += weight
        if signer_account == account:
            return "temBAD_SIGNER"
        if tag is not None and not expanded_signer_list:
            return "temMALFORMED"
        # Signer accounts need not exist: phantom signers are allowed.
    if quorum <= 0 or total_weight < quorum:
        return "temBAD_QUORUM"
    return "tesSUCCESS"


def own_preflight(quorum, entries, account="alice",
                  expanded_signer_list=False):
    """SetSignerList::preflight in source order."""
    result, quorum_value, signers, operation = determine_operation(
        quorum, entries)
    if result != "tesSUCCESS":
        return result
    if operation == "unknown":
        return "temMALFORMED"
    if operation == "set":
        return validate(quorum_value, signers, account,
                        expanded_signer_list)
    return "tesSUCCESS"


def signer_count_owner_delta(entry_count):
    """Legacy rule: 2 plus one per signer entry."""
    return 2 + entry_count


def remove_signers(list_present=True, stored_entry_count=2,
                   one_owner_count=True, dir_remove_ok=True):
    """removeSignersFromLedger. Returns (result, effects,
    owner_count_delta, erased). Absent list is already success."""
    effects = []
    if not list_present:
        return ("tesSUCCESS", tuple(effects), 0, False)
    if one_owner_count:
        delta = -1
    else:
        delta = -signer_count_owner_delta(stored_entry_count)
    if not dir_remove_ok:
        return ("tefBAD_LEDGER", tuple(effects), 0, False)
    effects.append("remove_owner_dir")
    effects.append("adjust_owner_count")
    effects.append("erase_signer_list")
    return ("tesSUCCESS", tuple(effects), delta, True)


def write_signers(account, quorum, signers, flags,
                  fix_include_keylet_fields=False,
                  expanded_signer_list=False):
    """writeSignersToSLE as a stored-entry dict. sfOwnerNode is set by
    the caller after directory insertion, not here."""
    entry = {}
    if fix_include_keylet_fields:
        entry["sfOwner"] = account
    entry["sfSignerQuorum"] = quorum
    entry["sfSignerListID"] = DEFAULT_SIGNER_LIST_ID
    if flags:
        entry["sfFlags"] = flags
    stored = []
    for signer_account, weight, tag in signers:
        stored_entry = {"sfAccount": signer_account,
                        "sfSignerWeight": weight}
        if expanded_signer_list and tag is not None:
            stored_entry["sfWalletLocator"] = tag
        stored.append(stored_entry)
    entry["sfSignerEntries"] = stored
    return entry


def replace_signer_list(account="alice", quorum=1,
                        signers=(("bob", 1, None),),
                        old_list_present=False, old_entry_count=2,
                        old_one_owner_count=True, old_dir_remove_ok=True,
                        account_present=True, owner_count_after_removal=0,
                        prior_balance=1000, reserve_for=lambda count: 100
                        + 10 * count, multi_sign_reserve=True,
                        dir_insert_ok=True,
                        fix_include_keylet_fields=False,
                        expanded_signer_list=False):
    """SetSignerList::replaceSignerList in source order. Returns
    (result, effects, state). reserve_for models accountReserve."""
    state = {"owner_count_delta": 0, "stored": None, "erased_old": False}
    effects = []
    result, remove_effects, remove_delta, erased = remove_signers(
        list_present=old_list_present,
        stored_entry_count=old_entry_count,
        one_owner_count=old_one_owner_count,
        dir_remove_ok=old_dir_remove_ok)
    effects.extend(remove_effects)
    state["owner_count_delta"] += remove_delta
    state["erased_old"] = erased
    if result != "tesSUCCESS":
        return (result, tuple(effects), state)
    if not account_present:
        return ("tefINTERNAL", tuple(effects), state)
    if multi_sign_reserve:
        added = 1
        flags = LSF_ONE_OWNER_COUNT
    else:
        added = signer_count_owner_delta(len(signers))
        flags = 0
    new_reserve = reserve_for(owner_count_after_removal + added)
    if prior_balance < new_reserve:
        return ("tecINSUFFICIENT_RESERVE", tuple(effects), state)
    state["stored"] = write_signers(
        account, quorum, signers, flags, fix_include_keylet_fields,
        expanded_signer_list)
    effects.append("insert_signer_list")
    if not dir_insert_ok:
        return ("tecDIR_FULL", tuple(effects), state)
    effects.append("dir_insert_owner_node")
    state["stored"]["sfOwnerNode"] = "page"
    effects.append("adjust_owner_count")
    state["owner_count_delta"] += added
    return ("tesSUCCESS", tuple(effects), state)


def destroy_signer_list(account_present=True, disable_master=False,
                        regular_key_present=False, **remove_kwargs):
    """SetSignerList::destroySignerList: the alternative-key gate runs
    before list existence is consulted."""
    if not account_present:
        return ("tefINTERNAL", (), {"owner_count_delta": 0,
                                    "erased": False})
    if disable_master and not regular_key_present:
        return ("tecNO_ALTERNATIVE_KEY", (),
                {"owner_count_delta": 0, "erased": False})
    result, effects, delta, erased = remove_signers(**remove_kwargs)
    return (result, effects,
            {"owner_count_delta": delta, "erased": erased})


def do_apply(operation, **kwargs):
    """SetSignerList::doApply dispatch on the preCompute operation."""
    if operation == "set":
        return replace_signer_list(**kwargs)
    if operation == "destroy":
        return destroy_signer_list(**kwargs)
    # UNREACHABLE in source; modelled return is temMALFORMED.
    return ("temMALFORMED", (), {"owner_count_delta": 0})


def apply_flow(present_fields=None, flags=0,
               fix_invalid_tx_flags=True, feature_batch=True,
               quorum=1, entries=((True, "bob", 1, None),),
               account="alice", expanded_signer_list=False,
               generic_preclaim="tesSUCCESS", **apply_kwargs):
    """Full modelled order: format, type gate, generic flag checks, own
    preflight, generic preclaim passthrough, base preclaim, doApply."""
    if present_fields is None:
        present_fields = ALL_REQUIRED
    if format_check(present_fields) != "format_ok":
        return ("format_rejected", (), None)
    result = gate()
    if result != "tesSUCCESS":
        return (result, (), None)
    result = flag_check(flags, fix_invalid_tx_flags, feature_batch)
    if result != "tesSUCCESS":
        return (result, (), None)
    result = own_preflight(quorum, entries, account,
                           expanded_signer_list)
    if result != "tesSUCCESS":
        return (result, (), None)
    if generic_preclaim != "tesSUCCESS":
        return (generic_preclaim, (), None)
    # No preclaim override: base preclaim is tesSUCCESS.
    _, quorum_value, signers, operation = determine_operation(
        quorum, entries)
    if operation == "set":
        apply_kwargs.setdefault("account", account)
        apply_kwargs.setdefault("quorum", quorum_value)
        apply_kwargs.setdefault("signers", tuple(signers))
        apply_kwargs.setdefault("expanded_signer_list",
                                expanded_signer_list)
    return do_apply(operation, **apply_kwargs)


def check(name, detail, condition):
    return {"case": name, "detail": detail, "pass": bool(condition)}


def entries(*specs):
    return [(True, account, weight, tag) for account, weight, tag in specs]


def many(count, weight=1):
    return entries(*[("s%02d" % i, weight, None) for i in range(count)])


def run_cases():
    cases = []
    add = cases.append

    # Format, gates, flags, determineOperation.
    add(check("format_quorum_required_entries_optional",
              "sfSignerQuorum plus common required fields is format "
              "ok without sfSignerEntries (destroy shape)",
              format_check(ALL_REQUIRED) == "format_ok"))
    add(check("format_missing_quorum_rejected",
              "sfSignerQuorum absent: construction rejects, no TER",
              format_check(ALL_REQUIRED - {"sfSignerQuorum"})
              == "format_rejected"))
    add(check("gate_no_amendment_never_disabled",
              "amendment uint256{} maps to no feature: type gate "
              "passes regardless of enabled state",
              gate() == "tesSUCCESS" and gate(enabled=True)
              == "tesSUCCESS"))
    add(check("flags_universal_only_with_fix",
              "fixInvalidTxFlags on: universal bits pass, any other "
              "bit is temINVALID_FLAG",
              flag_check(TF_UNIVERSAL) == "tesSUCCESS"
              and flag_check(0x00010000) == "temINVALID_FLAG"
              and flag_check(0xFFFFFFFF) == "temINVALID_FLAG"))
    add(check("flags_any_bit_allowed_without_fix",
              "fixInvalidTxFlags off: mask 0 allows any flag bits",
              flags_mask(False) == 0
              and flag_check(0xFFFFFFFF, fix_invalid_tx_flags=False)
              == "tesSUCCESS"))
    add(check("flags_inner_batch_without_batch_feature_invalid",
              "tfInnerBatchTxn without featureBatch -> "
              "temINVALID_FLAG in either mask state",
              flag_check(TF_INNER_BATCH_TXN, feature_batch=False)
              == "temINVALID_FLAG"
              and flag_check(TF_INNER_BATCH_TXN,
                             fix_invalid_tx_flags=False,
                             feature_batch=False) == "temINVALID_FLAG"))
    add(check("determine_set_quorum_and_entries_sorted",
              "quorum > 0 with entries is set; signers sorted by "
              "account for later stages",
              determine_operation(2, entries(("carol", 1, None),
                                             ("bob", 1, None)))
              == ("tesSUCCESS", 2,
                  [("bob", 1, None), ("carol", 1, None)], "set")))
    add(check("determine_destroy_quorum_zero_no_entries",
              "quorum 0 without sfSignerEntries is destroy",
              determine_operation(0, None)[3] == "destroy"
              and own_preflight(0, None) == "tesSUCCESS"))
    add(check("determine_unknown_quorum_without_entries",
              "quorum > 0 without entries is unknown -> temMALFORMED",
              determine_operation(1, None)[3] == "unknown"
              and own_preflight(1, None) == "temMALFORMED"))
    add(check("determine_unknown_zero_quorum_with_entries",
              "quorum 0 with entries present, even empty, is unknown "
              "-> temMALFORMED",
              own_preflight(0, entries(("bob", 1, None)))
              == "temMALFORMED"
              and own_preflight(0, []) == "temMALFORMED"))
    add(check("determine_empty_entries_set_count_malformed",
              "quorum > 0 with an empty entries array reaches "
              "validation and fails the minimum count",
              determine_operation(1, [])[3] == "set"
              and own_preflight(1, []) == "temMALFORMED"))
    add(check("deserialize_wrong_inner_name_malformed",
              "an entry whose field name is not sfSignerEntry -> "
              "temMALFORMED from deserialize, before validation",
              own_preflight(1, [(False, "bob", 1, None)])
              == "temMALFORMED"))

    # validateQuorumAndSignerEntries.
    add(check("validate_count_8_without_expanded_ok",
              "8 signers pass without featureExpandedSignerList",
              own_preflight(8, many(8)) == "tesSUCCESS"))
    add(check("validate_count_9_without_expanded_malformed",
              "9 signers without the feature -> temMALFORMED",
              own_preflight(9, many(9)) == "temMALFORMED"))
    add(check("validate_count_9_and_32_with_expanded_ok",
              "9 and 32 signers pass with featureExpandedSignerList",
              own_preflight(9, many(9), expanded_signer_list=True)
              == "tesSUCCESS"
              and own_preflight(32, many(32),
                                expanded_signer_list=True)
              == "tesSUCCESS"))
    add(check("validate_count_33_with_expanded_malformed",
              "33 signers exceed even the expanded maximum",
              own_preflight(33, many(33), expanded_signer_list=True)
              == "temMALFORMED"))
    add(check("validate_duplicate_signer_bad_signer",
              "duplicate signer account, any weight or tag -> "
              "temBAD_SIGNER after sorting",
              own_preflight(2, entries(("bob", 1, None),
                                       ("bob", 5, "tag")))
              == "temBAD_SIGNER"))
    add(check("validate_zero_weight_bad_weight",
              "a signer weight of zero -> temBAD_WEIGHT",
              own_preflight(1, entries(("bob", 0, None)))
              == "temBAD_WEIGHT"))
    add(check("validate_max_weight_ok",
              "weight 65535 (UINT16 maximum) is accepted",
              own_preflight(65535, entries(("bob", 65535, None)))
              == "tesSUCCESS"))
    add(check("validate_self_signer_bad_signer",
              "signer equal to the transaction account -> "
              "temBAD_SIGNER",
              own_preflight(1, entries(("alice", 1, None)),
                            account="alice") == "temBAD_SIGNER"))
    add(check("validate_phantom_signer_ok",
              "signer accounts need not exist in the ledger",
              own_preflight(1, entries(("ghost", 1, None)))
              == "tesSUCCESS"))
    add(check("validate_tag_without_expanded_malformed",
              "sfWalletLocator tag without featureExpandedSignerList "
              "-> temMALFORMED",
              own_preflight(1, entries(("bob", 1, "tag")))
              == "temMALFORMED"))
    add(check("validate_tag_with_expanded_ok",
              "tag with the feature passes validation",
              own_preflight(1, entries(("bob", 1, "tag")),
                            expanded_signer_list=True)
              == "tesSUCCESS"))
    add(check("validate_quorum_equal_total_weight_ok",
              "quorum equal to total weight is reachable",
              own_preflight(3, entries(("bob", 1, None),
                                       ("carol", 2, None)))
              == "tesSUCCESS"))
    add(check("validate_quorum_above_total_bad_quorum",
              "quorum one above total weight -> temBAD_QUORUM",
              own_preflight(4, entries(("bob", 1, None),
                                       ("carol", 2, None)))
              == "temBAD_QUORUM"))
    add(check("validate_quorum_uint32_max_bad_quorum",
              "quorum 4294967295 against small weights -> "
              "temBAD_QUORUM; the accumulator is 64-bit",
              own_preflight(4294967295, entries(("bob", 1, None)))
              == "temBAD_QUORUM"))
    add(check("validate_count_before_duplicate",
              "9 entries with duplicates and no expanded feature "
              "fail on count first: temMALFORMED, not temBAD_SIGNER",
              own_preflight(9, many(8) + [(True, "s00", 1, None)])
              == "temMALFORMED"))
    add(check("validate_duplicate_before_weight_and_self",
              "duplicate check precedes the per-signer loop",
              own_preflight(1, entries(("alice", 0, None),
                                       ("alice", 0, None)),
                            account="alice") == "temBAD_SIGNER"))
    add(check("validate_sorted_loop_order",
              "per-signer loop runs in sorted account order: an "
              "earlier tag failure masks a later zero weight, and "
              "weight precedes self within one entry",
              own_preflight(2, entries(("zoe", 0, None),
                                       ("bob", 1, "tag")))
              == "temMALFORMED"
              and own_preflight(1, entries(("alice", 0, None)),
                                account="alice") == "temBAD_WEIGHT"))

    # replaceSignerList / writeSignersToSLE.
    add(check("replace_create_multisign_reserve_owner_plus1",
              "featureMultiSignReserve on: owner count +1 and "
              "lsfOneOwnerCount stored",
              replace_signer_list()[0] == "tesSUCCESS"
              and replace_signer_list()[2]["owner_count_delta"] == 1
              and replace_signer_list()[2]["stored"]["sfFlags"]
              == LSF_ONE_OWNER_COUNT))
    add(check("replace_create_legacy_one_signer_owner_plus3",
              "feature off, 1 signer: owner count +(2+1), no flags "
              "field stored",
              replace_signer_list(multi_sign_reserve=False)[2]
              ["owner_count_delta"] == 3
              and "sfFlags" not in replace_signer_list(
                  multi_sign_reserve=False)[2]["stored"]))
    add(check("replace_create_legacy_eight_signers_owner_plus10",
              "feature off, 8 signers: owner count +(2+8)",
              replace_signer_list(
                  signers=tuple((a, w, t) for _, a, w, t in many(8)),
                  multi_sign_reserve=False)[2]["owner_count_delta"]
              == 10))
    add(check("replace_existing_one_owner_net_zero",
              "replacing a one-owner-count list under the feature "
              "nets owner count 0 and erases the old list first",
              replace_signer_list(old_list_present=True)[2]
              ["owner_count_delta"] == 0
              and replace_signer_list(old_list_present=True)[1][0]
              == "remove_owner_dir"))
    add(check("replace_legacy_old_new_feature_owner_delta",
              "legacy 8-entry old list replaced under the feature: "
              "-10 then +1",
              replace_signer_list(old_list_present=True,
                                  old_entry_count=8,
                                  old_one_owner_count=False)[2]
              ["owner_count_delta"] == -9))
    add(check("replace_reserve_exact_prior_balance_passes",
              "prior balance equal to the new reserve passes; the "
              "fee may dip into reserve",
              replace_signer_list(prior_balance=110,
                                  owner_count_after_removal=0)[0]
              == "tesSUCCESS"))
    add(check("replace_reserve_below_insufficient_after_removal",
              "prior balance below reserve -> "
              "tecINSUFFICIENT_RESERVE, after the old list removal "
              "effect in-function",
              replace_signer_list(old_list_present=True,
                                  prior_balance=109)[0]
              == "tecINSUFFICIENT_RESERVE"
              and replace_signer_list(old_list_present=True,
                                      prior_balance=109)[2]
              ["erased_old"] is True))
    add(check("replace_old_removal_failure_propagates",
              "old-list directory removal failure -> tefBAD_LEDGER "
              "before reserve or insert",
              replace_signer_list(old_list_present=True,
                                  old_dir_remove_ok=False)[0]
              == "tefBAD_LEDGER"))
    add(check("replace_account_missing_internal",
              "account entry absent after old removal -> "
              "tefINTERNAL",
              replace_signer_list(account_present=False)[0]
              == "tefINTERNAL"))
    add(check("replace_dir_full_after_insert",
              "owner-dir insert failure -> tecDIR_FULL after the "
              "entry insert, before owner count adjustment",
              replace_signer_list(dir_insert_ok=False)[0]
              == "tecDIR_FULL"
              and replace_signer_list(dir_insert_ok=False)[1][-1]
              == "insert_signer_list"))
    add(check("write_owner_field_fix_gated",
              "sfOwner written only with fixIncludeKeyletFields",
              write_signers("alice", 1, [("bob", 1, None)], 0,
                            fix_include_keylet_fields=True)["sfOwner"]
              == "alice"
              and "sfOwner" not in write_signers(
                  "alice", 1, [("bob", 1, None)], 0)))
    add(check("write_quorum_list_id_zero_and_entries",
              "stored quorum, sfSignerListID always 0, entries in "
              "sorted order with weights",
              replace_signer_list(quorum=2,
                                  signers=(("bob", 1, None),
                                           ("carol", 2, None)))[2]
              ["stored"]["sfSignerListID"] == 0
              and replace_signer_list(quorum=2,
                                      signers=(("bob", 1, None),
                                               ("carol", 2, None)))[2]
              ["stored"]["sfSignerEntries"][1]["sfSignerWeight"]
              == 2))
    add(check("write_tag_only_with_expanded_feature",
              "tag stored as sfWalletLocator only with "
              "featureExpandedSignerList, even if present in input",
              write_signers("alice", 1, [("bob", 1, "tag")], 0,
                            expanded_signer_list=True)
              ["sfSignerEntries"][0]["sfWalletLocator"] == "tag"
              and "sfWalletLocator" not in write_signers(
                  "alice", 1, [("bob", 1, "tag")], 0)
              ["sfSignerEntries"][0]))
    add(check("write_owner_node_set_by_caller_after_dir",
              "sfOwnerNode appears only after successful directory "
              "insertion in replace",
              replace_signer_list()[2]["stored"]["sfOwnerNode"]
              == "page"
              and "sfOwnerNode" not in write_signers(
                  "alice", 1, [("bob", 1, None)], 0)))

    # destroySignerList / removeSignersFromLedger.
    add(check("destroy_master_enabled_removes_list",
              "master enabled: list removed, owner count -1 for a "
              "one-owner-count list, erase last",
              destroy_signer_list(list_present=True)[0]
              == "tesSUCCESS"
              and destroy_signer_list(list_present=True)[1][-1]
              == "erase_signer_list"
              and destroy_signer_list(list_present=True)[2]
              ["owner_count_delta"] == -1))
    add(check("destroy_no_list_master_enabled_success",
              "destroying an absent list is tesSUCCESS with no "
              "effects",
              destroy_signer_list(list_present=False)
              == ("tesSUCCESS", (),
                  {"owner_count_delta": 0, "erased": False})))
    add(check("destroy_disable_master_no_regular_no_alternative",
              "lsfDisableMaster without sfRegularKey -> "
              "tecNO_ALTERNATIVE_KEY",
              destroy_signer_list(disable_master=True,
                                  list_present=True)[0]
              == "tecNO_ALTERNATIVE_KEY"))
    add(check("destroy_disable_master_with_regular_ok",
              "lsfDisableMaster with a regular key may destroy",
              destroy_signer_list(disable_master=True,
                                  regular_key_present=True,
                                  list_present=True)[0]
              == "tesSUCCESS"))
    add(check("destroy_gate_before_list_existence",
              "alternative-key gate fires even when no list exists",
              destroy_signer_list(disable_master=True,
                                  list_present=False)[0]
              == "tecNO_ALTERNATIVE_KEY"))
    add(check("destroy_legacy_list_owner_minus_2plusn",
              "legacy stored list releases 2 + stored entry count",
              destroy_signer_list(list_present=True,
                                  stored_entry_count=8,
                                  one_owner_count=False)[2]
              ["owner_count_delta"] == -10))
    add(check("remove_uses_stored_count_not_transaction",
              "removal delta comes from the stored entry count and "
              "stored lsfOneOwnerCount flag, not the transaction",
              remove_signers(stored_entry_count=1,
                             one_owner_count=False)[2] == -3
              and remove_signers(stored_entry_count=8,
                                 one_owner_count=True)[2] == -1))
    add(check("remove_dir_failure_bad_ledger_no_erase",
              "directory removal failure -> tefBAD_LEDGER, no "
              "owner delta, no erase",
              remove_signers(dir_remove_ok=False)
              == ("tefBAD_LEDGER", (), 0, False)))
    add(check("destroy_account_missing_internal",
              "account entry absent at destroy -> tefINTERNAL "
              "before the alternative-key gate",
              destroy_signer_list(account_present=False,
                                  disable_master=True)[0]
              == "tefINTERNAL"))
    add(check("apply_unknown_operation_unreachable_malformed",
              "doApply default is UNREACHABLE with temMALFORMED; "
              "preflight and preCompute exclude unknown",
              do_apply("unknown")[0] == "temMALFORMED"
              and own_preflight(1, None) == "temMALFORMED"))

    # Full flow ordering.
    add(check("flow_precedence_chain",
              "format before flags before own preflight before "
              "generic preclaim before doApply; base preclaim adds "
              "no check",
              apply_flow(present_fields=ALL_REQUIRED
                         - {"sfSignerQuorum"}, flags=1)[0]
              == "format_rejected"
              and apply_flow(flags=1, quorum=0, entries=None)[0]
              == "temINVALID_FLAG"
              and apply_flow(quorum=1, entries=None,
                             generic_preclaim="terPRE_SEQ")[0]
              == "temMALFORMED"
              and apply_flow(generic_preclaim="terPRE_SEQ")[0]
              == "terPRE_SEQ"
              and apply_flow(prior_balance=0)[0]
              == "tecINSUFFICIENT_RESERVE"))
    add(check("flow_full_success_set",
              "valid set end to end: tesSUCCESS, stored list with "
              "owner node, owner count +1",
              apply_flow()[0] == "tesSUCCESS"
              and apply_flow()[2]["stored"]["sfSignerQuorum"] == 1))
    add(check("flow_full_success_destroy",
              "valid destroy end to end: tesSUCCESS, erased",
              apply_flow(quorum=0, entries=None,
                         list_present=True)[0] == "tesSUCCESS"
              and apply_flow(quorum=0, entries=None,
                             list_present=True)[2]["erased"] is True))

    return cases


def main():
    results = run_cases()
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    compact = json.dumps(results, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    payload = {
        "pin": PIN,
        "passed": passed,
        "total": total,
        "overall_pass": passed == total,
        "digest": digest,
        "cases": results,
    }
    sys.stdout.write(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    if passed == total:
        sys.stderr.write(
            "HARNESS PASS: %d/%d cases passed\n" % (passed, total))
    else:
        sys.stderr.write(
            "HARNESS FAIL: %d/%d cases passed\n" % (passed, total))
    sys.stderr.write("digest: %s\n" % digest)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
