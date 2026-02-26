<template>
  <Dialog
    v-model="show"
    :options="{ title: __('Start Break') }"
    @close="cancel"
  >
    <template #body-content>
      <div class="-mt-3 mb-4 text-p-base text-ink-gray-7">
        {{ __('Select a break type to start your break') }}
      </div>
      <FormControl
        type="select"
        v-model="selectedBreak"
        :label="__('Break type')"
        :options="breakListOptions"
        :disabled="loading"
        :placeholder="loading ? __('Loading...') : __('Select break type')"
        class="form-control"
      />
    </template>
    <template #actions>
      <div class="flex justify-end gap-2">
        <Button :label="__('Cancel')" @click="cancel" />
        <Button
          variant="solid"
          :label="__('Start Break')"
          :disabled="!selectedBreak || loading"
          @click="confirm"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { Dialog, Button, FormControl, call } from 'frappe-ui'
import { ref, computed, watch } from 'vue'

const CONFIG_API = 'crm.api.carrum-config.getCarrumConfigByKey'
const CONFIG_KEY = 'SMARTFLO_CAMPAIGN_LIST'
const GET_SESSION_API = 'crm.integrations.smartflo.session.getCallSession'

const show = defineModel()
const emit = defineEmits(['confirm'])

const selectedBreak = ref('')
const loading = ref(false)
const campaignList = ref([])
const currentCampaignId = ref(null)

function unwrapCampaigns(response) {
  if (!response || typeof response !== 'object') return []
  // Support both Frappe-wrapped (message.data) and direct (data) response
  const data = response?.message?.data ?? response?.data
  const value = data?.value ?? response?.message?.value ?? response?.value
  const campaigns = value?.campaigns ?? response?.campaigns
  if (campaigns && Array.isArray(campaigns)) return campaigns
  return []
}

const currentCampaign = computed(() => {
  if (!currentCampaignId.value || !campaignList.value.length) return null
  return campaignList.value.find((c) => String(c.id) === String(currentCampaignId.value))
})

const breakListOptions = computed(() => {
  const campaign = currentCampaign.value
  const pauseCodes = campaign?.pause_code ?? []
  if (!pauseCodes.length) {
    return loading.value ? [] : [{ label: __('No break types available'), value: '', disabled: true }]
  }
  const opts = pauseCodes.map((item) => ({
    label: item.name ?? item.description ?? String(item.id),
    value: String(item.id),
  }))
  return [{ label: __('Select break type'), value: '', disabled: true }, ...opts]
})

async function loadConfigAndSession() {
  loading.value = true
  selectedBreak.value = ''
  campaignList.value = []
  currentCampaignId.value = null
  try {
    const [configRes, sessionRes] = await Promise.all([
      call(CONFIG_API, { key: CONFIG_KEY }),
      call(GET_SESSION_API),
    ])
    const campaigns = unwrapCampaigns(configRes)
    campaignList.value = campaigns
    const session = sessionRes?.message ?? sessionRes ?? sessionRes?.data
    const campaignId = session?.campaignId ?? session?.campaign_id
    if (campaignId != null && campaignId !== '') currentCampaignId.value = String(campaignId)
  } catch (e) {
    console.error('BreakSelectionModal: failed to load config/session', e)
    campaignList.value = []
  } finally {
    loading.value = false
  }
}

watch(show, (visible) => {
  if (visible) loadConfigAndSession()
}, { immediate: true })

function cancel() {
  show.value = false
  selectedBreak.value = ''
}

function confirm() {
  if (!selectedBreak.value) return
  emit('confirm', selectedBreak.value)
  cancel()
}
</script>
