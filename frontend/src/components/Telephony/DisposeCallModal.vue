<template>
  <Dialog v-model="showModal" :options="{ title: __('Dispose Call') }">
    <template #body-content>
      <div class="flex flex-col gap-4">
        <div
          v-if="errorMessage"
          class="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700 dark:border-red-800 dark:bg-red-950/50 dark:text-red-400"
        >
          {{ errorMessage }}
        </div>
        <Select
          v-model="disposition"
          :options="dispositionOptions"
          :label="__('Disposition')"
          :disabled="loading"
          :placeholder="loading ? __('Loading...') : __('Select disposition')"
        />
        <Select
          v-model="subDisposition"
          :options="subDispositionOptions"
          :label="__('Sub-disposition')"
          :disabled="loading"
          :placeholder="loading ? __('Loading...') : subDispositionOptions.length ? __('Select sub-disposition (optional)') : __('None available')"
        />
        <FormControl
          v-model="comments"
          type="textarea"
          :label="__('Comments')"
          :placeholder="__('Add comments (optional)')"
          :rows="3"
        />
      </div>
    </template>
    <template #actions>
      <Button
        variant="solid"
        :label="__('Dispose Call')"
        @click="disposeCall"
        :disabled="loading"
      />
    </template>
  </Dialog>
</template>

<script setup>
import { Dialog, Button, Select, FormControl, toast, call } from 'frappe-ui'
import { ref, computed, watch } from 'vue'

const CONFIG_API = 'crm.api.carrum-config.getCarrumConfigByKey'
const CONFIG_KEY = 'SMARTFLO_CAMPAIGN_LIST'
const GET_SESSION_API = 'crm.integrations.smartflo.session.getCallSession'
const DISPOSE_CALL_API = 'crm.integrations.smartflo.disposeCall.disposeCall'

const emit = defineEmits(['dispose'])
const showModal = defineModel({ default: false })
const props = defineProps({ callId: { type: String, default: '' } })
const disposition = ref('')
const subDisposition = ref('')
const comments = ref('')
const loading = ref(false)
const errorMessage = ref('')
const campaignList = ref([])
const currentCampaignId = ref(null)

function unwrapCampaigns(response) {
  if (!response || typeof response !== 'object') return []
  const data = response?.message?.data ?? response?.data
  const value = data?.value ?? response?.message?.value
  const campaigns = value?.campaigns ?? response?.campaigns
  if (campaigns && Array.isArray(campaigns)) return campaigns
  return []
}

function toSelectOptions(items, placeholder = false) {
  if (!items || !Array.isArray(items)) return []
  const opts = items.map((item) => ({
    label: item.name ?? item.label ?? String(item.id ?? item.value ?? ''),
    value: String(item.id ?? item.value ?? item.code ?? ''),
  })).filter((o) => o.value)
  if (placeholder && opts.length) {
    return [{ label: __('Select'), value: '', disabled: true }, ...opts]
  }
  return opts
}

const currentCampaign = computed(() => {
  if (!currentCampaignId.value || !campaignList.value.length) return null
  return campaignList.value.find((c) => String(c.id) === String(currentCampaignId.value))
})

const dispositionOptions = computed(() => {
  const campaign = currentCampaign.value
  const list = campaign?.dispositions ?? []
  return toSelectOptions(list, true)
})

const subDispositionOptions = computed(() => {
  const campaign = currentCampaign.value
  const list = campaign?.sub_dispositions ?? []
  return toSelectOptions(list)
})

async function loadConfigAndSession() {
  loading.value = true
  errorMessage.value = ''
  disposition.value = ''
  subDisposition.value = ''
  comments.value = ''
  campaignList.value = []
  currentCampaignId.value = null
  try {
    const [configRes, sessionRes] = await Promise.all([
      call(CONFIG_API, { key: CONFIG_KEY }),
      call(GET_SESSION_API),
    ])
    const campaigns = unwrapCampaigns(configRes)
    campaignList.value = campaigns
    const session = sessionRes?.message ?? sessionRes
    const campaignId = session?.campaignId ?? session?.campaign_id
    if (campaignId) currentCampaignId.value = String(campaignId)
  } catch (e) {
    console.error('DisposeCallModal: failed to load config/session', e)
    campaignList.value = []
  } finally {
    loading.value = false
  }
}

watch(showModal, (visible) => {
  if (visible) loadConfigAndSession()
})

async function disposeCall() {
  if (!disposition.value) {
    toast.error(__('Please select a disposition'))
    return
  }

  const payload = {
    callId: props.callId,
    disposition: disposition.value,
    sub_disposition: subDisposition.value || null,
    comments: comments.value?.trim() || null,
  }
  errorMessage.value = ''
  loading.value = true
  try {
    await call(DISPOSE_CALL_API, {
      call_id: props.callId,
      disposition: disposition.value,
      sub_disposition: subDisposition.value || null,
      comments: comments.value?.trim() || null,
    })
    emit('dispose', payload)
    resetForm()
    showModal.value = false
  } catch (e) {
    errorMessage.value = e?.messages?.[0] || e?.message || __('Failed to dispose call')
  } finally {
    loading.value = false
  }
}

function resetForm() {
  disposition.value = ''
  subDisposition.value = ''
  comments.value = ''
}
</script>

<style scoped>

</style>