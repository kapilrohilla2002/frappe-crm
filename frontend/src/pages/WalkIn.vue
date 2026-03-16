<template>
    <LayoutHeader>
        <template #left-header>
            <ViewBreadcrumbs v-model="viewControls" routeName="Scheduled Walk-In" />
        </template>
    </LayoutHeader>
    <ViewControls ref="viewControls" v-model="walkIn" v-model:loadMore="loadMore" v-model:resizeColumn="triggerResize"
        v-model:updatedPageCount="updatedPageCount" doctype="CRM Lead" :filters="walkInFilters" :options="{
            allowedViews: ['list'],
            forceDefaultColumns: true,
            defaultColumns: WALK_IN_COLUMNS,
            defaultRows: WALK_IN_DEFAULT_ROWS,
        }" />
    <WalkInListView v-if="walkIn.data && rows.length" ref="walkInListView" v-model="walkIn.data.page_length_count"
        v-model:list="walkIn" :rows="rows" :columns="columns" :options="{
            showTooltip: true,
            resizeColumn: true,
            rowCount: walkIn.data.row_count,
            totalCount: walkIn.data.total_count,
        }" @loadMore="() => loadMore++" @columnWidthUpdated="() => triggerResize++"
        @updatePageCount="(count) => (updatedPageCount = count)" @applyFilter="(data) => viewControls.applyFilter(data)"
        @selectionsChanged="
            (selections) => viewControls.updateSelections(selections)
        " />
    <EmptyState v-else-if="walkIn.data && !rows.length" name="walk in" :icon="LeadsIcon" />
</template>

<script setup>
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import LeadsIcon from '@/components/Icons/LeadsIcon.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewControls from '@/components/ViewControls.vue'
import WalkInListView from '@/components/ListViews/WalkInListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import { formatDate, timeAgo } from '@/utils'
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
const walkIn = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)

// Show only leads where walk_in_status is SCHEDULED or VISITED
const walkInFilters = ref({
    walk_in_status: ['in', ['SCHEDULED', 'VISITED']],
})

const WALK_IN_COLUMNS = [
    {
        key: 'creation',
        label: __('Created Dt'),
        type: 'Datetime',
        width: '10rem',
    },
    {
        key: 'walk_in_date',
        label: __('Walkin Date'),
        type: 'Date',
        width: '10rem',
    },
    {
        key: 'walk_in_time',
        label: __('Walk in Time'),
        type: 'Time',
        width: '8rem',
    },
    {
        key: 'name',
        label: __('Lead ID'),
        type: 'Data',
        width: '8rem',
    },
    {
        key: 'lead_name',
        label: __('Name'),
        type: 'Data',
        width: '12rem',
    },
    {
        key: 'walk_in_status',
        label: __('Walk in Status'),
        type: 'Data',
        width: '10rem',
    },
    {
        key: 'remarks',
        label: __('Remarks'),
        type: 'Text',
        width: '12rem',
    },
    {
        key: 'walk_in_scheduled_by',
        label: __('Walk in scheduled by'),
        type: 'Link',
        width: '10rem',
    },
    {
        key: 'hub',
        label: __('Hub'),
        type: 'Data',
        width: '8rem',
        align: 'right',
    }
]

const WALK_IN_DEFAULT_ROWS = [
    'name',
    'creation',
    'walk_in_date',
    'walk_in_time',
    'lead_name',
    'first_name',
    'image',
    'walk_in_status',
    'remarks',
    'walk_in_scheduled_by',
    'hub',
]

const columns = computed(() => WALK_IN_COLUMNS)

const rows = computed(() => {
    if (
        !walkIn.value?.data?.data ||
        !['list', 'group_by'].includes(walkIn.value?.data?.view_type)
    )
        return []

    const dataRows = walkIn.value?.data?.rows || WALK_IN_COLUMNS.map((c) => c.key)
    const rowKeys = new Set(dataRows)
    WALK_IN_COLUMNS.forEach((c) => rowKeys.add(c.key))
    return walkIn.value.data.data.map((doc) => {
        const _rows = { name: doc.name }
        rowKeys.forEach((rowKey) => {
            const val = doc[rowKey]
            if (rowKey === 'creation') {
                _rows[rowKey] = {
                    label: safeFormatDate(val),
                }
            } else if (rowKey === 'walk_in_date') {
                _rows[rowKey] = {
                    label: safeFormatDateOnly(val),
                }
            } else if (rowKey === 'walk_in_time') {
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
            } else if (rowKey === 'walk_in_status') {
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
