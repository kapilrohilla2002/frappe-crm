<template>
  <Dialog
    v-model="show"
    :options="{ title: __('Select a campaign') }"
    @close="cancel"
  >
    <template #body-content>
      <div class="-mt-3 mb-4 text-p-base text-ink-gray-7">
        {{ __('Select a campaign for your session') }}
      </div>
      <FormControl
        type="select"
        v-model="selectedCampaign"
        :label="__('Campaign')"
        :options="campaignOptions"
        :disabled="loading"
        :placeholder="loading ? __('Loading...') : __('Select campaign')"
        class="form-control"
      />
    </template>
    <template #actions>
      <div class="flex justify-end gap-2">
        <Button :label="__('Cancel')" @click="cancel" :disabled="submitting" />
        <Button
          variant="solid"
          :label="__('Start Session')"
          :disabled="!selectedCampaign || submitting"
          :loading="submitting"
          @click="confirm"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { Dialog, Button, FormControl, call } from 'frappe-ui'
import { ref, watch, computed } from 'vue'

const show = defineModel()

const emit = defineEmits(['confirm'])

const selectedCampaign = ref('')
const loading = ref(false)
const submitting = ref(false)
const campaignList = ref([])

const API_METHOD = 'crm.api.carrum-config.getCarrumConfigByKey'
const CAMPAIGN_LIST_KEY = 'SMARTFLO_CAMPAIGN_LIST'
const CREATE_SESSION_METHOD = 'crm.integrations.smartflo.session.createCallSession'

function unwrapCampaigns(response) {
  if (!response || typeof response !== 'object') return []
  // getCarrumConfigByKey returns { message: { success, data: { value: { campaigns: [...] } } } }
  const data = response?.message?.data ?? response?.data
  const value = data?.value ?? response?.message?.value
  const campaigns = value?.campaigns ?? response?.campaigns
  if (campaigns && Array.isArray(campaigns)) return campaigns
  return []
}

async function getCampaignByDB() {
  loading.value = true
  try {
    const response = await call(API_METHOD, { key: CAMPAIGN_LIST_KEY })
    const campaigns = unwrapCampaigns(response)
    campaignList.value = normalizeOptions(campaigns)
  } catch (e) {
    console.error('Failed to load campaigns', e)
    campaignList.value = []
  } finally {
    loading.value = false
  }
}

function normalizeOptions(campaigns) {
  if (!campaigns || !Array.isArray(campaigns)) return []
  // API returns [{ id, name }]; Select expects { label, value } with string value
  return campaigns.map((item) => {
    if (typeof item === 'string') return { label: item, value: item }
    const label = String(item.name ?? item.label ?? '')
    const value = String(item.id ?? item.value ?? item.name ?? '')
    return { label, value }
  }).filter((opt) => opt.value)
}

const campaignOptions = computed(() => campaignList.value)

watch(show, (visible) => {
  if (visible) getCampaignByDB()
}, { immediate: true })

function cancel() {
  show.value = false
  selectedCampaign.value = ''
}

async function confirm() {
  if (!selectedCampaign.value) return
  const campaign_id = selectedCampaign.value
  submitting.value = true
  try {
    await call(CREATE_SESSION_METHOD, { campaign_id })
    emit('confirm', campaign_id)
    cancel()
  } catch (e) {
    console.error('Failed to start session', e)
    throw e
  } finally {
    submitting.value = false
  }
}
</script>
