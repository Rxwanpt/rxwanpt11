"use strict";

/* =====================================================================
   KHÓA MÃ PIN & HỢP NHẤT DỮ LIỆU THEO TỪNG BẢN GHI (TRÁNH GHI ĐÈ CHÉO)
   ===================================================================== */
const SyncPin = (() => {
    function hasWebCrypto() {
        return typeof window !== "undefined"
            && window.crypto
            && window.crypto.subtle
            && typeof TextEncoder !== "undefined";
    }

    async function hashPin(pin) {
        const input = String(pin || "");
        if (!hasWebCrypto()) {
            let h = 2166136261;
            for (let i = 0; i < input.length; i++) {
                h ^= input.charCodeAt(i);
                h = Math.imul(h, 16777619);
            }
            return "fb_" + (h >>> 0).toString(16);
        }
        const data = new TextEncoder().encode(input);
        const digest = await window.crypto.subtle.digest("SHA-256", data);
        return Array.from(new Uint8Array(digest))
            .map(b => b.toString(16).padStart(2, "0"))
            .join("");
    }

    function pruneDeletedMap(deletedMap, sevenDaysMs) {
        const cutoff = Date.now() - sevenDaysMs;
        const out = {};
        if (!deletedMap || typeof deletedMap !== "object") return out;
        for (const [id, ts] of Object.entries(deletedMap)) {
            const n = Number(ts || 0);
            if (n >= cutoff) out[id] = n;
        }
        return out;
    }

    function mergeEntityArrays(localArr, remoteArr, deletedMap, lastSyncTs) {
        const map = new Map();
        let conflicts = 0;

        const ingest = (item, isRemote) => {
            if (!item || !item.id) return;
            const id = String(item.id);
            const itemTs = Number(item.updatedAtTs || 0);
            const delTs = Number(deletedMap[id] || 0);
            if (delTs > itemTs) return;

            const existing = map.get(id);
            if (!existing) {
                map.set(id, { item, itemTs });
                return;
            }
            if (isRemote && existing.itemTs > lastSyncTs && itemTs > lastSyncTs && existing.itemTs !== itemTs) {
                conflicts++;
            }
            if (itemTs > existing.itemTs) {
                map.set(id, { item, itemTs });
            }
        };

        (Array.isArray(localArr) ? localArr : []).forEach(x => ingest(x, false));
        (Array.isArray(remoteArr) ? remoteArr : []).forEach(x => ingest(x, true));

        return {
            items: Array.from(map.values()).map(x => x.item),
            conflicts
        };
    }

    function mergeWorkspaces(localState, remoteState, lastSyncTs, sevenDaysMs) {
        const mergedDeleted = {};
        const addDel = src => {
            if (!src || typeof src !== "object") return;
            for (const [id, ts] of Object.entries(src)) {
                const n = Number(ts || 0);
                if (n > (mergedDeleted[id] || 0)) mergedDeleted[id] = n;
            }
        };
        addDel(localState.deletedIds);
        addDel(remoteState.deletedIds);
        const prunedDeleted = pruneDeletedMap(mergedDeleted, sevenDaysMs);

        const candMerge = mergeEntityArrays(localState.data, remoteState.data, prunedDeleted, lastSyncTs);
        const localBank = localState.customBank || {};
        const remoteBank = remoteState.customBank || {};

        const roleMerge = mergeEntityArrays(localBank.roles, remoteBank.roles, prunedDeleted, lastSyncTs);
        const qMerge = mergeEntityArrays(localBank.questions, remoteBank.questions, prunedDeleted, lastSyncTs);
        const tMerge = mergeEntityArrays(localBank.tests, remoteBank.tests, prunedDeleted, lastSyncTs);

        const localOv = localBank.overrides || {};
        const remoteOv = remoteBank.overrides || {};
        const ovRoleMerge = mergeEntityArrays(localOv.roles, remoteOv.roles, prunedDeleted, lastSyncTs);
        const ovQMerge = mergeEntityArrays(localOv.questions, remoteOv.questions, prunedDeleted, lastSyncTs);
        const ovTMerge = mergeEntityArrays(localOv.tests, remoteOv.tests, prunedDeleted, lastSyncTs);

        return {
            data: candMerge.items,
            customBank: {
                roles: roleMerge.items,
                questions: qMerge.items,
                tests: tMerge.items,
                overrides: {
                    roles: ovRoleMerge.items,
                    questions: ovQMerge.items,
                    tests: ovTMerge.items
                }
            },
            deletedIds: prunedDeleted,
            conflicts: candMerge.conflicts + roleMerge.conflicts + qMerge.conflicts + tMerge.conflicts
                + ovRoleMerge.conflicts + ovQMerge.conflicts + ovTMerge.conflicts
        };
    }

    return {
        hashPin,
        mergeWorkspaces,
        pruneDeletedMap
    };
})();
