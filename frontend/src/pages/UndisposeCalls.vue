<template>
  <LayoutHeader>
    <template #left-header>
      <ViewBreadcrumbs v-model="viewControls" routeName="Undispose Calls" />
    </template>
  </LayoutHeader>
  <ViewControls
    ref="viewControls"
    v-model="undisposeCalls"
    v-model:loadMore="loadMore"
    v-model:resizeColumn="triggerResize"
    v-model:updatedPageCount="updatedPageCount"
    doctype="CRM Call Log"
    :filters="{
      status: ['=', 'Disconnected'],
      telephony_medium: null,
    }"
    :options="{
      allowedViews: ['list'],
    }"
  />
  <UndisposeCallsListView
    ref="undisposeCallsListView"
    v-if="undisposeCalls.data && rows.length"
    v-model="undisposeCalls.data.page_length_count"
    v-model:list="undisposeCalls"
    :rows="rows"
    :columns="columns"
    :options="{
      showTooltip: false,
      resizeColumn: true,
      rowCount: undisposeCalls.data.row_count,
      totalCount: undisposeCalls.data.total_count,
    }"
    @dispose="openDisposeModal"
    @loadMore="() => loadMore++"
    @columnWidthUpdated="() => triggerResize++"
    @updatePageCount="(count) => (updatedPageCount = count)"
    @applyFilter="(data) => viewControls.applyFilter(data)"
    @applyLikeFilter="(data) => viewControls.applyLikeFilter(data)"
    @likeDoc="(data) => viewControls.likeDoc(data)"
    @selectionsChanged="
      (selections) => viewControls.updateSelections(selections)
    "
  />
  <EmptyState
    v-else-if="undisposeCalls.data && !rows.length"
    name="undisposed calls"
    :icon="PhoneIcon"
  />
  <DisposeCallModal
    v-model="showDisposeModal"
    :callId="selectedCallId"
    @dispose="onDispose"
  />
</template>

<script setup>
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewControls from '@/components/ViewControls.vue'
import UndisposeCallsListView from '@/components/ListViews/UndisposeCallsListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import DisposeCallModal from '@/components/Telephony/DisposeCallModal.vue'
import { getCallLogDetail } from '@/utils/callLog'
import { call as frappeCall, toast } from 'frappe-ui'
import { computed, ref } from 'vue'

const undisposeCallsListView = ref(null)
const showDisposeModal = ref(false)
const selectedCallId = ref('')

const undisposeCalls = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)
const viewControls = ref(null)

const rows = computed(() => {
  if (
    !undisposeCalls.value?.data?.data ||
    !['list', 'group_by'].includes(undisposeCalls.value.data.view_type)
  )
    return []
  const dataRows = undisposeCalls.value?.data.rows || []
  const dataColumns = undisposeCalls.value?.data.columns || []
  const rowKeys = new Set(dataRows)
  if (!rowKeys.has('reference_docname')) rowKeys.add('reference_docname')
  return undisposeCalls.value?.data.data.map((callLog) => {
    const _rows = { name: callLog.name }
    rowKeys.forEach((rowKey) => {
      _rows[rowKey] = getCallLogDetail(rowKey, callLog, dataColumns)
    })
    return _rows
  })
})

const columns = computed(() => {
  let _columns = [...(undisposeCalls.value?.data?.columns || [])]
  const hasLeadId = _columns.some((c) => (c.key || c.fieldname) === 'reference_docname')
  if (!hasLeadId) {
    _columns.push({
      key: 'reference_docname',
      label: __('Lead ID'),
      type: 'Data',
      width: '10rem',
    })
  }
  _columns = _columns.map((col, index) => {
    if (index === _columns.length - 1) return { ...col, align: col.align || 'right' }
    return col
  })
  _columns.push({
    key: 'action',
    label: __('Action'),
    align: 'right',
    type: 'Data',
  })
  return _columns
})

function openDisposeModal(row) {
  selectedCallId.value = row?.name ?? row?.call_id ?? ''
  showDisposeModal.value = true
}

async function onDispose(payload) {
  const { callId, disposition, sub_disposition, comments } = payload
  try {
    await frappeCall('crm.integrations.smartflo.disposeCall.disposeCall', {
      call_id: callId,
      disposition,
      sub_disposition,
      comments,
    })
    toast.success(__('Call disposed'))
    showDisposeModal.value = false
    undisposeCalls.value?.reload?.()
  } catch (e) {
    toast.error(e?.messages?.[0] || __('Failed to dispose call'))
  }
}
</script>

<style scoped>
</style>
