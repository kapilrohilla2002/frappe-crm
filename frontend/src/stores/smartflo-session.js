import { defineStore } from "pinia";
import { ref } from 'vue';
import { call } from 'frappe-ui';

const GET_CALL_SESSION_METHOD = 'crm.integrations.smartflo.session.getCallSession';
const GET_BREAK_STATUS_METHOD = 'crm.integrations.smartflo.breakSession.getBreakStatus';
const GET_LAST_CALL_DETAIL_METHOD = 'crm.integrations.smartflo.currentCallStatus.getCurrentCallStatus';
export const smartfloSessionStore = defineStore('smartflo-session', () => {

    const isActiveSession = ref(false);
    const isOnBreak = ref(false);
    const lastCallDetail = ref(null);

    async function fetchSessionStatus() {
        try {
            const [sessionData, breakData, lastCall] = await Promise.all([
                call(GET_CALL_SESSION_METHOD),
                call(GET_BREAK_STATUS_METHOD),
                call(GET_LAST_CALL_DETAIL_METHOD),
            ]);
            const status = sessionData?.status ?? sessionData?.message?.status;
            isActiveSession.value = status === 'ACTIVE';
            const onBreak = breakData?.on_break ?? breakData?.message?.on_break ?? false;
            isOnBreak.value = Boolean(onBreak);
            lastCallDetail.value = lastCall ?? lastCall?.message ?? null;
        } catch (e) {
            console.error('Failed to fetch session status', e);
            isActiveSession.value = false;
            isOnBreak.value = false;
            lastCallDetail.value = null;
        }
    }

    async function startSession() {
        try {
            // await call('smartflo_integration.api.callSession.createCallSession');
            isActiveSession.value = true;
        } catch (e) {
            console.error('Failed to start session', e);
        }
    }

    async function closeSession(breakReason) {
        try {
            await call('crm.integrations.smartflo.session.endCallSession');
            isActiveSession.value = false;
            isOnBreak.value = false;
        } catch (e) {
            console.error('Failed to end session', e);
            throw e;
        }
        // breakReason can be used for API / DB when ending session (e.g. analytics)
    }

    async function startBreak(breakCode) {
        try {
            await call('crm.integrations.smartflo.breakSession.changeBreakStatus', {
                break_code: breakCode,
                break_type: 'start',
            });
            isOnBreak.value = true;
        } catch (e) {
            console.error('Failed to start break', e);
            throw e;
        }
    }

    async function endBreak() {
        try {
            await call('crm.integrations.smartflo.breakSession.changeBreakStatus', {
                break_type: 'end',
            });
            isOnBreak.value = false;
        } catch (e) {
            console.error('Failed to end break', e);
            throw e;
        }
    }

    return {
        isActiveSession,
        isOnBreak,
        lastCallDetail,
        fetchSessionStatus,
        startSession,
        closeSession,
        startBreak,
        endBreak
    };
});