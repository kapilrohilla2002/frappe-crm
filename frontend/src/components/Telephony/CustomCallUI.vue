<template>
  <div v-show="showCallPopup" v-bind="$attrs">
    <div
      ref="callPopup"
      class="fixed z-20 flex w-60 cursor-move select-none flex-col rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-4 shadow-xl transition-all duration-300 ease-in-out"
      :style="style"
    >
      <div class="flex flex-row-reverse items-center gap-1 -mt-0.5 -mr-0.5">
        <button
          type="button"
          class="flex items-center justify-center rounded p-1 text-ink-gray-5 transition-colors duration-200 hover:bg-surface-gray-3 hover:text-ink-gray-7"
          aria-label="Minimize"
          @click="toggleCallWindow"
        >
          <MinimizeIcon class="h-4 w-4" />
        </button>
      </div>
      <div class="flex flex-col items-center justify-center gap-3">
        <Avatar
          v-if="contact?.image"
          :image="contact.image"
          :label="contact.full_name"
          class="relative flex !h-24 !w-24 items-center justify-center [&>div]:text-[30px] text-ink-gray-8"
          :class="onCall || calling ? '' : 'pulse'"
        />
        <Avatar
          v-else
          :label="contact.full_name"
          class="relative flex !h-24 !w-24 items-center justify-center [&>div]:text-[30px] text-ink-gray-8"
          :class="onCall || calling ? '' : 'pulse'"
        />
        <div class="flex flex-col items-center justify-center gap-1">
          <div class="text-xl font-medium text-ink-gray-9">
            {{ contact?.full_name ?? __('Unknown') }}
          </div>
          <div class="text-sm text-ink-gray-5">{{ contact?.mobile_no }}</div>
        </div>
        <CountUpTimer ref="counterUp">
          <div v-if="onCall" class="my-1 text-base text-ink-gray-7">
            {{ counterUp?.updatedTime }}
          </div>
        </CountUpTimer>
        <div v-if="!onCall" class="my-1 text-base text-ink-gray-6">
          {{
            callStatus === 'initiating'
              ? __('Initiating call...')
              : callStatus === 'ringing'
                ? __('Ringing...')
                : calling
                  ? __('Calling...')
                  : __('Incoming call...')
          }}
        </div>
        <div v-if="onCall" class="flex gap-2">
          <Button
            :icon="muted ? 'mic-off' : 'mic'"
            theme="gray"
            class="rounded-full"
            @click="toggleMute"
          />
          <Button
            theme="gray"
            class="cursor-pointer rounded-full"
            :tooltip="__('Add a note')"
            :icon="NoteIcon"
            @click="showNoteModal = true"
          />
          <Button
            variant="solid"
            theme="red"
            class="rounded-full rotate-[135deg]"
            :tooltip="__('Hang up')"
            :icon="PhoneIcon"
            @click="hangUpCall"
          />
        </div>
        <div v-else-if="calling || callStatus === 'initiating'">
          <Button
            size="md"
            variant="solid"
            theme="red"
            :label="__('Cancel')"
            @click="cancelCall"
            class="rounded-lg"
            :disabled="callStatus === 'initiating'"
          >
            <template #prefix>
              <PhoneIcon class="rotate-[135deg]" />
            </template>
          </Button>
        </div>
        <div v-else class="flex gap-2">
          <Button
            size="md"
            variant="solid"
            theme="green"
            :label="__('Accept')"
            class="rounded-lg"
            :iconLeft="PhoneIcon"
            @click="acceptIncomingCall"
          />
          <Button
            size="md"
            variant="solid"
            theme="red"
            :label="__('Reject')"
            @click="rejectIncomingCall"
          >
            <template #prefix>
              <PhoneIcon class="rotate-[135deg]" />
            </template>
          </Button>
        </div>
      </div>
    </div>
  </div>
  <div
    v-show="showSmallCallWindow"
    class="ml-2 flex cursor-pointer select-none items-center justify-between gap-3 rounded-xl border border-outline-gray-2 bg-surface-gray-1 px-3 py-2 text-base shadow-md transition-all duration-300 ease-in-out hover:bg-surface-gray-2"
    @click="toggleCallWindow"
    v-bind="$attrs"
  >
    <div class="flex min-w-0 items-center gap-2">
      <Avatar
        v-if="contact?.image"
        :image="contact.image"
        :label="contact.full_name"
        class="relative flex shrink-0 !h-6 !w-6 items-center justify-center"
      />
      <Avatar
        v-else
        :label="contact.full_name"
        class="relative flex shrink-0 !h-6 !w-6 items-center justify-center"
      />
      <div class="min-w-0 max-w-[120px] truncate text-ink-gray-9">
        {{ contact?.full_name ?? __('Unknown') }}
      </div>
    </div>
    <div v-if="onCall" class="flex shrink-0 items-center gap-2">
      <div class="my-1 min-w-[40px] text-center text-sm text-ink-gray-6">
        {{ counterUp?.updatedTime }}
      </div>
      <Button
        variant="solid"
        theme="red"
        class="!h-7 !w-7 shrink-0 rounded-full rotate-[135deg]"
        :icon="PhoneIcon"
        @click.stop="hangUpCall"
      />
    </div>
    <div v-else-if="calling" class="flex shrink-0 items-center gap-3">
      <div class="my-1 text-sm text-ink-gray-6">
        {{ callStatus === 'ringing' ? __('Ringing...') : __('Calling...') }}
      </div>
      <Button
        variant="solid"
        theme="red"
        class="!h-7 !w-7 shrink-0 rounded-full rotate-[135deg]"
        :icon="PhoneIcon"
        @click.stop="cancelCall"
      />
    </div>
    <div v-else class="flex shrink-0 gap-2">
      <Button
        variant="solid"
        theme="green"
        class="call-accept-btn relative !h-7 !w-7 shrink-0 rounded-full"
        :tooltip="__('Accept call')"
        :icon="PhoneIcon"
        @click.stop="acceptIncomingCall"
      />
      <Button
        variant="solid"
        theme="red"
        class="!h-7 !w-7 shrink-0 rounded-full rotate-[135deg]"
        :tooltip="__('Reject call')"
        :icon="PhoneIcon"
        @click.stop="rejectIncomingCall"
      />
    </div>
  </div>
  <NoteModal
    v-model="showNoteModal"
    :note="note"
    doctype="CRM Call Log"
    @after="updateNote"
  />
  <DisposeCallModal
    v-model="showDisposeCallModal"
    :callId="callId"
    @dispose="onDisposeCall"
  />
</template>

<script setup>
import NoteIcon from '@/components/Icons/NoteIcon.vue'
import MinimizeIcon from '@/components/Icons/MinimizeIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import CountUpTimer from '@/components/CountUpTimer.vue'
import NoteModal from '@/components/Modals/NoteModal.vue'
import { useDraggable, useWindowSize } from '@vueuse/core'
import { Avatar, Button, call as frappeCall, toast } from 'frappe-ui'
import { ref } from 'vue'

const DISCONNECT_CALL_METHOD = 'crm.integrations.smartflo.disconnectCall.disconnectCall'
import DisposeCallModal from './DisposeCallModal.vue'

// Static data for demo
const contact = ref({
  full_name: 'John Doe',
  image: '',
  mobile_no: '+1 234 567 890',
})

const showCallPopup = ref(false)
const showSmallCallWindow = ref(false)
const onCall = ref(false)
const calling = ref(false)
const muted = ref(false)
const callPopup = ref(null)
const counterUp = ref(null)
const callStatus = ref('')
const showDisposeCallModal = ref(false)
const showNoteModal = ref(false)
const note = ref({
  name: '',
  title: '',
  content: '',
})

const callId = ref('')

function openDisposeCallModal(id) {
  callId.value = id
  showDisposeCallModal.value = true
}

function onDisposeCall(payload) {
  const { callId: id } = payload
  toast.success(__('Call disposed'))
  showDisposeCallModal.value = false
  handleCallDisposed({ call_id: id })
}

function updateNote(_note) {
  note.value = _note
  // Static: no backend call. Wire to your API when ready.
}

const { width, height } = useWindowSize()

const { style } = useDraggable(callPopup, {
  initialValue: { x: width.value - 280, y: height.value - 310 },
  preventDefault: true,
})

function setup() {
  // No-op: add your init logic (e.g. WebRTC, SIP) when ready.
}

function makeOutgoingCall(number) {
  contact.value = {
    ...contact.value,
    mobile_no: number || contact.value.mobile_no,
  }
  showCallPopup.value = true
  showSmallCallWindow.value = false
  calling.value = true
  onCall.value = false
  callStatus.value = 'ringing'
  // Simulate call connected after a short delay (static demo)
  setTimeout(() => {
    calling.value = false
    onCall.value = true
    callStatus.value = ''
    if (counterUp.value) counterUp.value.start()
  }, 1500)
}

function showConnectedCall(data) {
  if (!data) return
  callId.value = data.call_log_name || ''
  contact.value = {
    full_name: data.lead_name || __('Unknown'),
    mobile_no: data.to_number || "",
    image: '',
  }
  showCallPopup.value = true
  showSmallCallWindow.value = false
  calling.value = false
  onCall.value = true
  callStatus.value = ''
  if (counterUp.value) counterUp.value.start()
}

function toggleMute() {
  muted.value = !muted.value
}

function acceptIncomingCall() {
  onCall.value = true
  if (counterUp.value) counterUp.value.start()
}

function rejectIncomingCall() {
  showCallPopup.value = false
  showSmallCallWindow.value = false
  callStatus.value = ''
}

async function hangUpCall() {
  const id = callId.value
  console.log('hanging up call', id)
  if (id) {
    try {
      await frappeCall(DISCONNECT_CALL_METHOD, { call_id: id })
    } catch (e) {
      console.error('Failed to disconnect call', e)
      toast.error(e?.messages?.[0] || __('Failed to disconnect call'))
    }
  }
  showCallPopup.value = false
  showSmallCallWindow.value = false
  onCall.value = false
  callStatus.value = ''
  muted.value = false
  note.value = { name: '', title: '', content: '' }
  if (id) openDisposeCallModal(id)
  if (counterUp.value) counterUp.value.stop()
}

function cancelCall() {
  showCallPopup.value = false
  showSmallCallWindow.value = false
  calling.value = false
  onCall.value = false
  callStatus.value = ''
  note.value = { name: '', title: '', content: '' }
}

function handleCallDisconnected(data) {
  if (!data?.call_id) return
  if (callId.value && data.call_id !== callId.value) return
  callId.value = data.call_id
  showCallPopup.value = false
  showSmallCallWindow.value = false
  onCall.value = false
  calling.value = false
  callStatus.value = ''
  muted.value = false
  note.value = { name: '', title: '', content: '' }
  openDisposeCallModal(callId.value)
  if (counterUp.value) counterUp.value.stop()
}

function handleCallDisposed(data) {
  if (!data || data.call_id !== callId.value) return
  showCallPopup.value = false
  showSmallCallWindow.value = false
  showDisposeCallModal.value = false
  onCall.value = false
  calling.value = false
  callStatus.value = ''
  muted.value = false
  note.value = { name: '', title: '', content: '' }
  callId.value = ''
  if (counterUp.value) counterUp.value.stop()
}

function toggleCallWindow() {
  showCallPopup.value = !showCallPopup.value
  showSmallCallWindow.value = !showSmallCallWindow.value
}

defineExpose({ makeOutgoingCall, setup, showConnectedCall, handleCallDisconnected, handleCallDisposed })
</script>

<style scoped>
/* Theme-aware pulse ring: visible in both light and dark mode */
.pulse::before,
.pulse::after {
  content: '';
  position: absolute;
  inset: -10px;
  border-radius: 50%;
  animation: call-pulse 1.2s ease-out infinite;
  border: 2px solid var(--green-500, rgb(34 197 94));
  opacity: 0.7;
}

.pulse::after {
  animation-delay: 0.4s;
}

@keyframes call-pulse {
  0% {
    transform: scale(0.6);
    opacity: 0.5;
  }
  50% {
    transform: scale(1);
    opacity: 0.3;
  }
  100% {
    transform: scale(1.2);
    opacity: 0;
  }
}

/* Incoming call accept button subtle pulse in minimized bar */
.call-accept-btn:not(:hover) {
  animation: call-accept-glow 1.5s ease-in-out infinite;
}

@keyframes call-accept-glow {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.85;
  }
}
</style>
