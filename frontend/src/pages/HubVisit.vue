<template>
    <LayoutHeader>
        <template #left-header>
            <ViewBreadcrumbs v-model="viewControls" routeName="Hub Visit" />
        </template>
    </LayoutHeader>
    <ViewControls ref="viewControls" v-model="hubVisit" v-model:loadMore="loadMore" v-model:resizeColumn="triggerResize"
        v-model:updatedPageCount="updatedPageCount" doctype="CRM Lead" :filters="hubVisitFilters" :options="{
            allowedViews: ['list'],
            forceDefaultColumns: true,
            defaultColumns: HUB_VISIT_COLUMNS,
            defaultRows: HUB_VISIT_DEFAULT_ROWS,
        }" />
    <HubVisitListView v-if="hubVisit.data && rows.length" ref="hubVisitListView" v-model="hubVisit.data.page_length_count"
        v-model:list="hubVisit" :rows="rows" :columns="columns" :options="{
            showTooltip: true,
            resizeColumn: true,
            rowCount: hubVisit.data.row_count,
            totalCount: hubVisit.data.total_count,
        }" @loadMore="() => loadMore++" @columnWidthUpdated="() => triggerResize++"
        @updatePageCount="(count) => (updatedPageCount = count)" @applyFilter="(data) => viewControls.applyFilter(data)"
        @selectionsChanged="
            (selections) => viewControls.updateSelections(selections)
        " />
    <EmptyState v-else-if="hubVisit.data && !rows.length" name="hub visit" :icon="LeadsIcon" />
</template>

<script setup>
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import LeadsIcon from '@/components/Icons/LeadsIcon.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewControls from '@/components/ViewControls.vue'
import HubVisitListView from '@/components/ListViews/HubVisitListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import { formatDate } from '@/utils'
import { computed, ref } from 'vue'

function isValidDateValue(val) {
    if (val == null || typeof val === 'object') return false
    const s = String(val).trim()
    return s.length > 0
}

function safeFormatDate(val) {
    if (!isValidDateValue(val)) return ''
    try {
        return formatDate(val)
    } catch {
        return ''
    }
}

const viewControls = ref(null)
const hubVisit = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)

// Show only leads that have a Gate Ticket No
const hubVisitFilters = ref({
    gate_ticket_no: ['!=', ''],
})

const HUB_VISIT_COLUMNS = [
    { key: 'creation', label: __('Date/Time created'), type: 'Datetime', width: '10rem' },
    { key: 'gate_ticket_no', label: __('Gate Ticket No'), type: 'Data', width: '10rem' },
    { key: 'name', label: __('Lead ID'), type: 'Data', width: '8rem' },
    { key: 'lead_name', label: __('Name'), type: 'Data', width: '12rem' },
    { key: 'gate_ticket_status', label: __('Gate Ticket Status'), type: 'Data', width: '12rem' },
    { key: 'hub', label: __('Hub'), type: 'Data', width: '8rem', align: 'right' },
]

const HUB_VISIT_DEFAULT_ROWS = [
    'name',
    'creation',
    'gate_ticket_no',
    'lead_name',
    'first_name',
    'image',
    'gate_ticket_status',
    'hub',
]

const columns = computed(() => HUB_VISIT_COLUMNS)

const rows = computed(() => {
    if (
        !hubVisit.value?.data?.data ||
        !['list', 'group_by'].includes(hubVisit.value?.data?.view_type)
    )
        return []

    const dataRows = hubVisit.value?.data?.rows || HUB_VISIT_COLUMNS.map((c) => c.key)
    const rowKeys = new Set(dataRows)
    HUB_VISIT_COLUMNS.forEach((c) => rowKeys.add(c.key))
    return hubVisit.value.data.data.map((doc) => {
        const _rows = { name: doc.name }
        rowKeys.forEach((rowKey) => {
            const val = doc[rowKey]
            if (rowKey === 'creation') {
                _rows[rowKey] = { label: safeFormatDate(val) }
            } else if (rowKey === 'lead_name') {
                _rows[rowKey] =
                    doc.lead_name != null
                        ? {
                            label: doc.lead_name,
                            image: doc.image,
                            image_label: doc.first_name || doc.lead_name,
                        }
                        : null
            } else if (rowKey === 'gate_ticket_status') {
                _rows[rowKey] =
                    val != null && val !== ''
                        ? { label: val, color: 'gray' }
                        : { label: '—', color: 'gray' }
            } else {
                _rows[rowKey] = val != null && val !== '' ? val : null
            }
        })
        return _rows
    })
})
</script>
