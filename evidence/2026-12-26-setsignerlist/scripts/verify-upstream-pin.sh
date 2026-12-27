#!/usr/bin/env bash
# Anchors-only check: this script verifies that the pinned upstream commit
# exists and that the source anchors cited in REPORT.md are present at that
# commit. It does not build or execute upstream code and does not verify
# behaviour beyond the presence of those anchors.
set -euo pipefail

PIN="0085a1ff885d6a446369cf73a4430f75af22be55"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

git init -q "$WORK/repo"
git -C "$WORK/repo" remote add origin https://github.com/postfiatorg/postfiatd.git
git -C "$WORK/repo" fetch -q --depth 1 origin "$PIN"
git -C "$WORK/repo" checkout -q FETCH_HEAD

HEAD="$(git -C "$WORK/repo" rev-parse HEAD)"
if [ "$HEAD" != "$PIN" ]; then
  echo "PIN MISMATCH: HEAD=$HEAD expected=$PIN" >&2
  exit 1
fi
echo "PIN VERIFIED: $PIN"

cd "$WORK/repo"
grep -n "SetSignerList::determineOperation" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::getFlagsMask" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::preflight" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::doApply" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::preCompute" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::validateQuorumAndSignerEntries" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::replaceSignerList" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::destroySignerList" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "SetSignerList::writeSignersToSLE" src/xrpld/app/tx/detail/SetSignerList.cpp
grep -n "using SignerListSet = SetSignerList" src/xrpld/app/tx/detail/SetSignerList.h
grep -n "ttSIGNER_LIST_SET, 12" include/xrpl/protocol/detail/transactions.macro
grep -n "sfSignerQuorum, soeREQUIRED" include/xrpl/protocol/detail/transactions.macro
grep -n "ltSIGNER_LIST, 0x0053" include/xrpl/protocol/detail/ledger_entries.macro

echo "UPSTREAM PIN CHECK PASS"
