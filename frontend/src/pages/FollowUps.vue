<template>
    <LayoutHeader>
        <template #left-header>
            <ViewBreadcrumbs v-model="viewControls" routeName="Follow Ups" />
        </template>
    </LayoutHeader>
    <ViewControls ref="viewControls" v-model="followup" v-model:loadMore="loadMore" v-model:resizeColumn="triggerResize"
        v-model:updatedPageCount="updatedPageCount" doctype="CRM Lead" :filters="followupFilters" :options="{
            allowedViews: ['list'],
            forceDefaultColumns: true,
            defaultColumns: followupColumns,
            defaultRows: followupDefaultRows,
        }" />
    <FollowupList v-if="followup.data && rows.length" ref="followupList" v-model="followup.data.page_length_count"
        v-model:list="followup" :rows="rows" :columns="columns" :options="{
            showTooltip: true,
            resizeColumn: true,
            rowCount: followup.data.row_count,
            totalCount: followup.data.total_count,
        }" @loadMore="() => loadMore++" @columnWidthUpdated="() => triggerResize++"
        @updatePageCount="(count) => (updatedPageCount = count)" @applyFilter="(data) => viewControls.applyFilter(data)"
        @selectionsChanged="
            (selections) => viewControls.updateSelections(selections)
        " />
    <EmptyState v-else-if="followup.data && !rows.length" name="follow up" :icon="LeadsIcon" />
</template>

<script setup>
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import LeadsIcon from '@/components/Icons/LeadsIcon.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewControls from '@/components/ViewControls.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import { formatDate, timeAgo } from '@/utils'
import { computed, ref } from 'vue'
import FollowupList from '../components/ListViews/FollowupList.vue'
import { usersStore } from '@/stores/users'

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

function safeTimeAgo(val) {
    if (!isValidDateValue(val)) return ''
    try {
        return timeAgo(val)
    } catch {
        return ''
    }
}

function safeFormatDateOnly(val) {
    if (!isValidDateValue(val)) return ''
    try {
        return formatDate(val, null, true, false)
    } catch {
        return ''
    }
}

function safeFormatTime(val) {
    if (val == null || String(val).trim() === '') return null
    try {
        return formatDate(val, null, false, true)
    } catch {
        return null
    }
}

const viewControls = ref(null)
const followup = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)

// Show only leads where follow_up_status is PENDING or DONE
const followupFilters = ref({
    follow_up_status: ['in', ['PENDING', 'DONE']],
})

// Base columns for TC: Date/Time created, Followup Date, Followup Time, Lead ID, Name, Status (Done/Pending)
const FOLLOWUP_BASE_COLUMNS = [
    { key: 'creation', label: __('Date/Time created'), type: 'Datetime', width: '10rem' },
    { key: 'follow_up_date', label: __('Followup Date'), type: 'Date', width: '10rem' },
    { key: 'follow_up_time', label: __('Followup Time'), type: 'Time', width: '8rem' },
    { key: 'name', label: __('Lead ID'), type: 'Data', width: '8rem' },
    { key: 'lead_name', label: __('Name'), type: 'Data', width: '12rem' },
    { key: 'follow_up_status', label: __('Status'), type: 'Data', width: '10rem' },
]
// Extra for TL: TC name (lead_owner)
const FOLLOWUP_TL_COLUMN = { key: 'followup_scheduled_by', label: __('Scheduled By'), type: 'Link', width: '10rem' }
// Extra for Admin: hub
const FOLLOWUP_ADMIN_COLUMN = { key: 'hub', label: __('Hub'), type: 'Data', width: '8rem', align: 'right' }

// For testing purposes only

const users = usersStore()
const followupColumns = computed(() => {
    const cols = [...FOLLOWUP_BASE_COLUMNS]
    if (users.isManager()) cols.push(FOLLOWUP_TL_COLUMN)
    if (users.isAdmin()) cols.push(FOLLOWUP_ADMIN_COLUMN)
    return cols
})

const followupDefaultRows = computed(() => {
    const rowKeys = [
        'name',
        'creation',
        'follow_up_date',
        'follow_up_time',
        'lead_name',
        'first_name',
        'image',
        'follow_up_status',
    ]
    if (users.isManager()) rowKeys.push('lead_owner')
    if (users.isAdmin()) rowKeys.push('hub')
    return rowKeys
})

const columns = computed(() => followupColumns.value)

const rows = computed(() => {
    if (
        !followup.value?.data?.data ||
        !['list', 'group_by'].includes(followup.value?.data?.view_type)
    )
        return []

    const dataRows = followup.value?.data?.rows || followupColumns.value.map((c) => c.key)
    const rowKeys = new Set(dataRows)
    followupColumns.value.forEach((c) => rowKeys.add(c.key))
    return followup.value.data.data.map((doc) => {
        const _rows = { name: doc.name }
        rowKeys.forEach((rowKey) => {
            const val = doc[rowKey]
            if (rowKey === 'creation') {
                _rows[rowKey] = { label: safeFormatDate(val) }
            } else if (rowKey === 'follow_up_date') {
                _rows[rowKey] = { label: safeFormatDateOnly(val) }
            } else if (rowKey === 'follow_up_time') {
                _rows[rowKey] = safeFormatTime(val)
            } else if (rowKey === 'lead_name') {
                _rows[rowKey] =
                    doc.lead_name != null
                        ? {
                            label: doc.lead_name,
                            image: doc.image,
                            image_label: doc.first_name || doc.lead_name,
                        }
                        : null
            } else if (rowKey === 'follow_up_status') {
                // Status: Done (if call made ever after followup date/time), Pending
                const statusLabel = val === 'DONE' ? __('Done') : __('Pending')
                _rows[rowKey] = { label: statusLabel, color: val === 'DONE' ? 'green' : 'gray' }
            } else {
                _rows[rowKey] = val != null && val !== '' ? val : null
            }
        })
        return _rows
    })
})
</script>
