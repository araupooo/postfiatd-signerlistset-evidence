# Claim index — SetSignerList

Pinned upstream commit `0085a1ff885d6a446369cf73a4430f75af22be55`. One row per harness case in `harness/model.py`, in harness order. The harness is synthetic and does not execute postfiatd.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| C1 | `include/xrpl/protocol/detail/transactions.macro:193-200; src/libxrpl/protocol/TxFormats.cpp:32-50`; `format_quorum_required_entries_optional` | format ok | verified |
| C2 | `include/xrpl/protocol/detail/transactions.macro:197-200; src/libxrpl/protocol/STTx.cpp:90-94`; `format_missing_quorum_rejected` | format_rejected (modelling label, no TER) | verified |
| C3 | `include/xrpl/protocol/detail/transactions.macro:195; src/libxrpl/protocol/Permissions.cpp:158-160`; `gate_no_amendment_never_disabled` | tesSUCCESS, no temDISABLED | verified |
| C4 | `src/xrpld/app/tx/detail/SetSignerList.cpp:80-85; include/xrpl/protocol/TxFlags.h:60-63`; `flags_universal_only_with_fix` | tesSUCCESS / temINVALID_FLAG | verified |
| C5 | `src/xrpld/app/tx/detail/SetSignerList.cpp:80-85`; `flags_any_bit_allowed_without_fix` | tesSUCCESS, mask 0 | verified |
| C6 | `src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_inner_batch_without_batch_feature_invalid` | temINVALID_FLAG | verified |
| C7 | `src/xrpld/app/tx/detail/SetSignerList.cpp:52-71`; `determine_set_quorum_and_entries_sorted` | set, sorted signers | verified |
| C8 | `src/xrpld/app/tx/detail/SetSignerList.cpp:73-75,87-120`; `determine_destroy_quorum_zero_no_entries` | destroy; tesSUCCESS | verified |
| C9 | `src/xrpld/app/tx/detail/SetSignerList.cpp:52-77,95-101`; `determine_unknown_quorum_without_entries` | temMALFORMED | verified |
| C10 | `src/xrpld/app/tx/detail/SetSignerList.cpp:52-77,95-101`; `determine_unknown_zero_quorum_with_entries` | temMALFORMED | verified |
| C11 | `src/xrpld/app/tx/detail/SetSignerList.cpp:59-71,268-277`; `determine_empty_entries_set_count_malformed` | temMALFORMED (count) | verified |
| C12 | `src/xrpld/app/tx/detail/SignerEntries.cpp:47-58`; `deserialize_wrong_inner_name_malformed` | temMALFORMED | verified |
| C13 | `src/xrpld/app/tx/detail/SetSignerList.cpp:268-277; include/xrpl/protocol/STTx.h:53-63`; `validate_count_8_without_expanded_ok` | tesSUCCESS | verified |
| C14 | `src/xrpld/app/tx/detail/SetSignerList.cpp:268-277; include/xrpl/protocol/STTx.h:53-63`; `validate_count_9_without_expanded_malformed` | temMALFORMED | verified |
| C15 | `src/xrpld/app/tx/detail/SetSignerList.cpp:268-277; include/xrpl/protocol/STTx.h:53-63`; `validate_count_9_and_32_with_expanded_ok` | tesSUCCESS | verified |
| C16 | `src/xrpld/app/tx/detail/SetSignerList.cpp:268-277`; `validate_count_33_with_expanded_malformed` | temMALFORMED | verified |
| C17 | `src/xrpld/app/tx/detail/SetSignerList.cpp:279-289`; `validate_duplicate_signer_bad_signer` | temBAD_SIGNER | verified |
| C18 | `src/xrpld/app/tx/detail/SetSignerList.cpp:298-304`; `validate_zero_weight_bad_weight` | temBAD_WEIGHT | verified |
| C19 | `src/xrpld/app/tx/detail/SetSignerList.cpp:298-306; include/xrpl/protocol/detail/sfields.macro:52`; `validate_max_weight_ok` | tesSUCCESS | verified |
| C20 | `src/xrpld/app/tx/detail/SetSignerList.cpp:308-312`; `validate_self_signer_bad_signer` | temBAD_SIGNER | verified |
| C21 | `src/xrpld/app/tx/detail/SetSignerList.cpp:321-322`; `validate_phantom_signer_ok` | tesSUCCESS | verified |
| C22 | `src/xrpld/app/tx/detail/SetSignerList.cpp:314-320`; `validate_tag_without_expanded_malformed` | temMALFORMED | verified |
| C23 | `src/xrpld/app/tx/detail/SetSignerList.cpp:314-320`; `validate_tag_with_expanded_ok` | tesSUCCESS | verified |
| C24 | `src/xrpld/app/tx/detail/SetSignerList.cpp:325-331`; `validate_quorum_equal_total_weight_ok` | tesSUCCESS | verified |
| C25 | `src/xrpld/app/tx/detail/SetSignerList.cpp:325-329`; `validate_quorum_above_total_bad_quorum` | temBAD_QUORUM | verified |
| C26 | `src/xrpld/app/tx/detail/SetSignerList.cpp:296,325-329`; `validate_quorum_uint32_max_bad_quorum` | temBAD_QUORUM | verified |
| C27 | `src/xrpld/app/tx/detail/SetSignerList.cpp:268-289`; `validate_count_before_duplicate` | temMALFORMED before duplicate | verified |
| C28 | `src/xrpld/app/tx/detail/SetSignerList.cpp:279-323`; `validate_duplicate_before_weight_and_self` | temBAD_SIGNER before loop | verified |
| C29 | `src/xrpld/app/tx/detail/SetSignerList.cpp:291-323`; `validate_sorted_loop_order` | earliest sorted defect wins | verified |
| C30 | `src/xrpld/app/tx/detail/SetSignerList.cpp:356-367,378-399`; `replace_create_multisign_reserve_owner_plus1` | tesSUCCESS, owner count +1 | verified |
| C31 | `src/xrpld/app/tx/detail/SetSignerList.cpp:168-193,360-367`; `replace_create_legacy_one_signer_owner_plus3` | owner count +3, no sfFlags | verified |
| C32 | `src/xrpld/app/tx/detail/SetSignerList.cpp:168-193,360-367`; `replace_create_legacy_eight_signers_owner_plus10` | owner count +10 | verified |
| C33 | `src/xrpld/app/tx/detail/SetSignerList.cpp:340-367`; `replace_existing_one_owner_net_zero` | net owner count 0, old erased first | verified |
| C34 | `src/xrpld/app/tx/detail/SetSignerList.cpp:212-222,356-367`; `replace_legacy_old_new_feature_owner_delta` | owner count -9 | verified |
| C35 | `src/xrpld/app/tx/detail/SetSignerList.cpp:369-376`; `replace_reserve_exact_prior_balance_passes` | tesSUCCESS at equality | verified |
| C36 | `src/xrpld/app/tx/detail/SetSignerList.cpp:340-376`; `replace_reserve_below_insufficient_after_removal` | tecINSUFFICIENT_RESERVE after removal | verified |
| C37 | `src/xrpld/app/tx/detail/SetSignerList.cpp:340-350,224-232`; `replace_old_removal_failure_propagates` | tefBAD_LEDGER | verified |
| C38 | `src/xrpld/app/tx/detail/SetSignerList.cpp:352-354`; `replace_account_missing_internal` | tefINTERNAL | verified |
| C39 | `src/xrpld/app/tx/detail/SetSignerList.cpp:378-392`; `replace_dir_full_after_insert` | tecDIR_FULL after insert | verified |
| C40 | `src/xrpld/app/tx/detail/SetSignerList.cpp:427-435`; `write_owner_field_fix_gated` | sfOwner only with fix | verified |
| C41 | `src/xrpld/app/tx/detail/SetSignerList.cpp:40,432-457`; `write_quorum_list_id_zero_and_entries` | quorum stored, list ID 0 | verified |
| C42 | `src/xrpld/app/tx/detail/SetSignerList.cpp:437-457`; `write_tag_only_with_expanded_feature` | tag only with feature | verified |
| C43 | `src/xrpld/app/tx/detail/SetSignerList.cpp:384-394,422-458`; `write_owner_node_set_by_caller_after_dir` | sfOwnerNode after dir insert | verified |
| C44 | `src/xrpld/app/tx/detail/SetSignerList.cpp:402-419,203-243`; `destroy_master_enabled_removes_list` | tesSUCCESS, erase last | verified |
| C45 | `src/xrpld/app/tx/detail/SetSignerList.cpp:203-210`; `destroy_no_list_master_enabled_success` | tesSUCCESS, no effects | verified |
| C46 | `src/xrpld/app/tx/detail/SetSignerList.cpp:412-414`; `destroy_disable_master_no_regular_no_alternative` | tecNO_ALTERNATIVE_KEY | verified |
| C47 | `src/xrpld/app/tx/detail/SetSignerList.cpp:412-419`; `destroy_disable_master_with_regular_ok` | tesSUCCESS | verified |
| C48 | `src/xrpld/app/tx/detail/SetSignerList.cpp:412-419`; `destroy_gate_before_list_existence` | tecNO_ALTERNATIVE_KEY | verified |
| C49 | `src/xrpld/app/tx/detail/SetSignerList.cpp:212-222`; `destroy_legacy_list_owner_minus_2plusn` | owner count -10 | verified |
| C50 | `src/xrpld/app/tx/detail/SetSignerList.cpp:212-222`; `remove_uses_stored_count_not_transaction` | stored count/flag decide delta | verified |
| C51 | `src/xrpld/app/tx/detail/SetSignerList.cpp:224-232`; `remove_dir_failure_bad_ledger_no_erase` | tefBAD_LEDGER, no erase | verified |
| C52 | `src/xrpld/app/tx/detail/SetSignerList.cpp:406-414`; `destroy_account_missing_internal` | tefINTERNAL | verified |
| C53 | `src/xrpld/app/tx/detail/SetSignerList.cpp:122-141`; `apply_unknown_operation_unreachable_malformed` | temMALFORMED, unreachable | verified |
| C54 | `src/xrpld/app/tx/detail/Transactor.h:416-434; src/xrpld/app/tx/detail/applySteps.cpp:196-221`; `flow_precedence_chain` | earliest stage wins | verified |
| C55 | `src/xrpld/app/tx/detail/SetSignerList.cpp:80-399`; `flow_full_success_set` | tesSUCCESS, list stored | verified |
| C56 | `src/xrpld/app/tx/detail/SetSignerList.cpp:73-75,402-419`; `flow_full_success_destroy` | tesSUCCESS, erased | verified |
