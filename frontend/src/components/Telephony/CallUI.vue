<template>
  <TwilioCallUI ref="twilio" />
  <ExotelCallUI ref="exotel" />
  <CustomCallUI ref="customCall" />
  <Dialog
    v-model="show"
    :options="{
      title: __('Make call'),
      actions: [
        {
          label: __('Call using {0}', [callMedium]),
          variant: 'solid',
          onClick: makeCallUsing,
        },
      ],
    }"
  >
    <template #body-content>
      <div class="flex flex-col gap-4">
        <FormControl
          type="text"
          v-model="mobileNumber"
          :label="__('Mobile number')"
        />
        <FormControl
          type="select"
          v-model="callMedium"
          :label="__('Calling medium')"
          :options="['Twilio', 'Exotel', 'Custom']"
        />
        <div class="flex flex-col gap-1">
          <FormControl
            type="checkbox"
            v-model="isDefaultMedium"
            :label="__('Make {0} as default calling medium', [callMedium])"
          />

          <div v-if="isDefaultMedium" class="text-sm text-ink-gray-4">
            {{
              __('You can change the default calling medium from the settings')
            }}
          </div>
        </div>
      </div>
    </template>
  </Dialog>
</template>
<script setup>
import TwilioCallUI from '@/components/Telephony/TwilioCallUI.vue'
import ExotelCallUI from '@/components/Telephony/ExotelCallUI.vue'
import CustomCallUI from '@/components/Telephony/CustomCallUI.vue'
import {
  twilioEnabled,
  exotelEnabled,
  defaultCallingMedium,
} from '@/composables/settings'
import { globalStore } from '@/stores/global'
import { smartfloSessionStore } from '@/stores/smartflo-session'
import { FormControl, call, toast } from 'frappe-ui'
import { nextTick, ref, watch, onMounted } from 'vue'
import { storeToRefs } from 'pinia'

const DEFAULT_PHONE_NUMBER = '8287842425'

const { setMakeCall, setShowSmartfloCallPopup, setShowSmartfloCallDisconnected, setShowSmartfloCallDisposed, showSmartfloCallPopup, showSmartfloCallDisconnected } = globalStore()
const { lastCallDetail, isActiveSession } = storeToRefs(smartfloSessionStore())

const twilio = ref(null)
const exotel = ref(null)
const customCall = ref(null)

const callMedium = ref('Custom')
const isDefaultMedium = ref(false)

const show = ref(false)
const mobileNumber = ref('')
const sessionWasActive = ref(false)

onMounted(() => {
  nextTick(() => {
    setShowSmartfloCallPopup((data) => customCall.value?.showConnectedCall(data))
    setShowSmartfloCallDisconnected((data) => customCall.value?.handleCallDisconnected(data))
    setShowSmartfloCallDisposed((data) => customCall.value?.handleCallDisposed(data))
  })
})

// Apply lastCallDetail from API only when session is started; don't show old call when session just started
function applyLastCallDetail() {
  const active = isActiveSession.value
  if (!active) {
    sessionWasActive.value = false
    return
  }
  const justStarted = !sessionWasActive.value
  sessionWasActive.value = true
  if (justStarted) return

  const detail = lastCallDetail.value
  if (!detail || !detail.status) return
  const status = detail.status
  if (status === 'Disposed') return
  if (status === 'In Progress') {
    const output = {
      call_log_name: detail.name,
      lead_name: detail.reference_docname ?? '',
      from_number: detail.from_number ?? '',
      to_number: detail.to_number ?? '',
    }
    console.log(output)
    showSmartfloCallPopup(output)
    return
  }
  if (status === 'Disconnected') {
    showSmartfloCallDisconnected({ call_id: detail.name })
  }
}
watch([lastCallDetail, isActiveSession], applyLastCallDetail, { immediate: true })

function makeCall(number) {
  const numberToCall = number || DEFAULT_PHONE_NUMBER
  mobileNumber.value = numberToCall
  customCall.value?.makeOutgoingCall(numberToCall)
}

function makeCallUsing() {
  if (isDefaultMedium.value && callMedium.value) {
    setDefaultCallingMedium()
  }

  if (callMedium.value === 'Twilio') {
    twilio.value?.makeOutgoingCall(mobileNumber.value || DEFAULT_PHONE_NUMBER)
  }

  if (callMedium.value === 'Exotel') {
    exotel.value?.makeOutgoingCall(mobileNumber.value || DEFAULT_PHONE_NUMBER)
  }

  if (callMedium.value === 'Custom') {
    customCall.value?.makeOutgoingCall(mobileNumber.value || DEFAULT_PHONE_NUMBER)
  }
  show.value = false
}

async function setDefaultCallingMedium() {
  await call('crm.integrations.api.set_default_calling_medium', {
    medium: callMedium.value,
  })

  defaultCallingMedium.value = callMedium.value
  toast.success(
    __('Default calling medium set successfully to {0}', [callMedium.value]),
  )
}

watch(
  [twilioEnabled, exotelEnabled],
  ([twilioValue, exotelValue]) =>
    nextTick(() => {
      if (twilioValue) {
        twilio.value.setup()
        callMedium.value = 'Twilio'
      }

      if (exotelValue) {
        exotel.value.setup()
        callMedium.value = 'Exotel'
      }

      setMakeCall(makeCall)

      if (twilioValue || exotelValue) {
        callMedium.value = twilioValue ? 'Twilio' : 'Exotel'
      } else {
        callMedium.value = 'Custom'
      }
    }),
  { immediate: true },
)
</script>
